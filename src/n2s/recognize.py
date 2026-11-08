"""Analog structure recognition (round 2 rules under profile 'r2'; I6 conflict-resolved recognition under 'r3').

Produces the structures used as placement constraints and, for legacy evaluation only, as the reference of the
internal convention metrics (I8: never as independent evidence).

Profiles (ROUND3_PLAN.md §2.1 item 7, §3.1 "flags, not forks"):
  * recognize(c) with no roles / mode resolves the engine configuration from the environment
    (config.EngineConfig.from_env: N2S_PROFILE, default 'r2'). `cfg.recognizer == 'r2'` runs the round-2 rules
    unchanged (byte-identical results; regression gate R-3). `cfg.recognizer == 'r3'` runs the I6 recognizer below.
  * recognize(c, roles=RoleMap) or recognize(c, mode=...) always runs the I6 recognizer (explicit roles, I6 §4.2).
  * recognize_legacy.py is the frozen round-2 copy that feeds the prompt hints (I6 §4.11).

I6 recognizer (refine-logs/round3/I6_design.md §4.2-4.8; port of the prototype r3/I6/final/proto_I6.py, oracle 26/26):
  S2 rails/body from the RoleMap (roles.infer_roles) -> S3 mirrors (shared control + source, diode reference, control
  net not a rail) -> S4 seed candidates per common node (differential: node not a rail, distinct gates and drains, no
  diode-connected member, no member switched off by a rail-tied gate, no member that is a mirror output on the node;
  cross-coupled: ctrl(a)=drn(b), ctrl(b)=drn(a), same source, node may be a rail) with pre-registered features and
  weights -> S5 per-seed isolated propagation trees and net-mirror maps (devices in canonical WL order) -> S6 joint
  selection: one CP-SAT weighted set packing (one partner per device, derived pairs need a selected parent seed,
  coaxial seeds share one consistent mirror map, agreement bonus beta), built in WL order, one worker, fixed seed;
  margins by re-solving with each seed's decision flipped -> S7 composites (pair / cc_pair / multi_pair / latch /
  composite:<kinds>) with extras and tails, banks (an unresolvable k-way remainder: margin < delta and an alternative
  optimum that changes the paired device set or the side partition), deduplicated tails, strict cascodes, axis groups
  -> S8 control-net roles (roles.control_roles). Legacy fields hold ACCEPTED items only; the one-partner invariant is
  asserted at the end.

classify_port(net, c=None): round-2 substring regex under 'r2'; under 'r3' token-boundary rules (I8 §4.13): the name is
split into alphanumeric tokens (at non-alphanumerics and letter/digit boundaries) and matched token by token, so
'drain', 'vmain', 'sink' or 'xmn0_inet3' are no longer inputs; flattened internal nets (hierarchical path separators,
or Circuit.net_origin 'hier' / 'generated') are not ports.
"""
from __future__ import annotations

import functools
import itertools
import math
import os
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from ortools.sat.python import cp_model

from .netlist import Circuit, Device, is_ground, is_supply

MOS = ("nmos", "pmos")
BJT = ("npn", "pnp")
TR = MOS + BJT
SYM2T = ("res", "cap", "ind")
SCALE = 100            # integer weights for CP-SAT
DELTA_BANK = 0.5       # margin below which a k-way node with a competing device set becomes a bank (pre-registered)
BETA_AGREE = 1.0       # reward: two selected candidates share a consistent mirrored-net correspondence (same axis)
GAMMA_CONFLICT = 0.0   # no penalty across axes (a positive value dropped valid load pairs in the HIER case)
# the recognizer's own solver class, bound at import: monkeypatching place.cp_model.CpSolver (placement tests) must not
# change recognition
_CpSolver = cp_model.CpSolver
_LEGACY_FIELDS = ("diff_pairs", "mirrors", "cascodes", "cross_coupled", "inverters", "tails", "sym_pairs", "self_sym",
                  "ports_in", "ports_out", "ports_bias", "ports_clk")


@dataclass
class Candidate:
    """One scored structure candidate (I6 §4.7)."""
    id: str
    kind: str                       # diff | cc | derived
    devices: tuple                  # canonical (WL) order
    node: str | None = None         # common node of a seed
    entries: list = field(default_factory=list)       # mirrored net correspondences (u, v)
    weight: float = 0.0
    features: dict = field(default_factory=dict)
    parents: tuple = ()             # seed keys of a derived pair
    status: str = "rejected"        # accepted | rejected | bank
    margin: float = 0.0
    confidence: float = 0.5
    reason: str = ""


@dataclass
class Structures:
    diff_pairs: list = field(default_factory=list)        # (a, b, common_source_net)
    mirrors: list = field(default_factory=list)           # [devices], gate net, diode device
    cascodes: list = field(default_factory=list)          # (lower, upper)
    cross_coupled: list = field(default_factory=list)     # (a, b)
    inverters: list = field(default_factory=list)         # (nmos, pmos)
    tails: list = field(default_factory=list)             # device names
    sym_pairs: list = field(default_factory=list)         # (a, b) mirror-symmetric pairs
    self_sym: list = field(default_factory=list)          # devices on the symmetry axis
    ports_in: list = field(default_factory=list)
    ports_out: list = field(default_factory=list)
    ports_bias: list = field(default_factory=list)
    ports_clk: list = field(default_factory=list)
    # ---- round 3 (I6 §4.7); empty under profile 'r2' ----
    candidates: list = field(default_factory=list)        # list[Candidate]
    composites: list = field(default_factory=list)        # node, kind, pairs, extras, tail, uncertain_pairing, margin
    banks: list = field(default_factory=list)             # node, devices, tail, reason
    axis_groups: list = field(default_factory=list)       # accepted pairs united via Agree links and shared nodes
    net_roles: dict = field(default_factory=dict)         # net -> roles.NetRole
    roles: object = None                                  # roles.RoleMap
    version: str = "r2"                                   # 'r2' (round-2 rules) | 'r3' (I6)
    calibrated: bool = False
    protected_pairs: list = field(default_factory=list)
    symmetry_evidence: list = field(default_factory=list)

    def as_dict(self):
        if self.version == "r2":
            return {k: v for k, v in self.__dict__.items() if k in _LEGACY_FIELDS}
        return {k: v for k, v in self.__dict__.items()}


# ----------------------------------------------------------------------------------------------- pin helpers
def _upper_lower(d: Device):
    """(upper_net, lower_net) for current-carrying devices, by convention."""
    k = d.kind
    if k == "nmos":
        return d.pins["d"], d.pins["s"]
    if k == "pmos":
        return d.pins["s"], d.pins["d"]
    if k == "npn":
        return d.pins["c"], d.pins["e"]
    if k == "pnp":
        return d.pins["e"], d.pins["c"]
    if k == "diode":
        return d.pins["a"], d.pins["k"]
    if k in ("vsrc", "isrc", "vcvs", "vccs", "cccs", "ccvs"):
        return d.pins["p"], d.pins["n"]
    return None


def _ctrl(d: Device):
    return d.pins.get("g") if d.kind in MOS else d.pins.get("b") if d.kind in BJT else None


def _src(d):
    return d.pins.get("s") if d.kind in MOS else d.pins.get("e") if d.kind in BJT else None


def _drn(d):
    return d.pins.get("d") if d.kind in MOS else d.pins.get("c") if d.kind in BJT else None


def _side(d):
    return "P" if d.kind in ("pmos", "pnp") else "N" if d.kind in ("nmos", "npn") else None


def _conns(c):
    cn = defaultdict(list)
    for d in c.devices:
        for r, n in d.pins.items():
            cn[n].append((d, r))
    return cn


def _other_end(d, r):
    ps = list(d.pins.items())
    if len(ps) != 2:
        return None
    return ps[1][1] if ps[0][0] == r else ps[0][1]


def upper_lower(d: Device):
    return _upper_lower(d)


# ----------------------------------------------------------------------------------------------- configuration
@functools.lru_cache(maxsize=64)
def _cfg_cached(key):
    from .config import EngineConfig
    return EngineConfig.from_env()


def env_cfg():
    """config.EngineConfig.from_env(), cached per value of the relevant environment variables."""
    key = tuple(os.environ.get(k) for k in ("N2S_PROFILE", "N2S_ABL", "N2S_CPSAT_WORKERS", "N2S_CPSAT_DET",
                                             "N2S_LABEL_GATE", "N2S_DROP"))
    return _cfg_cached(key)


# ----------------------------------------------------------------------------------------------- port names
_INTERNAL = re.compile(r"^(net|n|node|_n|_u|x)\d+$", re.I)


def _classify_port_r2(net: str):
    """Round-2 name classifier (substring regex), unchanged."""
    n = net.lower()
    if is_ground(net) or is_supply(net):
        return "rail"
    if _INTERNAL.match(n):
        return None
    if re.search(r"clk|phi|ck\d|clock", n):
        return "clk"
    if re.search(r"out|vo\b|^vo|^o\d|ioutput", n):
        return "out"
    if re.search(r"bias|^vb|^ib|^vcm|^vref|^iref|^vbn|^vbp|casc|^vc\d", n):
        return "bias"
    if re.search(r"in|^vi|^vp$|^vn$|^ip$|^im$|^inp|^inn", n):
        return "in"
    return "other"


_TOKEN = re.compile(r"[a-z]+|\d+")
_IN_SUFFIX = ("", "p", "n", "m", "put", "plus", "minus", "pos", "neg")
_OUT_TOKENS = {"out", "vout", "voutp", "voutn", "voutm", "outp", "outn", "outm", "vo", "vop", "von", "vom", "output",
               "iout", "ioutp", "ioutn", "ioutput", "dout"}
_CLK_TOKENS = {"clk", "clkb", "clkn", "clkp", "clock", "phi", "phib", "ck", "ckb", "ckn", "ckp"}
_BIAS_PREFIX = ("vb", "ib", "vcm", "vref", "iref", "vbn", "vbp")


def tokens(net: str) -> list:
    """Alphanumeric tokens of a net name, split at non-alphanumerics and letter/digit boundaries (lower case)."""
    return _TOKEN.findall(net.lower())


def _classify_port_r3(net: str, c=None):
    """Token-boundary name classifier (I8 §4.13); see the module docstring."""
    n = net.lower()
    if is_ground(net) or is_supply(net):
        return "rail"
    if _INTERNAL.match(n):
        return None
    origin = (getattr(c, "net_origin", None) or {}).get(net) if c is not None else None
    if origin in ("hier", "generated") or "/" in net or "." in net:
        return None
    tk = tokens(net)
    if not tk:
        return "other"
    alpha = [t for t in tk if not t.isdigit()]
    if any(t in _CLK_TOKENS for t in alpha):
        return "clk"
    if any(t in _OUT_TOKENS or t.startswith("vout") or t.startswith("outp") or t.startswith("outn") for t in alpha):
        return "out"
    if tk[0] == "o" and len(tk) > 1 and tk[1].isdigit():
        return "out"
    first = tk[0]
    if any("bias" in t or "casc" in t for t in alpha) or (not first.isdigit() and first.startswith(_BIAS_PREFIX)) \
            or (first == "vc" and len(tk) > 1 and tk[1].isdigit()):
        return "bias"
    for t in alpha:
        if t.startswith("vin") and t[3:] in _IN_SUFFIX:
            return "in"
        if t.startswith("in") and t[2:] in _IN_SUFFIX:
            return "in"
        if t in ("vi", "vip", "vim", "ip", "im"):
            return "in"
    if n in ("vp", "vn"):
        return "in"
    return "other"


def classify_port(net: str, c=None, cfg=None):
    """Port class of a net name: 'rail' | 'clk' | 'out' | 'bias' | 'in' | 'other' | None (internal).
    Round-2 regex under profile 'r2', token rules under 'r3' (cfg, else the environment)."""
    cfg = cfg if cfg is not None else env_cfg()
    if cfg.recognizer != "r3":
        return _classify_port_r2(net)
    return _classify_port_r3(net, c)


def clock_like(net: str, c=None, port_classes=None, switch_devs=(), on=None) -> bool:
    """Round 6b (review: the engine and the checker disagreed on VCLK1): THE clock predicate of house rule R6.1 (a
    label at every pin), shared by the engine (realize._label_pieces) and the house checker (checks.review_doc: R6
    label islands, needless labels, forward nets). A net is a clock when its port class says so (`port_classes`, e.g.
    the facts' port_roles_by_name or the plan's classes; else the name, classify_port), or when it has at least one
    device pin and every device on it is drawn as a switch (`switch_devs`: device names) whose gate is the net - a
    phase net named VCLK1 / ph1 / s1 / en drives switch gates only. `on`: the device names to test (default: every
    device of `c` with a pin on the net)."""
    if (port_classes or {}).get(net) == "clk" or classify_port(net) == "clk":
        return True
    if c is None or not switch_devs:
        return False
    by = {d.name: d for d in c.devices}
    names = list(on) if on is not None else [d.name for d in c.devices if net in d.pins.values()]
    return bool(names) and all(n in switch_devs and n in by and by[n].pins.get("g") == net for n in names)


# ----------------------------------------------------------------------------------------------- entry point
def recognize(c: Circuit, roles=None, mode: str | None = None, extend: bool = False, cfg=None) -> Structures:
    """Structures of `c`. Without `roles`/`mode` the engine configuration decides (profile 'r2': round-2 rules;
    'r3': I6 recognizer in the configured roles mode); with an explicit RoleMap or mode the I6 recognizer runs."""
    if roles is None and mode is None:
        cfg = cfg if cfg is not None else env_cfg()
        if cfg.recognizer != "r3":
            return _recognize_r2(c)
        mode = cfg.roles if cfg.roles in ("declared", "name_free", "gold") else "declared"
    return _recognize_r3(c, roles, mode or (roles.mode if roles is not None else "declared"), extend)


# ----------------------------------------------------------------------------------------------- round 2 (frozen)
def _recognize_r2(c: Circuit) -> Structures:
    """The round-2 recognizer (recognize.py at HEAD d107a95), unchanged."""
    st = Structures()
    devs = [d for d in c.devices]
    mos = [d for d in devs if d.kind in MOS]
    bjt = [d for d in devs if d.kind in BJT]
    trans = mos + bjt

    def src(d):
        return d.pins.get("s") if d.kind in MOS else d.pins.get("e")

    def drn(d):
        return d.pins.get("d") if d.kind in MOS else d.pins.get("c")

    # differential pairs: same type, shared non-rail source/emitter, distinct gates & drains
    used_dp = set()
    for a, b in itertools.combinations(trans, 2):
        if a.kind != b.kind or src(a) != src(b):
            continue
        s = src(a)
        if is_ground(s) or is_supply(s):
            continue
        if _ctrl(a) == _ctrl(b) or drn(a) == drn(b):
            continue
        if _ctrl(a) in (drn(a),) or _ctrl(b) in (drn(b),):
            continue
        st.diff_pairs.append((a.name, b.name, s))
        used_dp.update((a.name, b.name))

    # cross-coupled pairs
    for a, b in itertools.combinations(trans, 2):
        if a.kind == b.kind and _ctrl(a) == drn(b) and _ctrl(b) == drn(a) and src(a) == src(b):
            st.cross_coupled.append((a.name, b.name))

    # current mirrors: shared control net & source net, at least one diode-connected
    groups = {}
    for d in trans:
        groups.setdefault((d.kind, _ctrl(d), src(d)), []).append(d)
    for (kind, g, s), ds in groups.items():
        if len(ds) >= 2:
            diode = [d.name for d in ds if drn(d) == g]
            if diode:
                st.mirrors.append(([d.name for d in ds], g, diode[0]))

    # cascodes: same polarity, lower.drain == upper.source (NMOS sense), upper gate not tied to its drain
    for a, b in itertools.permutations(trans, 2):
        if a.kind != b.kind:
            continue
        if a.kind in ("nmos", "npn") and drn(a) == src(b) and not (is_ground(src(b)) or is_supply(src(b))):
            st.cascodes.append((a.name, b.name))
        if a.kind in ("pmos", "pnp") and drn(a) == src(b) and not (is_ground(src(b)) or is_supply(src(b))):
            st.cascodes.append((a.name, b.name))

    # inverters
    for n in [d for d in mos if d.kind == "nmos"]:
        for p in [d for d in mos if d.kind == "pmos"]:
            if n.pins["g"] == p.pins["g"] and n.pins["d"] == p.pins["d"]:
                st.inverters.append((n.name, p.name))

    # tails: transistor whose drain is the common source of a diff pair
    for a, b, s in st.diff_pairs:
        for d in trans:
            if drn(d) == s and d.name not in (a, b):
                st.tails.append(d.name)

    # symmetry propagation from diff pairs / cross-coupled pairs
    by_name = {d.name: d for d in devs}
    sym = set()
    net_pair = {}                       # mirrored nets: net -> its mirror image
    seeds = [(a, b) for a, b, _ in st.diff_pairs] + list(st.cross_coupled)

    def add_net_pairs(x, y):
        for r in x.pins:
            u, v = x.pins[r], y.pins.get(r)
            if v is not None and u != v:
                net_pair.setdefault(u, v)
                net_pair.setdefault(v, u)

    frontier = []
    for a, b in seeds:
        p = tuple(sorted((a, b)))
        if p not in sym:
            sym.add(p)
            frontier.append(p)
            add_net_pairs(by_name[a], by_name[b])
    in_pair = {n for p in sym for n in p}
    while frontier:
        a, b = frontier.pop()
        da, db = by_name[a], by_name[b]
        for role in da.pins:
            na, nb = da.pins[role], db.pins.get(role)
            if nb is None or na == nb or is_ground(na) or is_supply(na):
                continue
            for x in devs:
                if x.name in in_pair or na not in x.pins.values():
                    continue
                for y in devs:
                    if y.name in in_pair or y.name == x.name or y.kind != x.kind:
                        continue
                    # every pin of x must map to y's same-role pin: identical net, or a known mirrored net,
                    # with at least one mirrored correspondence (otherwise x,y are parallel, not mirrored)
                    ok, mirrored = True, 0
                    for r, u in x.pins.items():
                        v = y.pins.get(r)
                        if v is None:
                            ok = False
                            break
                        if u == v:
                            continue
                        if net_pair.get(u) == v:
                            mirrored += 1
                            continue
                        ok = False
                        break
                    if ok and mirrored:
                        p = tuple(sorted((x.name, y.name)))
                        sym.add(p)
                        in_pair.update(p)
                        frontier.append(p)
                        add_net_pairs(x, y)
                        break
    st.sym_pairs = sorted(sym)
    in_pairs = {n for p in st.sym_pairs for n in p}
    # self-symmetric: devices sharing a net that both members of a pair share (e.g., tail)
    for a, b, s in st.diff_pairs:
        for d in devs:
            if d.name not in in_pairs and s in d.pins.values():
                st.self_sym.append(d.name)
    st.self_sym = sorted(set(st.self_sym))

    # ports
    for net in c.nets():
        cls = _classify_port_r2(net)
        if cls == "in":
            st.ports_in.append(net)
        elif cls == "out":
            st.ports_out.append(net)
        elif cls == "bias":
            st.ports_bias.append(net)
        elif cls == "clk":
            st.ports_clk.append(net)
    return st


# ----------------------------------------------------------------------------------------------- round 3 (I6)
def _off(d, rm):
    """Gate tied to the rail that switches the device off."""
    g = _ctrl(d)
    return (d.kind in ("nmos", "npn") and rm.is_ground(g)) or (d.kind in ("pmos", "pnp") and rm.is_supply(g))


def _find_mirrors(c, rm, dk):
    groups = defaultdict(list)
    for d in sorted(c.devices, key=lambda d: (dk[d.name], d.name)):
        if d.kind in TR and not rm.is_rail(_ctrl(d)):
            groups[(d.kind, _ctrl(d), _src(d))].append(d)
    out = []
    for (kind, g, s), ds in groups.items():
        if len(ds) >= 2:
            diode = [d for d in ds if _drn(d) == g]
            if diode:
                out.append({"devices": sorted(d.name for d in ds), "gate": g, "source": s, "ref": diode[0].name})
    return out


def _match(x, y, net_pair, rails, extend):
    orients = [{r: r for r in x.pins}]
    if x.kind in SYM2T:
        orients.append({"p": "n", "n": "p"})
    for om in orients:
        ok, mir, fresh, ents = True, 0, [], []
        for r, u in x.pins.items():
            v = y.pins.get(om[r])
            if v is None:
                ok = False
                break
            if u == v:
                continue
            if net_pair.get(u) == v:
                mir += 1
                ents.append((u, v))
                continue
            if extend and u not in net_pair and v not in net_pair and u not in rails and v not in rails:
                fresh.append((u, v))
                continue
            ok = False
            break
        if ok and mir and len(fresh) <= 1:
            return ents + fresh
    return None


def _seeds_and_trees(c, rm, mirrors, dk, extend):
    from .roles import term_class
    by = {d.name: d for d in c.devices}
    cn = _conns(c)
    rails = {n for n, r in rm.roles.items() if r.role in ("supply", "ground")}
    mirror_out = {(m["source"], x) for m in mirrors for x in m["devices"]}
    diode_gate = {_ctrl(d) for d in c.devices if d.kind in TR and _ctrl(d) == _drn(d)}

    def drive_class(n):
        return any(term_class(d, r) != "g" for d, r in cn[n])

    def canon(names):
        return tuple(sorted(names, key=lambda x: (dk[x], x)))

    trans = sorted((d for d in c.devices if d.kind in TR), key=lambda d: (dk[d.name], d.name))
    by_node = defaultdict(list)
    for d in trans:
        by_node[_src(d)].append(d)
    seeds, node_devs = {}, {}
    for s, ds in by_node.items():
        for i, a in enumerate(ds):
            for b in ds[i + 1:]:
                if a.kind != b.kind:
                    continue
                cc = _ctrl(a) == _drn(b) and _ctrl(b) == _drn(a)
                if not cc:
                    if s in rails:
                        continue
                    if _ctrl(a) == _ctrl(b) or _drn(a) == _drn(b) or _ctrl(a) == _drn(a) or _ctrl(b) == _drn(b):
                        continue
                    if any(_off(d, rm) for d in (a, b)):
                        continue
                    if (s, a.name) in mirror_out or (s, b.name) in mirror_out:
                        continue
                key = canon((a.name, b.name))
                f, w = {}, (2.5 if cc else 2.0)
                tail_el = [d for d, r in cn[s] if d.name not in (a.name, b.name) and
                           ((d.kind in TR and r in ("d", "c")) or
                            (d.kind in ("res", "isrc", "ind") and _other_end(d, r) in rails))]
                if not cc:
                    f["tail_element"] = bool(tail_el)
                    w += 1.0 if tail_el else 0.0
                    ga, gb = _ctrl(a), _ctrl(b)
                    f["gate_bias_like"] = (ga in diode_gate) + (gb in diode_gate)
                    w -= 1.5 * f["gate_bias_like"]
                    f["gate_drive_homog"] = drive_class(ga) == drive_class(gb)
                    w += 0.5 if f["gate_drive_homog"] else 0.0
                pa, pb = by[key[0]].params, by[key[1]].params
                geo = [k for k in ("w", "l", "m", "nf") if k in pa or k in pb]
                if geo or (by[key[0]].model and by[key[1]].model and by[key[0]].model != by[key[1]].model):
                    same = all(pa.get(k) == pb.get(k) for k in geo) and by[key[0]].model == by[key[1]].model
                    f["params_match"] = same
                    w += 1.0 if same else -2.0
                ents = [(a.pins[r], b.pins[r]) for r in a.pins if a.pins[r] != b.pins.get(r)]
                seeds[key] = Candidate(id=f"{'cc' if cc else 'diff'}({key[0]},{key[1]})", kind="cc" if cc else "diff",
                                       devices=key, node=s, entries=ents, weight=w, features=f)
                node_devs.setdefault(s, set()).update(key)
    # per-seed isolated propagation trees
    derived = {}
    parents = defaultdict(list)
    order = trans + sorted((d for d in c.devices if d.kind not in TR and d.kind != "subckt"),
                           key=lambda d: (dk[d.name], d.name))
    for sk, sd in seeds.items():
        net_pair = {}
        for u, v in sd.entries:
            net_pair.setdefault(u, v)
            net_pair.setdefault(v, u)
        in_pair = set(sk)
        frontier = [sk]
        while frontier:
            a, b = frontier.pop(0)
            da, db = by[a], by[b]
            touched = [da.pins[r] for r in da.pins if db.pins.get(r) is not None and da.pins[r] != db.pins.get(r)]
            if da.kind in SYM2T:
                touched = sorted(set(da.pins.values()) ^ set(db.pins.values()))
            for na in touched:
                if na in rails:
                    continue
                xs = [x for x in order if x.name not in in_pair and na in x.pins.values()]
                for x in xs:
                    if x.name in in_pair:
                        continue
                    for y in order:
                        if y.name in in_pair or y.name == x.name or y.kind != x.kind:
                            continue
                        ents = _match(x, y, net_pair, rails, extend)
                        if ents is None:
                            continue
                        q = canon((x.name, y.name))
                        for u, v in ents:
                            net_pair.setdefault(u, v)
                            net_pair.setdefault(v, u)
                        in_pair.update(q)
                        frontier.append(q)
                        if q in seeds:
                            seeds[sk].features.setdefault("tree_reaches_seed", []).append(q)   # evidence only
                        else:
                            if q not in derived:
                                derived[q] = Candidate(id=f"derived({q[0]},{q[1]})", kind="derived", devices=q,
                                                       entries=ents, weight=0.5 if x.kind in TR else 0.3)
                            if sk not in parents[q]:
                                parents[q].append(sk)
                        break
    for q, k in derived.items():
        k.parents = tuple(parents[q])
    return seeds, derived, node_devs


def _select(seeds, derived):
    """Weighted set packing (I6 §4.5): hard one partner per device; a derived pair needs a selected parent seed;
    coaxial seeds (same node) with conflicting mirror maps exclude each other; +beta per agreeing pair.
    Returns (cands, best, alt, agree, clash)."""
    cands = list(seeds.values()) + list(derived.values())
    pos = {k.devices: i for i, k in enumerate(cands)}
    m = cp_model.CpModel()
    xs = [m.NewBoolVar(f"x{i}") for i in range(len(cands))]
    for i, k in enumerate(cands):
        if k.kind != "derived":
            continue
        ps = [xs[pos[p]] for p in k.parents if p in seeds]
        if ps:
            m.Add(xs[i] <= sum(ps))
        else:
            m.Add(xs[i] == 0)
    by_dev = defaultdict(list)
    for i, k in enumerate(cands):
        for d in k.devices:
            by_dev[d].append(i)
    for d in sorted(by_dev, key=lambda d: by_dev[d][0]):
        if len(by_dev[d]) > 1:
            m.Add(sum(xs[i] for i in by_dev[d]) <= 1)
    img = defaultdict(lambda: defaultdict(list))
    for i, k in enumerate(cands):
        for u, v in k.entries:
            img[u][v].append(i)
            img[v][u].append(i)

    def related(p, q):
        return (p.devices in q.parents or q.devices in p.parents
                or (bool(set(p.parents) & set(q.parents)) and p.kind == q.kind == "derived"))
    agree, clash = set(), set()
    for u, ims in img.items():
        vs = list(ims)
        for v in vs:
            ks = ims[v]
            for a in range(len(ks)):
                for b in range(a + 1, len(ks)):
                    i, j = ks[a], ks[b]
                    p, q = cands[i], cands[j]
                    if i != j and not related(p, q) and not (set(p.devices) & set(q.devices)):
                        agree.add((min(i, j), max(i, j)))
        for a in range(len(vs)):
            for b in range(a + 1, len(vs)):
                for i in ims[vs[a]]:
                    for j in ims[vs[b]]:
                        if i != j and not (set(cands[i].devices) & set(cands[j].devices)):
                            clash.add((min(i, j), max(i, j)))
    agree -= clash
    terms = [int(round(SCALE * k.weight)) * xs[i] for i, k in enumerate(cands)]
    for i, j in sorted(agree):
        y = m.NewBoolVar(f"y{i}_{j}")
        m.Add(y <= xs[i])
        m.Add(y <= xs[j])
        terms.append(int(SCALE * BETA_AGREE) * y)
    for i, j in sorted(clash):
        p, q = cands[i], cands[j]
        if p.node is not None and p.node == q.node:          # coaxial by construction: one axis, one mirror map
            m.Add(xs[i] + xs[j] <= 1)
        elif GAMMA_CONFLICT:
            z = m.NewBoolVar(f"z{i}_{j}")
            m.Add(z >= xs[i] + xs[j] - 1)
            terms.append(-int(SCALE * GAMMA_CONFLICT) * z)
    m.Maximize(sum(terms))

    def solve(fix=None):
        m.ClearAssumptions()
        if fix is not None:
            i, val = fix
            m.AddAssumptions([xs[i] if val else xs[i].Not()])
        s = _CpSolver()
        s.parameters.num_workers = 1
        s.parameters.random_seed = 0
        st = s.Solve(m)
        val = s.ObjectiveValue() if st in (cp_model.OPTIMAL, cp_model.FEASIBLE) else None
        sol = [s.Value(x) for x in xs] if val is not None else None
        m.ClearAssumptions()
        return val, sol

    best, sol = solve()
    if sol is None:            # cannot happen (all-zero is feasible); keep the invariant explicit
        raise RuntimeError("recognize: joint selection model has no solution")
    for i, k in enumerate(cands):
        k.status = "accepted" if sol[i] else "rejected"
    alt = {}
    for i, k in enumerate(cands):
        if k.kind == "derived":
            continue
        v2, sol2 = solve((i, 0 if k.status == "accepted" else 1))
        k.margin = (best - v2) / SCALE if v2 is not None else math.inf
        alt[k.devices] = sol2
        if k.status == "rejected":
            why = []
            for j, o in enumerate(cands):
                if not sol[j] or j == i:
                    continue
                pr = (min(i, j), max(i, j))
                if set(o.devices) & set(k.devices):
                    why.append(f"shares device with {o.kind} {o.devices}")
                elif pr in clash and o.node is not None and o.node == k.node:
                    why.append(f"mirror map conflicts with coaxial {o.kind} {o.devices}")
                elif pr in clash:
                    why.append(f"no agreement: {o.kind} {o.devices} maps a shared net differently")
            k.reason = "; ".join(why[:3]) or "negative score"
    return cands, best, alt, agree, clash


def _sides(c, pairs):
    """2-colouring of the devices of a common node: pair members opposite, devices sharing a drain or a gate net same."""
    import networkx as nx
    by = {d.name: d for d in c.devices}
    devs = sorted({d for p in pairs for d in p})
    g = nx.Graph()
    g.add_nodes_from(devs)
    for a, b in pairs:
        g.add_edge(a, b, opp=1)
    for a in devs:
        for b in devs:
            if a < b and not g.has_edge(a, b) and (_drn(by[a]) == _drn(by[b]) or _ctrl(by[a]) == _ctrl(by[b])):
                g.add_edge(a, b, opp=0)
    col = {}
    for comp in nx.connected_components(g):
        r = min(comp)
        col[r] = 0
        for u, v in nx.bfs_edges(g, r):
            col[v] = col[u] ^ g.edges[u, v]["opp"]
    parts = set()
    for comp in nx.connected_components(g):
        side0 = frozenset(d for d in comp if col[d] == 0)
        side1 = frozenset(d for d in comp if col[d] == 1)
        parts.add(frozenset((side0, side1)))
    return frozenset(parts)


def _node_tails(c, node, exclude, rails):
    if node is None or node in rails:
        return []
    return sorted(d.name for d in c.devices if d.kind in TR and _drn(d) == node and d.name not in exclude)


def _composites(c, seeds, derived, node_devs, alt, cands, rails):
    pos = {k.devices: i for i, k in enumerate(cands)}
    out, banks = [], []
    for node, devs in node_devs.items():
        acc = [k for k in seeds.values() if k.node == node and k.status == "accepted"]
        free = sorted(devs)
        is_bank = uncertain = False
        if len(free) >= 3 and acc:
            for k in acc:
                if k.margin < DELTA_BANK:
                    sol2 = alt[k.devices]
                    acc2 = [o for o in seeds.values() if o.node == node and sol2 and sol2[pos[o.devices]]]
                    devs1 = {d for o in acc for d in o.devices}
                    devs2 = {d for o in acc2 for d in o.devices}
                    if devs1 != devs2 or _sides(c, [o.devices for o in acc]) != _sides(c, [o.devices for o in acc2]):
                        is_bank = True
                    else:
                        uncertain = True
        tail = _node_tails(c, node, devs, rails)
        if is_bank:
            for k in acc:
                k.status = "bank"
                k.reason = f"bank:{node} (no unique pairing: an equal-score alternative changes the pairing)"
            banks.append({"node": node, "devices": free, "tail": tail,
                          "reason": f"bank:{node}: {len(free)} interchangeable devices, margin < {DELTA_BANK}"})
            continue
        if not acc:
            continue
        kinds = sorted(k.kind for k in acc)
        kind = {("diff",): "pair", ("cc",): "cc_pair"}.get(tuple(kinds))
        if kind is None:
            kind = "multi_pair" if set(kinds) == {"diff"} else "latch" if kinds == ["cc", "diff"] else \
                "composite:" + "+".join(kinds)
        paired = {d for k in acc for d in k.devices}
        extras = sorted(d for d in free if d not in paired and d not in tail)
        out.append({"node": node, "kind": kind, "pairs": [k.devices for k in acc], "extras": extras, "tail": tail,
                    "uncertain_pairing": uncertain, "margin": min(k.margin for k in acc)})
    for k in derived.values():
        if k.status == "accepted" and not any(seeds[p].status == "accepted" for p in k.parents if p in seeds):
            k.status = "rejected"
            k.reason = "parent seed demoted to bank"
    return out, banks


def _recognize_r3(c: Circuit, roles=None, mode: str = "declared", extend: bool = False) -> Structures:
    from .canon import device_colours
    from .roles import MODES, control_roles, infer_roles, logistic
    if mode not in MODES:
        raise ValueError(f"unknown roles mode {mode!r}")
    rm = roles if roles is not None else infer_roles(c, mode=mode)
    rails = {n for n, r in rm.roles.items() if r.role in ("supply", "ground")}
    dk = device_colours(c, rm, iters=4)
    by = {d.name: d for d in c.devices}
    cn = _conns(c)
    mirrors = _find_mirrors(c, rm, dk)
    seeds, derived, node_devs = _seeds_and_trees(c, rm, mirrors, dk, extend)
    if seeds or derived:
        cands, best, alt, agree, clash = _select(seeds, derived)
        comps, banks = _composites(c, seeds, derived, node_devs, alt, cands, rails) if seeds else ([], [])
    else:
        cands, comps, banks = [], [], []
    for k in cands:
        if k.kind == "derived":
            pm = [seeds[p].margin for p in k.parents if p in seeds and seeds[p].status == "accepted"]
            k.margin = max(pm) if pm else 0.0
        k.confidence = logistic(k.margin)
    pairs = sorted(tuple(sorted(k.devices)) for k in cands if k.status == "accepted")
    use = Counter(d for p in pairs for d in p)
    if any(v != 1 for v in use.values()):
        raise AssertionError(f"one-partner invariant violated: {pairs}")
    # tails (deduplicated) of accepted and bank seeds
    tails = set()
    for k in seeds.values():
        if k.status in ("accepted", "bank") and k.node not in rails:
            for d, r in cn[k.node]:
                if d.kind in TR and r in ("d", "c") and d.name not in k.devices:
                    tails.add(d.name)
    # cascodes: an intermediate net with exactly two channel terminals, the lower device not a tail
    trans = sorted((d for d in c.devices if d.kind in TR), key=lambda d: (dk[d.name], d.name))
    cascodes = []
    for a in trans:
        for b in trans:
            if b is a or b.kind != a.kind:
                continue
            mid = _drn(a)
            if mid == _src(b) and mid not in rails and len(cn[mid]) == 2 and a.name not in tails:
                cascodes.append((a.name, b.name))
    inverters = []
    for n_ in [d for d in trans if d.kind == "nmos"]:
        for p_ in [d for d in trans if d.kind == "pmos"]:
            if n_.pins["g"] == p_.pins["g"] and n_.pins["d"] == p_.pins["d"]:
                inverters.append((n_.name, p_.name))
    # axis groups: accepted seeds united through a shared common node (all seeds of one node share one axis, I6 §4.5
    # (b)); a derived pair joins the axis of its first accepted parent seed (canonical order). Agreement between seeds
    # of different nodes is rewarded in the selection (beta) but does not force one axis: two stages linked by one
    # mirrored net keep their own axes, so each stage's tail can sit on its own axis (I6 contract
    # test_valid_pairs_keep_mirror_symmetry_and_tail_on_axis; with one shared axis the two tails compete for one slot).
    acc = [k for k in cands if k.status == "accepted"]
    uf = {k.devices: k.devices for k in acc}

    def find(x):
        while uf[x] != x:
            uf[x] = uf[uf[x]]
            x = uf[x]
        return x
    owner = defaultdict(list)
    for k in acc:
        if k.kind in ("diff", "cc") and k.node not in rails:
            owner[("node", k.node)].append(k.devices)
        elif k.kind == "derived":
            par = [p for p in k.parents if p in seeds and seeds[p].status == "accepted"]
            if par:
                # the parent the pair is channel-connected to (same stage), else the first parent (canonical order)
                kn = {n for d in k.devices for n in by[d].pins.values()} - rails

                def chan(p):
                    return sum(1 for d in p for r, n in by[d].pins.items()
                               if n in kn and not (by[d].kind in TR and r in ("g", "b")))
                best = max(par, key=lambda p: (chan(p), -par.index(p)))
                owner[("seed", best)].extend([best, k.devices])
    for ks in owner.values():
        for a_, b_ in zip(ks, ks[1:]):
            uf[find(a_)] = find(b_)
    groups = defaultdict(list)
    for k in acc:
        groups[find(k.devices)].append(tuple(sorted(k.devices)))
    axis_groups = sorted(sorted(g) for g in groups.values())
    self_sym = sorted({d for x in comps for d in list(x["tail"]) + list(x["extras"])} - set(use))
    st = Structures(
        diff_pairs=sorted(tuple(sorted(k.devices)) + (k.node,) for k in seeds.values()
                          if k.status == "accepted" and k.kind == "diff"),
        mirrors=[(m["devices"], m["gate"], m["ref"]) for m in mirrors],
        cascodes=sorted(cascodes), cross_coupled=sorted(tuple(sorted(k.devices)) for k in seeds.values()
                                                        if k.status == "accepted" and k.kind == "cc"),
        inverters=sorted(inverters), tails=sorted(tails), sym_pairs=pairs, self_sym=self_sym,
        candidates=cands, composites=comps, banks=banks, axis_groups=axis_groups, version="r3")
    from .symmetry import matched_branches
    mb = matched_branches(c, [k.devices for k in cands if k.status == "accepted"
                             and k.kind in ("diff", "cc") and k.margin >= 0.5],
                          st.sym_pairs, st.axis_groups,
                          {n for n in c.nets() if rm.is_rail(n) or rm.is_body(n)})
    st.protected_pairs, st.symmetry_evidence = mb.pairs, mb.evidence
    st.sym_pairs = sorted(set(st.sym_pairs) | set(mb.pairs))
    st.axis_groups = mb.groups
    rm2 = control_roles(c, st, rm)
    st.roles = rm2
    st.net_roles = dict(rm2.roles)
    if rm2.mode == "name_free":
        st.ports_in = sorted(n for n, r in rm2.roles.items() if r.role == "signal_in")
        st.ports_bias = sorted(n for n, r in rm2.roles.items() if r.role == "bias")
    else:
        for net in sorted(cn):
            cls = _classify_port_r3(net, c)
            if cls == "in":
                st.ports_in.append(net)
            elif cls == "out":
                st.ports_out.append(net)
            elif cls == "bias":
                st.ports_bias.append(net)
            elif cls == "clk":
                st.ports_clk.append(net)
    return st


__all__ = ["Structures", "Candidate", "recognize", "classify_port", "clock_like", "upper_lower", "tokens",
           "env_cfg", "MOS", "BJT", "TR", "SYM2T"]
