"""Circuit brief, house rules, prior proposal and exemplars for the round-7 studio (builder B).

What an analog engineer reads off a netlist before drawing it, ordered by evidence (after the virtuoso-bridge netlist
skill and the analog-canvas circuit-reading guide: electrical facts first, then recognised structures with their
evidence, then signal / feedback paths, then hypotheses; drawing choices are left to the house rules):

  facts        ports (declared order, name class, topological direction), rails, devices with models and size
               parameters, hierarchy (sub-circuit definitions and instances), .param lines, high fan-out nets,
               coupled windings (mutual inductances, K cards: which inductors form a transformer; a cell's
               coefficient resolved per instance, so windings with k=0 everywhere are said to be uncoupled)
  structures   differential pairs, current mirrors (reference and outputs), loads, tails, cascodes, bias branches,
               CMFB, clocked switches, cross-coupled pairs, inverters, transformers (from K cards; listed last) -
               each with its evidence and a confidence:
                 high    topology and an independent cue agree (names, or matched sizes when sizes vary at all)
                 medium  topology alone
                 low     only a name cue, or the cues conflict (e.g. a "pair" whose gates are clocks)
  paths        main signal paths from the input nets to the output nets, feedback / compensation elements, DC
               current branches (supply -> ground)
  hypotheses   weak inferences (circuit function, port directions not given by names, unnamed bias lines),
               explicitly marked as such

Public API
  brief(session) -> str              compact prompt text (about 2.5k tokens for 30 devices; grouped when large)
  brief_data(session) -> dict        the same content as JSON-able data
  house_rules(conventions=None) -> str   knowledge/house_rules.md with every {{...}} target filled from
                                     knowledge/learned_conventions.json (dev official drawings)
  propose(session, prior=None) -> dict   the learned prior's plan, every decision with a confidence and a one-line
                                     rationale, plus label-net / port-side / orientation suggestions from the learned
                                     statistics
  exemplars(session, k)              re-exported from n2s.topo_sim (dev official drawings only)

`session` may be a studio Session (uses .circuit, .st, .deck_text, .name) or a netlist.Circuit.
"""
from __future__ import annotations

import json
import math
import re
from collections import defaultdict
from pathlib import Path

from ..netlist import Circuit, Coupling, coupling_groups, is_ground, is_supply, resolve_coupling
from ..recognize import classify_port, recognize

KNOW = Path(__file__).resolve().parent / "knowledge"
CONVENTIONS = KNOW / "learned_conventions.json"
HOUSE_RULES = KNOW / "house_rules.md"
PRIOR_PATH = Path(__file__).resolve().parents[3] / "models/r7/layout_prior.pkl"

MOS = ("nmos", "pmos")
BJT = ("npn", "pnp")
TRANS = MOS + BJT + ("njfet", "pjfet")
CTRL = {"nmos": "g", "pmos": "g", "njfet": "g", "pjfet": "g", "npn": "b", "pnp": "b"}
DRAIN = {"nmos": "d", "pmos": "d", "njfet": "d", "pjfet": "d", "npn": "c", "pnp": "c"}
SOURCE = {"nmos": "s", "pmos": "s", "njfet": "s", "pjfet": "s", "npn": "e", "pnp": "e"}
SIZE_KEYS = ("w", "l", "nf", "m", "mult", "nfin", "value", "area")
CLOCK_RE = re.compile(r"clk|phi|ph\d|^ck|clock|^en$|^enb$|^en_|_en$|^rst|reset|^sample|^samp|^track|^hold|^trk",
                      re.I)
BIAS_DEV_RE = re.compile(r"bias|ref|tail|cs|load", re.I)
LARGE = 40                      # devices: above this the brief lists devices by group


# ============================================================================ small helpers
def _circuit(obj) -> Circuit:
    if isinstance(obj, Circuit):
        return obj
    c = getattr(obj, "circuit", None)
    if c is None:
        raise TypeError(f"brief: need a Session or a Circuit, got {type(obj).__name__}")
    return c


def _rail(n) -> bool:
    return bool(n) and (is_ground(n) or is_supply(n))


def _ctrl(d):
    r = CTRL.get(d.kind)
    return d.pins.get(r) if r else None


def _drn(d):
    r = DRAIN.get(d.kind)
    return d.pins.get(r) if r else None


def _src(d):
    r = SOURCE.get(d.kind)
    return d.pins.get(r) if r else None


def _diode(d) -> bool:
    return d.kind in TRANS and _ctrl(d) is not None and _ctrl(d) == _drn(d)


def is_clock(net: str | None) -> bool:
    return bool(net) and not _rail(net) and (classify_port(net) == "clk" or bool(CLOCK_RE.search(net)))


def net_class(net: str) -> str:
    """rail_supply | rail_ground | bias | clk | in | out | other (named, unclassified) | internal (auto name)."""
    if is_ground(net):
        return "rail_ground"
    if is_supply(net):
        return "rail_supply"
    if is_clock(net):
        return "clk"
    c = classify_port(net)
    return "internal" if c is None else c


def _size(d) -> tuple:
    p = {k.lower(): str(v) for k, v in (d.params or {}).items()}
    return (d.kind, str(d.model or ""), tuple(p.get(k, "") for k in ("w", "l", "nf", "m", "mult", "nfin")))


def _fmt_params(d, n: int = 6) -> str:
    p = d.params or {}
    keys = [k for k in p if k.lower() in SIZE_KEYS] + [k for k in p if k.lower() not in SIZE_KEYS]
    keys = [k for k in keys if k.lower() not in ("ctrl",)]
    out = " ".join(f"{k}={p[k]}" for k in keys[:n])
    return out + (" ..." if len(keys) > n else "")


_SUFFIX_PAIRS = (("p", "n"), ("p", "m"), ("+", "-"), ("plus", "minus"), ("_p", "_n"), ("pos", "neg"))


def name_pairs(nets) -> list[tuple[str, str]]:
    """Differential / complementary name pairs among `nets`: vinp/vinn, outp/outm, in+/in-, x/xb, and numbered
    twins x1/x2 of one input or output class with no x3."""
    S = {n.lower(): n for n in nets}
    out: list = []
    for a_l, a in sorted(S.items()):
        m_idx = re.match(r"^(.*?)(_?\d+|<\d+>|\[\d+\])$", a_l)       # vinp0 / vinp<3>: pair the stem, keep the index
        forms = [(a_l, "")] + ([(m_idx.group(1), m_idx.group(2))] if m_idx and m_idx.group(1) else [])
        for stem, idx in forms:
            for x, y in _SUFFIX_PAIRS:
                if stem.endswith(x) and len(stem) > len(x):
                    b_l = stem[: -len(x)] + y + idx
                    if b_l in S:
                        out.append((a, S[b_l]))
            if stem + "b" + idx in S:
                out.append((a, S[stem + "b" + idx]))
        m = re.match(r"^(.+?)(_?)1$", a_l)
        if m:
            b_l, third = m.group(1) + m.group(2) + "2", m.group(1) + m.group(2) + "3"
            cls = classify_port(a)
            if b_l in S and third not in S and cls in ("in", "out") and classify_port(S[b_l]) == cls:
                out.append((a, S[b_l]))
    seen, res = set(), []
    for a, b in out:
        k = frozenset((a, b))
        if a != b and k not in seen:
            seen.add(k)
            res.append((a, b))
    return res


def _compress_names(names: list[str], limit: int = 14) -> str:
    """M1,M2,M3,M7 -> 'M1-M3, M7' (runs of one prefix with consecutive numbers)."""
    def key(n):
        m = re.match(r"^(.*?)(\d+)$", n)
        return (m.group(1), int(m.group(2))) if m else (n, -1)
    items = sorted(names, key=key)
    runs, cur = [], []
    for n in items:
        p, k = key(n)
        if cur and k >= 0 and cur[-1][0] == p and cur[-1][1] == k - 1:
            cur.append((p, k, n))
        else:
            if cur:
                runs.append(cur)
            cur = [(p, k, n)]
    if cur:
        runs.append(cur)
    parts = [r[0][2] if len(r) == 1 else (f"{r[0][2]},{r[1][2]}" if len(r) == 2 else f"{r[0][2]}-{r[-1][2]}")
             for r in runs]
    if len(parts) > limit:
        parts = parts[:limit] + [f"... ({len(names)} total)"]
    return ", ".join(parts)


PASSIVE = ("res", "cap", "ind", "diode")
CTRL_SRC = ("switch", "vcvs", "vccs")              # devices with control pins cp / cn


def _pin_class(d, role: str) -> str:
    """Electrical direction of one pin, seen from its net:
      control  the net drives it: a gate / base, a switch or vcvs / vccs control pin (cp, cn), an input-, bias- or
               clock-named cell pin
      drive    it drives the net: a transistor channel terminal (drain / collector, source / emitter of a follower),
               a controlled-source output, an independent source, an output-named cell pin
      passive  bidirectional: resistor, capacitor, inductor, diode, switch channel (p, n)
      bulk     a MOS bulk
      cell     a cell pin whose name gives no direction"""
    k = d.kind
    if k in MOS and role == "b":
        return "bulk"
    if k in TRANS:
        return "control" if role == CTRL.get(k) else "drive"
    if k in CTRL_SRC and role in ("cp", "cn"):
        return "control"
    if k in PASSIVE or k == "switch":
        return "passive"
    if k == "subckt":
        c = classify_port(role)
        return "control" if c in ("in", "bias", "clk") else "drive" if c == "out" else "cell"
    return "drive"                                  # vsrc, isrc, controlled-source outputs


_CLASS_WORD = {"res": "R", "cap": "C", "ind": "L", "diode": "diode", "switch": "switch channel"}


def _topology(ctx, net: str) -> str:
    """Compact description of how a port connects (exact): which pin classes are on it."""
    cl = ctx.classes(net)
    if not cl:
        return "unconnected"
    parts = []
    if cl.get("control"):
        ks = set(cl["control"])
        what = "/".join(w for w, hit in (("gates", ks & set(TRANS)), ("switch controls", "switch" in ks),
                                         ("source controls", ks & {"vcvs", "vccs"}), ("cell inputs", "subckt" in ks))
                        if hit)
        parts.append(f"drives {what}")
    if cl.get("drive"):
        parts.append("driven (channel / source output)")
    if cl.get("passive"):
        parts.append("passive (" + ", ".join(dict.fromkeys(_CLASS_WORD.get(k, k) for k in cl["passive"])) + ")")
    if cl.get("cell"):
        parts.append("cell pins (direction not given)")
    if cl.get("bulk"):
        parts.append("MOS bulk")
    if len(parts) == 1 and parts[0].startswith("drives "):
        return parts[0] + " only"
    return " + ".join(parts)


class _Ctx:
    """Netlist facts shared by the analyses."""

    def __init__(self, c: Circuit, st=None):
        self.c = c
        self.st = st or recognize(c)
        self.by = {d.name: d for d in c.devices}
        self.pins: dict = defaultdict(list)                  # net -> [(dev, role)] (MOS bulk excluded)
        for d in c.devices:
            for r, n in d.pins.items():
                if n and not (d.kind in MOS and r == "b"):
                    self.pins[n].append((d.name, r))
        self.gate_of: dict = defaultdict(list)               # net -> devices whose control pin is on it
        for d in c.devices:
            g = _ctrl(d)
            if g:
                self.gate_of[g].append(d.name)
        # every pin of a net by its electrical direction (port directions, the facts' topology): see _pin_class
        self.pin_classes: dict = defaultdict(list)           # net -> [(dev, role, class, kind)] (bulk included)
        for d in c.devices:
            for r, n in d.pins.items():
                if n:
                    self.pin_classes[n].append((d.name, r, _pin_class(d, r), d.kind))
        self.declared = [p for p in (c.ports or []) if p]
        self.supply = sorted({n for n in c.nets() if is_supply(n)})
        self.ground = sorted({n for n in c.nets() if is_ground(n)})
        sizes: dict = defaultdict(set)
        for d in c.devices:
            sizes[d.kind].add(_size(d))
        self.sizes_vary = {k: len(v) > 1 for k, v in sizes.items()}
        # rail-like nets: a non-rail net that is the source / emitter of >= 3 transistors of one kind, carries no
        # transistor drain / collector and is a declared port or driven by a voltage source (an LDO's VIN, a second
        # supply under another name). Not a pair's common source; excluded from signal paths.
        srcs: dict = defaultdict(lambda: defaultdict(int))
        drains = set()
        vsrc = set()
        for d in c.devices:
            if d.kind in TRANS:
                if _src(d):
                    srcs[_src(d)][d.kind] += 1
                if _drn(d):
                    drains.add(_drn(d))
            elif d.kind == "vsrc":
                vsrc.update(d.pins.values())
        self.rail_like = sorted(n for n, k in srcs.items() if not _rail(n) and max(k.values()) >= 3
                                and n not in drains and (n in self.declared or n in vsrc))
        self.pairs = name_pairs([n for n in c.nets() if not _rail(n)])
        self.pair_of = {}
        for a, b in self.pairs:
            self.pair_of.setdefault(a, b)
            self.pair_of.setdefault(b, a)

    def matched(self, a: str, b: str):
        """True / False when sizes are informative for this device kind, None when they say nothing."""
        da, db = self.by[a], self.by[b]
        if da.kind != db.kind or not self.sizes_vary.get(da.kind):
            return None
        return _size(da) == _size(db)

    def classes(self, net: str) -> dict:
        """{pin class: [device kinds]} of the pins on `net` (see _pin_class)."""
        out: dict = defaultdict(list)
        for _dn, _r, cls, kind in self.pin_classes.get(net, []):
            out[cls].append(kind)
        return out

    def driven(self, net: str) -> bool:
        """A driving terminal is on it: a transistor channel (drain, collector, source of a follower), the output of a
        controlled source, an independent source, or an output-named cell pin. Passive and switch channels are
        bidirectional and do not count; nor do control inputs (gates, switch / controlled-source controls)."""
        return any(cls == "drive" for _dn, _r, cls, _k in self.pin_classes.get(net, []))

    def controls(self, net: str) -> bool:
        """A control input is on it: a gate / base, a switch or controlled-source control pin, an input-named cell
        pin."""
        return any(cls == "control" for _dn, _r, cls, _k in self.pin_classes.get(net, []))


# ============================================================================ facts
def _deck_params(text: str | None) -> list[str]:
    if not text:
        return []
    out = []
    for line in text.splitlines():
        s = line.strip()
        if re.match(r"^(\.param|parameters)\b", s, re.I):
            out.append(s[:160])
        m = re.match(r"^\.subckt\s+(\S+).*?\b(params?:)(.*)$", s, re.I)
        if m:
            out.append(f".subckt {m.group(1)} {m.group(2)}{m.group(3)}"[:160])
    return out[:12]


def _k_value(ks) -> str:
    vals = sorted({str(k.value) for k in ks})
    return f"k={vals[0]}" if len(vals) == 1 else ", ".join(f"{k.name} k={k.value}" for k in ks)


def windings(couplings, devices=()) -> list[dict]:
    """Coupled windings of one scope: per connected group of inductors over the K cards, {inductors, couplings,
    hub, text}. A group whose couplings all join one winding to each of the others is a transformer whose
    windings share that winding (`hub`): "Lp1a, Lp1b, Lp2 share winding Ls (KTF3, KTF4, KTF5; k=1)". Inductor
    names are spelled like the scope's `devices` when given (K cards reference them case-insensitively)."""
    if devices:
        couplings = [Coupling(k.name, resolve_coupling(k, devices), k.value) for k in couplings]
    out = []
    for members, ks in coupling_groups(couplings):
        names = [k.name for k in ks]
        sets = [{x.lower() for x in k.inductors} for k in ks]
        hub = None
        if len(members) > 2 and all(len(x) == 2 for x in sets):
            common = set.intersection(*sets)
            if len(common) == 1:
                hub = next(m for m in members if m.lower() in common)
        if len(members) == 2:
            text = f"{members[0]} and {members[1]} coupled ({', '.join(names)}; {_k_value(ks)})"
        elif hub is not None:
            others = [m for m in members if m != hub]
            text = f"{', '.join(others)} share winding {hub} ({', '.join(names)}; {_k_value(ks)})"
        else:
            text = (f"{', '.join(members)} coupled pairwise ("
                    + "; ".join(f"{k.name}: {'-'.join(k.inductors)}" for k in ks) + f"; {_k_value(ks)})")
        out.append({"inductors": members, "couplings": names, "hub": hub, "text": text})
    return out


def _resolve_k(value, defaults: dict, params: dict):
    """(text, number or None) of a coupling coefficient in one instance: a plain number, or a braced parameter
    name (`{k}`) looked up in the instance's parameters, then the definition's defaults. Anything else (an
    expression) is not resolved: (value as written, None)."""
    from ..verify import parse_number

    t = str(value).strip()
    m = re.fullmatch(r"\{\s*([A-Za-z_]\w*)\s*\}", t)
    if m:
        key = m.group(1).lower()
        got = (params or {}).get(key, (defaults or {}).get(key))
        if got is None:
            return t, None
        t = str(got).strip()
    return t, parse_number(t)


def cell_windings(sub: Circuit, instances) -> list[str]:
    """The coupled windings of a cell, as windings() says them, with the coefficient resolved per instance
    (_resolve_k, the cell's `params:` defaults and each instance's parameters). Review finding: ct_inductor's
    `K12 L1 L2 {k}` has k=0 in the definition and in every instance, so its halves are not magnetically coupled;
    such a group is said to be uncoupled. Instances with different values are listed. A coefficient that is a
    literal, an unresolved expression, or the same non-zero value everywhere keeps the windings() text."""
    out = []
    ks_by = {k.name: k for k in sub.couplings}
    defaults = getattr(sub, "params", None) or {}
    for w in windings(sub.couplings, sub.devices):
        ks = [ks_by[n] for n in w["couplings"] if n in ks_by]
        braced = any(re.fullmatch(r"\{\s*[A-Za-z_]\w*\s*\}", str(k.value).strip()) for k in ks)
        if not instances or not braced:
            out.append(w["text"])
            continue
        per = {d.name: [_resolve_k(k.value, defaults, d.params) for k in ks] for d in instances}
        vals = [v for got in per.values() for _t, v in got]
        dflt = [_resolve_k(k.value, defaults, {})[1] for k in ks]
        names = ", ".join(f"{k.name} k={k.value}" for k in ks)
        members = " and ".join(w["inductors"]) if len(w["inductors"]) == 2 else ", ".join(w["inductors"])
        inst = ", ".join(per)
        if vals and all(v is not None and v == 0.0 for v in vals):
            where = ("in the definition and in every instance" if all(v == 0.0 for v in dflt)
                     else "in every instance")
            out.append(f"{members} not magnetically coupled: {names} = 0 {where} ({inst})")
        elif len({tuple(t for t, _v in got) for got in per.values()}) > 1:
            out.append(f"{members} coupled ({names}; per instance: "
                       + ", ".join(f"{n} " + "/".join(t for t, _v in got) for n, got in per.items()) + ")")
        else:
            out.append(w["text"])
    return out


def facts(c: Circuit, deck_text: str | None = None, ctx: _Ctx | None = None) -> dict:
    ctx = ctx or _Ctx(c)
    ports = []
    names = ctx.declared or [n for n in c.nets() if classify_port(n) in ("in", "out", "bias", "clk")]
    for p in names:
        cls = net_class(p)
        topo = "rail" if cls.startswith("rail") else _topology(ctx, p)
        ports.append({"net": p, "class": cls, "topology": topo, "declared": p in ctx.declared})
    devs = []
    for d in c.devices:
        devs.append({"name": d.name, "kind": d.kind, "model": str(d.model or ""),
                     "pins": {r: n for r, n in d.pins.items()}, "params": _fmt_params(d)})
    hier = []
    for name, sub in (c.subckts or {}).items():
        kinds = defaultdict(int)
        for d in sub.devices:
            kinds[d.kind] += 1
        inst = [d.name for d in c.devices if d.kind == "subckt" and d.model == name]
        every = [d for sc in (c, *(c.subckts or {}).values()) for d in sc.devices
                 if d.kind == "subckt" and d.model == name]          # instances in every scope (coefficients)
        hier.append({"cell": name, "ports": list(sub.ports), "n_devices": len(sub.devices),
                     "kinds": dict(sorted(kinds.items())), "instances": inst,
                     **({"windings": cell_windings(sub, every)} if sub.couplings else {})})
    undefined = sorted({d.model for d in c.devices if d.kind == "subckt" and d.model not in (c.subckts or {})})
    fan = sorted(((n, len(v)) for n, v in ctx.pins.items() if not _rail(n) and len(v) >= 4), key=lambda t: -t[1])
    kinds = defaultdict(int)
    for d in c.devices:
        kinds[d.kind] += 1
    return {"cell": c.name, "n_devices": len(c.devices), "n_nets": len(c.nets()), "kinds": dict(sorted(kinds.items())),
            "ports": ports, "rails": {"supply": ctx.supply, "ground": ctx.ground}, "devices": devs,
            "rail_like": ctx.rail_like,
            "hierarchy": hier, "black_boxes": undefined, "parameters": _deck_params(deck_text),
            "high_fanout_nets": fan[:12], "name_pairs": [list(p) for p in ctx.pairs],
            "couplings": [{"name": k.name, "inductors": list(k.inductors), "value": str(k.value)}
                          for k in (c.couplings or [])],
            "windings": windings(c.couplings or [], c.devices)}


# ============================================================================ structures
def _conf(topology: bool, cue: bool, conflict: bool = False) -> str:
    if conflict:
        return "low"
    if topology and cue:
        return "high"
    if topology:
        return "medium"
    return "low"


def structures(c: Circuit, st=None, ctx: _Ctx | None = None) -> list[dict]:
    """Recognised structures, each {id, type, devices, roles, nets, evidence, confidence}. Order: differential pairs,
    tails, loads / mirrors, cascodes, cross-coupled pairs, inverters, bias branches, CMFB, clocked switches."""
    ctx = ctx or _Ctx(c, st)
    st, by = ctx.st, ctx.by
    out: list[dict] = []

    def add(typ, devices, roles, nets, evidence, conf):
        out.append({"id": f"S{len(out) + 1}", "type": typ, "devices": list(devices), "roles": roles, "nets": nets,
                    "evidence": [e for e in evidence if e], "confidence": conf})
        return out[-1]

    # ---------------------------------------------------------------- differential pairs
    pair_ids: dict = {}
    xc = {frozenset(t) for t in st.cross_coupled}
    groups: dict = defaultdict(set)
    for a, b, s in st.diff_pairs:
        groups[s].update((a, b))
    for s, devs_ in sorted(groups.items()):
        if s in ctx.rail_like:
            continue
        if len(devs_) >= 4 and not any(ctx.pair_of.get(_ctrl(by[x])) == _ctrl(by[y])
                                       for x in devs_ for y in devs_ if x != y):
            add("source_coupled_group", sorted(devs_), {"members": sorted(devs_)}, {"common": s},
                [f"{len(devs_)} {by[next(iter(devs_))].kind} devices share source {s}; no name pair among their "
                 f"gates: not one differential pair"], "low")
    for a, b, s in st.diff_pairs:
        if frozenset((a, b)) in xc or s in ctx.rail_like:
            continue                                   # a cross-coupled pair is reported as a latch below
        if len(groups[s]) >= 4 and ctx.pair_of.get(_ctrl(by[a])) != _ctrl(by[b]):
            continue                                   # summarised as a source-coupled group
        da, db = by[a], by[b]
        ga, gb = _ctrl(da), _ctrl(db)
        ev = [f"{a},{b}: same type ({da.kind}), common {'source' if da.kind in MOS else 'emitter'} {s} (not a rail), "
              f"distinct gates {ga}/{gb} and drains {_drn(da)}/{_drn(db)}"]
        cue, conflict = False, False
        if ctx.pair_of.get(ga) == gb:
            cue = True
            ev.append(f"gate nets {ga}/{gb} are a differential name pair")
        elif classify_port(ga) == "in" and classify_port(gb) == "in":
            cue = True
            ev.append(f"both gates are input-named ({ga}, {gb})")
        m = ctx.matched(a, b)
        if m is True:
            cue = True
            ev.append("matched model and size")
        elif m is False:
            ev.append("sizes differ (weakens the pair)")
        if is_clock(ga) or is_clock(gb):
            conflict = True
            ev.append(f"gate {ga if is_clock(ga) else gb} is clock-named: more likely clocked switches than a pair")
        elif _ctrl(da) and (_rail(ga) or _rail(gb)):
            conflict = True
            ev.append("a gate is on a rail: not a signal pair")
        if _drn(da) and ctx.pair_of.get(_drn(da)) == _drn(db):
            cue = True
            ev.append(f"drains {_drn(da)}/{_drn(db)} are a differential name pair")
        s_ = add("diff_pair", (a, b), {"halves": [a, b]},
                 {"common": s, "gates": [ga, gb], "drains": [_drn(da), _drn(db)]}, ev, _conf(True, cue, conflict))
        pair_ids[(a, b)] = s_["id"]

    # name-only input pairs: gates on an input name pair, but no common source (low confidence)
    in_pair = {x for p_ in pair_ids for x in p_}
    for na, nb in ctx.pairs:
        if net_class(na) != "in":
            continue
        for xa in ctx.gate_of.get(na, []):
            for xb in ctx.gate_of.get(nb, []):
                da, db = by[xa], by[xb]
                if xa in in_pair or xb in in_pair or da.kind != db.kind or da.kind not in TRANS:
                    continue
                if _drn(da) == _drn(db):
                    continue                           # parallel: a common-mode sense pair, handled below
                add("diff_pair", (xa, xb), {"halves": [xa, xb]},
                    {"common": None, "gates": [na, nb], "drains": [_drn(da), _drn(db)]},
                    [f"{xa},{xb}: gates on the input name pair {na}/{nb}, same type ({da.kind})",
                     f"no common source ({_src(da)}/{_src(db)}): names only"], "low")
                in_pair.update((xa, xb))

    # ---------------------------------------------------------------- tails (transistor or passive / source)
    mirror_gate = {m[1] for m in st.mirrors}
    for (a, b), sid in pair_ids.items():
        s = next(t[2] for t in st.diff_pairs if (t[0], t[1]) == (a, b))
        conf_pair = next(x["confidence"] for x in out if x["id"] == sid)
        for dn, r in ctx.pins.get(s, []):
            if dn in (a, b):
                continue
            d = by[dn]
            if d.kind in TRANS and r == DRAIN.get(d.kind):
                g = _ctrl(d)
                ev = [f"{dn} drain on {s}, the common source of {sid} ({a},{b})"]
                cue = False
                if g in mirror_gate:
                    cue = True
                    ev.append(f"gate {g} is a mirror gate line (mirrored current source)")
                if classify_port(g or "") == "bias":
                    cue = True
                    ev.append(f"gate {g} is bias-named")
                if is_clock(g):
                    ev.append(f"gate {g} is clock-named: clocked tail")
                    cue = True
                if _rail(_src(d)):
                    ev.append(f"source on rail {_src(d)}")
                add("tail", (dn,), {"tail": dn, "pair": sid}, {"common": s, "gate": g}, ev,
                    _conf(True, cue, conf_pair == "low"))
            elif d.kind in ("isrc", "res") and any(_rail(n) for n in d.pins.values()):
                add("tail", (dn,), {"tail": dn, "pair": sid}, {"common": s},
                    [f"{d.kind} {dn} from the common source {s} of {sid} to a rail"],
                    _conf(True, d.kind == "isrc", conf_pair == "low"))

    # ---------------------------------------------------------------- mirrors and loads
    pair_drains = {}
    for (a, b), sid in pair_ids.items():
        for x in (a, b):
            pair_drains[_drn(by[x])] = (sid, x)
    for devs, g, diode in st.mirrors:
        outs = [x for x in devs if x != diode]
        dd = by[diode]
        s = _src(dd)
        ev = [f"{diode} diode-connected (gate = drain = {g}); {', '.join(outs)} on the same gate {g} and "
              f"{'source' if dd.kind in MOS else 'emitter'} {s}"]
        cue = False
        feed = list(dict.fromkeys(x for x, r in ctx.pins.get(g, []) if x not in devs))
        feeders = []
        for x in feed:
            k = by[x].kind
            if k == "isrc":
                feeders.append(f"current source {x}")
                cue = True
            elif k == "res":
                feeders.append(f"resistor {x}")
            elif k in TRANS and _drn(by[x]) == g:
                feeders.append(f"{k} {x}")
            elif k == "subckt":
                feeders.append(f"cell {x}")
        if feeders:
            ev.append(f"reference current from {', '.join(feeders[:3])}")
        if classify_port(g) == "bias" or g in ctx.declared:
            cue = True
            ev.append(f"gate line {g} is {'bias-named' if classify_port(g) == 'bias' else 'a declared port'}")
        ratios = [ctx.matched(diode, o) for o in outs]
        if any(r is not None for r in ratios):
            ev.append("output sizes " + ("equal to the reference" if all(ratios) else "differ from the reference "
                                         "(ratioed mirror)"))
        out_nets = [_drn(by[o]) for o in outs]
        loads = [(pair_drains[n][0], pair_drains[n][1]) for n in [g] + out_nets if n in pair_drains]
        typ = "mirror"
        roles = {"reference": diode, "outputs": outs}
        if loads:
            typ = "mirror_load"
            sids = sorted({x[0] for x in loads})
            ev.append(f"reference and outputs carry the drains of {', '.join(sids)}: active load")
            cue = True
            roles["load_of"] = sids
        add(typ, devs, roles, {"gate": g, "source": s, "outputs": out_nets}, ev, _conf(True, cue))
    mirror_devs = {x for m in st.mirrors for x in m[0]}
    for (a, b), sid in pair_ids.items():
        da, db = by[a], by[b]
        loads = []
        for x in (a, b):
            for dn, r in ctx.pins.get(_drn(by[x]), []):
                if dn in (a, b) or dn in mirror_devs:
                    continue
                d = by[dn]
                other = [n for rr, n in d.pins.items() if rr != r and not (d.kind in MOS and rr == "b")]
                if d.kind in ("res", "isrc", "ind") and any(_rail(n) for n in other):
                    loads.append((dn, f"{d.kind} to a rail"))
                elif d.kind in TRANS and r == DRAIN.get(d.kind) and d.kind != da.kind and _rail(_src(d)):
                    loads.append((dn, "diode-connected" if _diode(d) else f"current source (gate {_ctrl(d)})"))
        if loads:
            kinds = sorted({k for _x, k in loads})
            add("load", [x for x, _ in loads], {"of": sid}, {},
                [f"{', '.join(x for x, _ in loads)} on the drains of {sid}: {'; '.join(kinds)}"],
                _conf(True, len(loads) == 2))

    # ---------------------------------------------------------------- cascodes (stacked, gate held by a bias)
    tails = set(st.tails)
    diode_nets = {_ctrl(d) for d in c.devices if _diode(d)}
    for lo, up in st.cascodes:
        dl, du = by[lo], by[up]
        if lo in tails or up in tails or any(up in p_ for p_ in pair_ids):
            continue
        g = _ctrl(du)
        if g is None or g == _drn(du) or is_clock(g):
            continue
        ev = [f"{up} stacked on {lo} (same type, {lo}.{'d' if dl.kind in MOS else 'c'} = {up}."
              f"{'s' if du.kind in MOS else 'e'} = {_drn(dl)})"]
        cue, topo = False, False
        if classify_port(g) == "bias" or _rail(g):
            cue = True
            ev.append(f"gate of {up} on {'bias-named ' if not _rail(g) else 'rail '}{g}")
        if g in diode_nets or g in mirror_gate:
            topo = True
            ev.append(f"gate {g} is set by a diode-connected device (bias line)")
        if classify_port(g) in ("in",) or g in pair_drains:
            ev.append(f"gate {g} carries a signal: a stacked input, not a cascode")
            add("stack", (lo, up), {"lower": lo, "upper": up}, {"gate": g}, ev, "low")
            continue
        add("cascode", (lo, up), {"lower": lo, "upper": up}, {"gate": g, "node": _drn(dl)}, ev,
            "high" if cue and topo else "medium" if (cue or topo) else "low")

    # ---------------------------------------------------------------- latches and inverters
    for a, b in st.cross_coupled:
        da, db = by[a], by[b]
        if _drn(da) == _drn(db):
            continue                                   # parallel diode-connected devices, not a latch
        ev = [f"{a} gate = {b} drain ({_ctrl(da)}), {b} gate = {a} drain ({_ctrl(db)}), common source {_src(da)}"]
        cue = ctx.pair_of.get(_drn(da)) == _drn(db)
        if cue:
            ev.append(f"outputs {_drn(da)}/{_drn(db)} are a name pair")
        clk = [n for n in c.nets() if is_clock(n)]
        if clk:
            ev.append(f"clock nets present ({', '.join(clk[:3])}): regenerative latch")
        add("cross_coupled", (a, b), {"pair": [a, b]}, {"nodes": [_drn(da), _drn(db)]}, ev,
            _conf(True, cue or bool(clk)))
    inv_io = {(_ctrl(by[n]), _drn(by[n])) for n, _p in st.inverters if _ctrl(by[n]) != _drn(by[n])}
    for n, p in st.inverters:
        dn_ = by[n]
        i, o = _ctrl(dn_), _drn(dn_)
        if i == o:
            continue                                   # two diode-connected devices on one node, not an inverter
        cue = classify_port(i) == "in" or classify_port(o) == "out" or ctx.pair_of.get(i) == o
        ev = [f"{n}/{p} share gate {i} and drain {o}"] + ([f"named in/out ({i} -> {o})"] if cue else [])
        if (o, i) in inv_io:
            ev.append(f"back-to-back with the inverter driving {i}: a latch")
        add("inverter", (n, p), {"nmos": n, "pmos": p}, {"in": i, "out": o}, ev, _conf(True, cue))

    # ---------------------------------------------------------------- bias branches
    load_devs = {x for s_ in out if s_["type"] in ("mirror_load", "load") for x in s_["devices"]}
    pair_devs = {x for p_ in pair_ids for x in p_}
    for d in c.devices:
        if not _diode(d) or d.name in load_devs:
            continue
        g = _ctrl(d)
        users = [x for x in ctx.gate_of.get(g, []) if x != d.name]
        if not users:
            continue
        feed = list(dict.fromkeys(x for x, r in ctx.pins.get(g, []) if x != d.name and x not in users))
        signal = [x for x in [d.name] + users + feed
                  if x in pair_devs or classify_port(_ctrl(by[x]) or "") in ("in", "out") or
                  (by[x].kind in TRANS and _ctrl(by[x]) in pair_drains)]
        if signal:
            continue
        ev = [f"{d.name} diode-connected on {g}; {g} sets the gates of {_compress_names(users, 6)}"]
        if feed:
            ev.append(f"branch current through {', '.join(feed[:3])}")
        cue = classify_port(g) == "bias" or bool(BIAS_DEV_RE.search(d.name)) or any(by[x].kind == "isrc" for x in feed)
        if cue:
            ev.append("bias by name or fed by a current source")
        add("bias_branch", [d.name] + feed[:3], {"diode": d.name, "biases": users}, {"line": g}, ev,
            _conf(True, cue))

    # ---------------------------------------------------------------- common-mode sense pairs and CMFB
    cm_named = [n for n in c.nets() if re.search(r"cmfb|vcm|cm_?fb|^cm$|vocm", n, re.I)]
    pair_drain_pairs = {frozenset(x["nets"]["drains"]) for x in out if x["type"] == "diff_pair"}
    trs = [d for d in c.devices if d.kind in TRANS]
    for i_, da in enumerate(trs):
        for db in trs[i_ + 1:]:
            if da.kind != db.kind or _drn(da) != _drn(db) or _src(da) != _src(db):
                continue
            ga, gb = _ctrl(da), _ctrl(db)
            if not ga or not gb or ga == gb:
                continue
            named = ctx.pair_of.get(ga) == gb
            outs_ = named and (classify_port(ga) == "out" or frozenset((ga, gb)) in pair_drain_pairs)
            from_pair = frozenset((ga, gb)) in pair_drain_pairs
            if not (named or from_pair):
                continue
            ev = [f"{da.name},{db.name} in parallel (common drain {_drn(da)}, common source {_src(da)}), gated by "
                  f"{ga}/{gb}: they sense the common mode of {ga}/{gb}"]
            what = "cm_sense"
            if outs_ or from_pair:
                ev.append("the gates are the outputs: common-mode feedback sensing")
            elif classify_port(ga) == "in":
                ev.append("the gates are the inputs: an input replica / common-mode detector")
            add(what, (da.name, db.name), {"sense": [da.name, db.name]}, {"gates": [ga, gb], "node": _drn(da)}, ev,
                _conf(True, named and (outs_ or bool(cm_named))))
    out_pairs = [(a, b) for a, b in ctx.pairs if classify_port(a) == "out" or a in pair_drains]
    sense = []
    for a, b in out_pairs:
        na = {x for x, r in ctx.pins.get(a, []) if by[x].kind in ("res", "cap")}
        nb = {x for x, r in ctx.pins.get(b, []) if by[x].kind in ("res", "cap")}
        for x in sorted(na):                 # sorted: the brief must not depend on string-hash order
            for y in sorted(nb):
                ox = [n for n in by[x].pins.values() if n != a]
                oy = [n for n in by[y].pins.values() if n != b]
                if ox and oy and ox[0] == oy[0] and not _rail(ox[0]) and by[x].kind == by[y].kind:
                    sense.append((x, y, a, b, ox[0]))
    done = set()
    for x, y, a, b, mid in sense:
        if (x, y) in done:
            continue
        done.add((x, y))
        users = ctx.gate_of.get(mid, [])
        ev = [f"{x},{y} ({by[x].kind}) average {a}/{b} at {mid}"] + \
             ([f"{mid} drives the gates of {', '.join(users[:4])}"] if users else [])
        cue = mid in cm_named or any(n in cm_named for n in (a, b))
        add("cmfb", [x, y] + users[:4], {"sense": [x, y], "amplifier": users[:4]}, {"cm_node": mid}, ev,
            _conf(True, cue))
    if cm_named and not sense:
        users = sorted({x for n in cm_named for x in ctx.gate_of.get(n, [])})
        add("cmfb", users, {"controlled": users}, {"nets": cm_named},
            [f"common-mode net(s) by name: {', '.join(cm_named[:4])}"] +
            ([f"gates on them: {', '.join(users[:6])}"] if users else []), "low")

    # ---------------------------------------------------------------- clocked switches
    clk_nets = defaultdict(list)
    for d in c.devices:
        if d.kind == "switch":
            for n in [n for r, n in d.pins.items() if r in ("cp", "cn") and n and not _rail(n)]:
                clk_nets[n].append(d.name)
            continue
        g = _ctrl(d)
        if d.kind in MOS and is_clock(g):
            clk_nets[g].append(d.name)
    for n, ds in sorted(clk_nets.items()):
        roles = []
        for x in ds:
            d = by[x]
            ch = [d.pins.get("p"), d.pins.get("n")] if d.kind == "switch" else [_drn(d), _src(d)]
            roles.append("to rail" if any(_rail(v) for v in ch) else "pass")
        ev = [f"{n} drives {_compress_names(ds, 8)} ({sum(r == 'pass' for r in roles)} pass, "
              f"{sum(r == 'to rail' for r in roles)} to a rail)"]
        add("clocked_switches", ds, {"clock": n}, {"clock": n}, ev, "high" if is_clock(n) else "medium")

    # ---------------------------------------------------------------- transformers (K cards; listed last)
    for w in windings(c.couplings or [], c.devices):
        devs_ = [m for m in w["inductors"] if m in by]
        nets_ = {m: [n for n in by[m].pins.values()] for m in devs_}
        ev = [f"mutual inductance from the K cards: {w['text']}",
              "winding terminals: " + "; ".join(f"{m} {'-'.join(v)}" for m, v in nets_.items())]
        add("transformer", devs_, {"windings": w["inductors"], "couplings": w["couplings"], "hub": w["hub"]},
            nets_, ev, "high")
    return out


# ============================================================================ paths
def _signal_graph(ctx: _Ctx):
    """Directed net graph: control -> channel nets of transistors (weight 1 drain, 1.5 source), pass devices and
    passives both ways (1.5 / 2), cells from input-named pins to the others. Rails excluded."""
    import networkx as nx

    g = nx.DiGraph()

    skip = set(ctx.rail_like)

    def edge(u, v, dev, w, how):
        if not u or not v or u == v or _rail(u) or _rail(v) or u in skip or v in skip:
            return
        if g.has_edge(u, v) and g[u][v]["weight"] <= w:
            return
        g.add_edge(u, v, dev=dev, weight=w, how=how)

    for d in ctx.c.devices:
        k = d.kind
        if k in TRANS:
            gn, dn, sn = _ctrl(d), _drn(d), _src(d)
            if is_clock(gn):
                edge(dn, sn, d.name, 1.5, "pass")
                edge(sn, dn, d.name, 1.5, "pass")
                continue
            edge(gn, dn, d.name, 1.0, "g>d")
            edge(gn, sn, d.name, 1.5, "g>s")
            if k in BJT or k in MOS:
                edge(sn, dn, d.name, 2.0, "s>d")          # common-gate / common-base path
        elif k in ("res", "cap", "ind", "diode"):
            a, b = list(d.pins.values())[:2]
            edge(a, b, d.name, 2.0, k)
            edge(b, a, d.name, 2.0, k)
        elif k == "switch":
            a, b = d.pins.get("p"), d.pins.get("n")
            edge(a, b, d.name, 1.5, "pass")
            edge(b, a, d.name, 1.5, "pass")
        elif k in ("vcvs", "vccs"):
            for i in (d.pins.get("cp"), d.pins.get("cn")):
                for o in (d.pins.get("p"), d.pins.get("n")):
                    edge(i, o, d.name, 1.0, "ctrl")
        elif k == "subckt":
            ins = [n for r, n in d.pins.items() if classify_port(r) == "in"]
            others = [n for r, n in d.pins.items() if classify_port(r) not in ("in", "rail", "bias", "clk")]
            if ins:
                for i in ins:
                    for o in others:
                        edge(i, o, d.name, 1.0, "cell")
            else:
                nets = list(d.pins.values())
                for i in nets:
                    for o in nets:
                        edge(i, o, d.name, 1.5, "cell")
    return g


def _branches(ctx: _Ctx, limit: int = 8, max_len: int = 8, budget: int = 20000) -> list[list[str]]:
    """DC current branches: simple channel paths supply -> ground (MOS/BJT channels, R, L, diodes, current sources;
    no capacitors), shortest first."""
    adj: dict = defaultdict(list)
    for d in ctx.c.devices:
        if d.kind in TRANS:
            a, b = _drn(d), _src(d)
        elif d.kind in ("res", "ind", "diode", "isrc", "vsrc") or d.kind == "switch":
            a, b = list(d.pins.values())[:2]
        else:
            continue
        if a and b and a != b:
            adj[a].append((d.name, b))
            adj[b].append((d.name, a))
    out, work = [], 0
    for s in ctx.supply:
        stack = [(s, [s], [])]
        while stack and work < budget:
            work += 1
            net, nets, devs = stack.pop()
            if len(devs) >= max_len:
                continue
            for dn, nxt in sorted(adj[net], reverse=True):
                if dn in devs or nxt in nets or is_supply(nxt):
                    continue
                if is_ground(nxt):
                    seq = []
                    for k, x in enumerate(devs + [dn]):
                        seq += [nets[k], x]
                    out.append(seq + [nxt])
                else:
                    stack.append((nxt, nets + [nxt], devs + [dn]))
    out.sort(key=lambda p: (len(p), p))
    seen, res = set(), []
    for p in out:
        k = tuple(p[1::2])
        if k not in seen:
            seen.add(k)
            res.append(p)
        if len(res) >= limit:
            break
    return res


def paths(c: Circuit, st=None, ctx: _Ctx | None = None, structs: list | None = None) -> dict:
    import networkx as nx

    ctx = ctx or _Ctx(c, st)
    g = _signal_graph(ctx)
    nets = [n for n in c.nets() if not _rail(n) and n not in ctx.rail_like]
    ins = [n for n in nets if net_class(n) == "in"]
    outs = [n for n in nets if net_class(n) == "out"]
    basis = {"inputs": "names", "outputs": "names"}
    if not ins:
        structs = structures(c, ctx.st, ctx) if structs is None else structs
        halves = {x for s in structs if s["type"] == "diff_pair" and s["confidence"] != "low" for x in s["devices"]}
        ins = [p for p in ctx.declared if not _rail(p) and p not in ctx.rail_like and net_class(p) != "clk"
               and any(x in halves for x in ctx.gate_of.get(p, []))]
        if any(net_class(p) != "bias" for p in ins):
            ins = [p for p in ins if net_class(p) != "bias"]
        basis["inputs"] = "topology (declared ports on a pair's gates)"
        if not ins:
            ins = [p for p in ctx.declared if not _rail(p) and ctx.controls(p) and not ctx.driven(p)
                   and net_class(p) not in ("bias", "clk") and p not in ctx.rail_like]
            basis["inputs"] = "topology (declared ports on control pins, no driving pin)"
    if not outs:
        outs = [p for p in ctx.declared if not _rail(p) and ctx.driven(p) and p not in ins
                and net_class(p) not in ("bias", "clk") and p not in ctx.rail_like]
        basis["outputs"] = "topology (declared ports with a driving pin)"
        if not outs:                    # passive / switch channels are bidirectional: a last resort, said as such
            outs = [p for p in ctx.declared if not _rail(p) and p not in ins and ctx.classes(p).get("passive")
                    and not ctx.controls(p) and net_class(p) not in ("bias", "clk") and p not in ctx.rail_like]
            basis["outputs"] = ("topology (declared ports on passive / switch channels only; direction unknown)"
                                if outs else "topology (no declared port has a driving or passive pin)")
    sig = []
    for i in ins:
        for o in outs:
            if i == o or i not in g or o not in g:
                continue
            try:
                p = nx.shortest_path(g, i, o, weight="weight")
            except nx.NetworkXNoPath:
                continue
            steps = []
            for u, v in zip(p, p[1:]):
                e = g[u][v]
                steps.append({"from": u, "device": e["dev"], "how": e["how"], "to": v})
            sig.append({"from": i, "to": o, "steps": steps})
    sig.sort(key=lambda s: (len(s["steps"]), s["from"], s["to"]))
    depth = {}
    if ins:
        frontier = list(ins)
        for n in ins:
            depth[n] = 0
        while frontier:
            nxt = []
            for u in frontier:
                for v in g.successors(u) if u in g else []:
                    if v not in depth:
                        depth[v] = depth[u] + 1
                        nxt.append(v)
            frontier = nxt
    fb, seen = [], set()
    diode_lines = {_ctrl(d) for d in c.devices if _diode(d)}
    for d in c.devices:
        if d.kind in ("res", "cap"):
            a, b = list(d.pins.values())[:2]
            if a in depth and b in depth and abs(depth[a] - depth[b]) >= 2:
                hi, lo = (a, b) if depth[a] > depth[b] else (b, a)
                fb.append({"device": d.name, "kind": d.kind, "from": hi, "to": lo,
                           "evidence": f"{d.kind} {d.name} joins {hi} (depth {depth[hi]}) back to {lo} "
                                       f"(depth {depth[lo]})"})
                seen.add(d.name)
        elif d.kind in TRANS and not is_clock(_ctrl(d)) and net_class(_ctrl(d) or "") != "bias" \
                and _ctrl(d) not in diode_lines:
            gn = _ctrl(d)
            for ch in (_drn(d), _src(d)):
                if gn in depth and ch in depth and depth[ch] < depth[gn] and d.name not in seen and \
                        ch not in ins and depth[gn] - depth[ch] >= 1 and not _rail(ch):
                    fb.append({"device": d.name, "kind": d.kind, "from": gn, "to": ch,
                               "evidence": f"{d.name} gate on {gn} (depth {depth[gn]}) acts on {ch} "
                                           f"(depth {depth[ch]})"})
                    seen.add(d.name)
    for o in outs:
        for x in ctx.gate_of.get(o, []):
            if x not in seen and not _diode(ctx.by[x]) and x not in {s for fbk in fb for s in [fbk["device"]]}:
                ch = [n for n in (_drn(ctx.by[x]), _src(ctx.by[x])) if n and not _rail(n)]
                if any(n in depth and depth[n] < depth.get(o, 0) for n in ch):
                    fb.append({"device": x, "kind": ctx.by[x].kind, "from": o, "to": ch[0],
                               "evidence": f"output {o} drives the gate of {x}"})
                    seen.add(x)
    return {"inputs": ins, "outputs": outs, "basis": basis, "signal": sig[:8], "n_signal": len(sig),
            "feedback": fb[:8], "depth": {n: depth[n] for n in sorted(depth)}, "branches": _branches(ctx),
            "levels": stack_levels(c)}


def stack_levels(c: Circuit) -> dict:
    """Stacking level of each vertical device counted from the supply (n2s.place.analyze_devices: the level of its
    upper net; 0 = on the supply). {level: [devices]}; devices without a level are left out."""
    from ..place import analyze_devices

    try:
        infos, lvl = analyze_devices(c)
    except Exception:  # noqa: BLE001 - a circuit the analysis cannot orient simply has no levels
        return {}
    out: dict = defaultdict(list)
    for name, inf in infos.items():
        if inf.upper is None or not inf.vertical:
            continue
        lv = 0 if is_supply(inf.upper) else lvl.get(inf.upper)
        if lv is None or lv >= 10 ** 5:
            continue
        out[int(lv)].append(name)
    return {k: out[k] for k in sorted(out)}


# ============================================================================ hypotheses
def hypotheses(c: Circuit, ctx: _Ctx, structs: list, pth: dict) -> list[dict]:
    H = []

    def add(text, basis):
        H.append({"id": f"H{len(H) + 1}", "text": text, "basis": basis})

    types = defaultdict(list)
    for s in structs:
        types[s["type"]].append(s)
    kinds = {d.kind for d in c.devices}
    n_tr = sum(d.kind in TRANS for d in c.devices)
    dp = [s for s in types["diff_pair"] if s["confidence"] != "low"]
    if dp and (types["mirror_load"] or types["load"] or types["cascode"]) and not types["cross_coupled"]:
        p0 = dp[0]
        pd = [ctx.by[x] for x in p0["devices"]]
        drains = set(p0["nets"]["drains"])
        folded = any(d.kind in TRANS and d.kind != pd[0].kind and _src(d) in drains for d in c.devices)
        telescopic = any(d.kind == pd[0].kind and d.name not in p0["devices"] and _src(d) in drains
                         and net_class(_ctrl(d) or "") == "bias" for d in c.devices)
        second = []
        for n in drains:
            second += [x for x in ctx.gate_of.get(n, []) if x not in p0["devices"] and _rail(_src(ctx.by[x]))
                       and not any(x in m["devices"] for m in types["mirror_load"] + types["load"])]
        outs = [n for n in pth["outputs"]]
        fully = len(outs) >= 2 and any(ctx.pair_of.get(o) in outs for o in outs)
        parts = []
        basis = [f"input pair {p0['id']}"]
        if fully:
            parts.append("fully differential")
            basis.append("output name pair")
        if folded:
            parts.append("folded-cascode")
            basis.append("pair drains feed sources of opposite-type devices")
        elif telescopic:
            parts.append("telescopic-cascode")
            basis.append("pair drains feed sources of bias-gated same-type devices")
        if second:
            parts.append("two-stage")
            basis.append(f"second stage {', '.join(sorted(set(second))[:2])} driven by a pair drain")
        if not parts and types["mirror_load"] and len(outs) <= 1:
            parts.append("single-stage (5T-OTA family)")
            basis.append("mirror load, one output")
        comp = [f["device"] for f in pth["feedback"] if f["kind"] == "cap"]
        txt = " ".join(parts + ["amplifier"]) if parts else "differential amplifier"
        if types["cmfb"] or types["cm_sense"]:
            txt += " with common-mode feedback"
            basis.append("CM sensing devices")
        if comp:
            txt += f", compensation {', '.join(comp[:2])}"
        add(txt, "; ".join(basis))
    elif dp and types["cross_coupled"]:
        add("latch / comparator: input pair feeding a cross-coupled pair", "diff pair + cross-coupled pair")
    elif types["cross_coupled"]:
        add("regenerative latch or cross-coupled oscillator / SRAM-like cell", "cross-coupled pair")
    elif dp and types["load"]:
        add("differential amplifier with passive / current-source loads", "diff pair + loads")
    elif dp:
        add("differential stage", "diff pair")
    if BJT[0] in kinds or BJT[1] in kinds:
        bj_diode = [d.name for d in c.devices if d.kind in BJT and _diode(d)]
        if bj_diode and "res" in kinds:
            add("bandgap / PTAT-type reference (diode-connected BJTs with resistors)",
                f"diode-connected BJTs {', '.join(bj_diode[:4])} and resistors")
    if types["clocked_switches"] and "cap" in kinds:
        add("switched-capacitor / sampling circuit", "clocked switches with capacitors")
    if "ind" in kinds and n_tr:
        add("RF / LC circuit (inductors with active devices): LNA, oscillator or tuned stage", "inductors present")
    if types["inverter"] and len(types["inverter"]) >= 2 and not dp:
        add("logic / inverter chain or buffer", f"{len(types['inverter'])} inverters")
    if not n_tr and kinds & {"vccs", "vcvs", "cccs", "ccvs"}:
        add("small-signal / behavioural model (controlled sources, no transistors)", "controlled sources only")
    if types["mirror"] and not dp and not types["cross_coupled"]:
        add("current mirror / bias network", "mirrors without an input pair")
    # resistive feedback divider: output -> R -> tap -> R -> rail, the tap on a gate
    for o in pth["outputs"]:
        for r1, _ in ctx.pins.get(o, []):
            d1 = ctx.by[r1]
            if d1.kind != "res":
                continue
            tap = next((n for n in d1.pins.values() if n != o), None)
            if not tap or _rail(tap) or not ctx.gate_of.get(tap):
                continue
            r2 = [x for x, _ in ctx.pins.get(tap, []) if x != r1 and ctx.by[x].kind == "res"
                  and any(_rail(n) for n in ctx.by[x].pins.values())]
            if r2:
                pas = [d.name for d in c.devices if d.kind in ("pmos", "pnp", "nmos", "npn") and _drn(d) == o
                       and (_rail(_src(d)) or _src(d) in ctx.rail_like)]
                add(f"feedback divider {r1}/{r2[0]} from {o} to the gate(s) of {', '.join(ctx.gate_of[tap][:2])}"
                    + (f"; with pass device {pas[0]}: a linear regulator (LDO)" if pas else ""),
                    "resistor string from an output to a rail, its tap on a gate")
    for n in ctx.rail_like:
        k = sum(1 for d in c.devices if d.kind in TRANS and _src(d) == n)
        add(f"net {n} acts as a supply rail (source of {k} transistors, no drain on it); draw it like a rail",
            "topology; the name is not a rail name")
    # port directions that names do not give (passive and switch channels are bidirectional: no direction from them)
    for p in ctx.declared:
        cls = net_class(p)
        if cls in ("other", "internal") and p not in ctx.rail_like and not ctx.classes(p).get("cell"):
            if ctx.controls(p) and not ctx.driven(p):
                add(f"port {p} is probably an input ({_topology(ctx, p)}; no driving pin)",
                    "topology; name gives no class")
            elif ctx.driven(p) and not ctx.controls(p):
                add(f"port {p} is probably an output (a channel / source output drives it; it drives no control "
                    "pin)", "topology; name gives no class")
    # unnamed bias lines
    for s in types["bias_branch"]:
        line = s["nets"]["line"]
        if net_class(line) == "internal":
            add(f"net {line} is a bias line (set by diode-connected {s['roles']['diode']})", "topology only")
    for name, sub in (c.subckts or {}).items():
        low = name.lower()
        for key, what in (("opamp", "op-amp"), ("ota", "OTA"), ("amp", "amplifier"), ("comp", "comparator"),
                          ("inv", "inverter"), ("nand", "NAND"), ("nor", "NOR"), ("tg", "transmission gate"),
                          ("bias", "bias cell"), ("ref", "reference")):
            if key in low:
                add(f"cell {name} is probably a{'n' if what[0] in 'AEIOU' else ''} {what} (by its name)",
                    "cell name")
                break
    return H[:12]


# ============================================================================ the brief
def brief_data(session) -> dict:
    """Evidence-ordered understanding of the session's circuit (JSON-able)."""
    c = _circuit(session)
    st = getattr(session, "st", None)
    ctx = _Ctx(c, st)
    f = facts(c, getattr(session, "deck_text", None), ctx)
    structs = structures(c, ctx.st, ctx)
    pth = paths(c, ctx.st, ctx, structs)
    hyp = hypotheses(c, ctx, structs, pth)
    return {"cell": c.name, "n_devices": len(c.devices), "mode": "grouped" if len(c.devices) > LARGE else "full",
            "facts": f, "structures": structs, "paths": pth, "hypotheses": hyp,
            "confidence_rule": "high: topology and a name or size cue agree; medium: topology only; "
                               "low: name only or conflicting cues"}


def _path_text(p: dict) -> str:
    s = p["from"]
    for st in p["steps"]:
        s += f" -[{st['device']} {st['how']}]-> {st['to']}"
    return s


def brief(session, max_structures: int = 40) -> str:
    """Prompt-ready brief. Facts are exact; structures carry evidence and confidence; hypotheses are weak."""
    D = brief_data(session)
    f = D["facts"]
    L = [f"# Circuit brief: {D['cell']} ({f['n_devices']} devices, {f['n_nets']} nets: "
         + ", ".join(f"{k} {v}" for k, v in f["kinds"].items()) + ")",
         "Order of evidence: facts (exact) > structures (evidence + confidence; may be wrong) > paths > hypotheses "
         "(weak). Confidence: " + D["confidence_rule"] + ".", "", "## Facts"]
    if len(f["ports"]) <= 24:
        L.append("ports: " + (" ".join(f"{p['net']}[{p['class']}; {p['topology']}]" for p in f["ports"])
                              or "none declared"))
    else:
        groups = defaultdict(list)
        for p in f["ports"]:
            groups[(p["class"], p["topology"])].append(p["net"])
        L.append(f"ports ({len(f['ports'])}, by class): " + "; ".join(
            f"{k[0]} [{k[1]}] x{len(v)}: {_compress_names(v, 8)}" for k, v in groups.items()))
    L.append(f"rails: supply {', '.join(f['rails']['supply']) or '-'}; ground {', '.join(f['rails']['ground']) or '-'}"
             + (f"; rail-like by topology (not by name): {', '.join(f['rail_like'])}" if f["rail_like"] else ""))
    if f["name_pairs"]:
        L.append("name pairs: " + ", ".join(f"{a}/{b}" for a, b in f["name_pairs"][:10])
                 + (f" ... ({len(f['name_pairs'])} pairs)" if len(f["name_pairs"]) > 10 else ""))
    if D["mode"] == "full":
        L.append("devices (name kind model: pins | params):")
        for d in f["devices"]:
            pins = " ".join(f"{r}={n}" for r, n in d["pins"].items())
            L.append(f"  {d['name']} {d['kind']}{(' ' + d['model']) if d['model'] and d['model'] != d['kind'] else ''}"
                     f": {pins}" + (f" | {d['params']}" if d["params"] else ""))
    else:
        groups = defaultdict(list)
        for d in f["devices"]:
            groups[(d["kind"], d["model"], d["params"])].append(d["name"])
        L.append(f"devices ({f['n_devices']}, grouped by kind / model / size; pins: see the netlist):")
        for (k, m, p), names in sorted(groups.items(), key=lambda t: (t[0][0], -len(t[1]))):
            L.append(f"  {k}{(' ' + m) if m and m != k else ''} x{len(names)}: {_compress_names(names, 10)}"
                     + (f" | {p}" if p else ""))
    if f["hierarchy"]:
        for h in f["hierarchy"]:
            L.append(f"cell {h['cell']}({', '.join(h['ports'])}): {h['n_devices']} devices "
                     f"{h['kinds']}; instances: {', '.join(h['instances']) or 'none'}")
    if f["black_boxes"]:
        L.append("black-box cells (no definition): " + ", ".join(f["black_boxes"]))
    if f["parameters"]:
        L.append("parameters: " + " ; ".join(f["parameters"]))
    if f["high_fanout_nets"]:
        L.append("high fan-out nets: " + ", ".join(f"{n}({k})" for n, k in f["high_fanout_nets"]))
    if f["windings"]:
        L.append("coupled windings (mutual inductance, K cards; not wires): "
                 + "; ".join("transformer: " + w["text"] for w in f["windings"]))
    for h in f["hierarchy"]:
        if h.get("windings"):
            L.append(f"coupled windings in cell {h['cell']}: " + "; ".join(h["windings"]))
    L += ["", "## Structures"]
    S = D["structures"]
    if not S:
        L.append("none recognised")
    shown = 0
    hidden = defaultdict(int)
    by_type = defaultdict(int)
    for s in S:
        by_type[s["type"]] += 1
        if shown >= max_structures or (D["mode"] == "grouped" and by_type[s["type"]] > 8):
            hidden[s["type"]] += 1
            continue
        shown += 1
        roles = s["roles"]
        if s["type"] in ("mirror", "mirror_load"):
            head = f"ref {roles['reference']} -> out {', '.join(roles['outputs'])}"
        elif s["type"] == "tail":
            head = f"{roles['tail']} (tail of {roles['pair']})"
        elif s["type"] == "cascode":
            head = f"{roles['upper']} over {roles['lower']}"
        elif s["type"] in ("clocked_switches", "source_coupled_group"):
            head = (f"{roles['clock']}: " if "clock" in roles else "") + _compress_names(s["devices"], 8)
        elif s["type"] == "transformer":
            head = ",".join(roles["windings"])
        else:
            head = ",".join(s["devices"][:8])
        L.append(f"{s['id']} {s['type']} {head} [{s['confidence']}]: " + "; ".join(s["evidence"]))
    if hidden:
        L.append(f"... {sum(hidden.values())} more (in brief_data): "
                 + ", ".join(f"{k} x{v}" for k, v in hidden.items()))
    P = D["paths"]
    L += ["", "## Paths"]
    L.append(f"inputs: {_compress_names(P['inputs'], 12) or '-'} (by {P['basis']['inputs']}); "
             f"outputs: {_compress_names(P['outputs'], 12) or '-'} (by {P['basis']['outputs']})")
    for p in P["signal"][:6]:
        L.append("signal: " + _path_text(p))
    if P["n_signal"] > 6:
        L.append(f"... {P['n_signal'] - 6} more input-output paths")
    if P["feedback"]:
        for fbk in P["feedback"][:6]:
            L.append("feedback: " + fbk["evidence"])
    else:
        L.append("feedback: none found")
    for b in P["branches"][:6]:
        L.append("branch: " + " - ".join(b))
    if P.get("levels"):
        L.append("stack levels, top first (channel stacking; L0 = supply side): " + " | ".join(
            f"L{k}: {_compress_names(v, 10)}" for k, v in list(P["levels"].items())[:10]))
    L += ["", "## Hypotheses (weak; check against the facts)"]
    for h in D["hypotheses"]:
        L.append(f"{h['id']} {h['text']} (basis: {h['basis']})")
    if not D["hypotheses"]:
        L.append("none")
    return "\n".join(L)


# ============================================================================ learned conventions and house rules
_CONV: dict = {}


def conventions(path=None) -> dict:
    """knowledge/learned_conventions.json ({} when absent). Cached per process and file state."""
    p = Path(path or CONVENTIONS)
    if not p.exists():
        return {}
    st = p.stat()
    key = (str(p), st.st_size, st.st_mtime_ns)
    if key not in _CONV:
        _CONV.clear()
        _CONV[key] = json.loads(p.read_text())
    return _CONV[key]


def _lookup(conv: dict, path: str):
    cur = conv
    for k in path.split("."):
        if isinstance(cur, dict) and k in cur:
            cur = cur[k]
        else:
            return None
    return cur


def _fmt(kind: str, val) -> str:
    if isinstance(val, dict):
        val = val.get("rate") if kind == "pct" else val.get("n") if kind == "n" else val.get("p50")
    if val is None or (isinstance(val, float) and not math.isfinite(val)):
        return "n/a"
    if kind == "pct":
        v = 100 * float(val)
        # one decimal near the ends, so 99.8% and 0.4% do not read as 100% and 0%
        return f"{v:.1f}%" if (0 < v < 1 or 99 < v < 100) else f"{v:.0f}%"
    if kind == "n":
        return f"{int(val):,}"
    txt = f"{float(val):.1f}" if kind == "num1" else f"{float(val):.2f}"
    return txt.rstrip("0").rstrip(".") if "." in txt else txt


_PH = re.compile(r"\{\{(pct|n|num|num1):([A-Za-z0-9_.|+@\-]+)\}\}")


def render_rules(text: str, conv: dict) -> str:
    """Fill {{pct:path}} {{n:path}} {{num:path}} {{num1:path}} placeholders from the learned conventions."""
    return _PH.sub(lambda m: _fmt(m.group(1), _lookup(conv, m.group(2))), text)


def _reflow(text: str) -> str:
    """One line per paragraph / bullet: continuation lines (indented, or plain text after a text line) are joined."""
    out: list[str] = []
    for line in text.splitlines():
        s = line.strip()
        prev = out[-1].strip() if out else ""
        cont = bool(prev and s and not prev.startswith("#")) and \
            (line.startswith("  ") or not s.startswith(("-", "#", "(")))
        if cont:
            out[-1] = out[-1].rstrip() + " " + s
        else:
            out.append(line.rstrip())
    return "\n".join(out)


def house_rules(conv: dict | None = None, path=None) -> str:
    """The professional drawing conventions (knowledge/house_rules.md) with every numeric target filled from the dev
    official drawings (knowledge/learned_conventions.json)."""
    text = Path(path or HOUSE_RULES).read_text()
    conv = conventions() if conv is None else conv
    meta = conv.get("meta", {})
    out = _reflow(render_rules(text, conv))
    if meta:
        out += (f"\n\n(Targets measured on {meta.get('n_used', '?')} dev official drawings; "
                f"manifest {str(meta.get('manifest_sha256', ''))[:12]}.)\n")
    return out


# ============================================================================ the prior's proposal
_PRIOR: dict = {}


def default_prior(path=None):
    """The trained LayoutPrior (models/r7/layout_prior.pkl), or None when it cannot be loaded."""
    p = Path(path or PRIOR_PATH)
    key = str(p)
    if key not in _PRIOR:
        try:
            from ..prior import LayoutPrior
            _PRIOR[key] = LayoutPrior.load(p)
        except Exception:  # noqa: BLE001 - no prior: the proposal says so
            _PRIOR[key] = None
    return _PRIOR[key]


def _weight(p: float, scale: float = 6.0, wmax: int = 40) -> int:
    return int(min(wmax, max(1, round(scale * math.log(p / max(1e-6, 1 - p))))))


def _fanout_bucket(k: int) -> str:
    return "2" if k <= 2 else "3" if k == 3 else "4-5" if k <= 5 else "6+"


def propose(session, prior=None, *, tau: float = 0.7, conv: dict | None = None, label_min: float = 0.5,
            side_min: float = 0.35, orient_min: float = 0.65) -> dict:
    """The learned prior's plan with a confidence and a one-line rationale per decision.

    Returns {"plan": engine plan dict (relations [a, op, b, w], label_nets, port_side, orient),
             "decisions": [{id, kind, args, confidence, rationale, source}], "text": compact listing,
             "source": "prior" | "stats-only", "tau": tau, "notes": [str]}.
    Relations come from `prior.predict_pairs` (argmax class with p >= tau, weight = 6 * log-odds as in
    LayoutPrior.relations); label nets, port sides and gate sides from the dev statistics in
    learned_conventions.json. Orientation decisions set the gate side only (never flip_v) and skip the halves of
    symmetric pairs, which the placer mirrors ("notes" says so). The LLM edits this proposal instead of writing a plan
    from scratch."""
    c = _circuit(session)
    st = getattr(session, "st", None) or recognize(c)
    ctx = _Ctx(c, st)
    conv = conventions() if conv is None else conv
    prior = default_prior() if prior is None else prior
    structs = structures(c, st, ctx)
    sid = defaultdict(set)
    for s in structs:
        for d in s["devices"]:
            sid[d].add(s["id"])
    stype = {s["id"]: s for s in structs}
    rates = conv.get("rates", {})

    def rate(name):
        r = rates.get(name, {})
        return r.get("rate")

    decisions, relations = [], []

    def dec(kind, args, p, why, source):
        decisions.append({"id": f"P{len(decisions) + 1}", "kind": kind, "args": args, "confidence": round(float(p), 3),
                          "rationale": why, "source": source})

    preds = []
    if prior is not None:
        try:
            preds = prior.predict_pairs(c, st)
        except Exception:  # noqa: BLE001
            preds = []
    xrel: dict = {}
    for a, b, px, py in preds:
        for probs, ops, axis in ((px, ("left_of", "same_col", "right_of"), "x"),
                                 (py, ("above", "same_row", "below"), "y")):
            k = max(range(3), key=lambda i: float(probs[i]))
            p = float(probs[k])
            if axis == "x":
                xrel[(a, b)] = (k, p)
            if p < tau:
                continue
            op = ops[k]
            w = _weight(p)
            relations.append([a, op, b, w])
            dec("relation", [a, op, b], p, _rel_why(a, op, b, p, ctx, sid, stype, rate), "prior")

    # ---------------------------------------------------------------- label nets (dev statistics)
    lab = conv.get("labels", {})
    label_nets = []
    for n, lst in ctx.pins.items():
        if _rail(n) or len(lst) < 2:
            continue
        cls, fb = net_class(n), _fanout_bucket(len(lst))
        r = lab.get("by_class_fanout", {}).get(f"{cls}|{fb}") or lab.get("by_class", {}).get(cls)
        if not r or r.get("rate") is None or r.get("n", 0) < 5:
            continue
        if r["rate"] >= label_min:
            label_nets.append(n)
            dec("label", [n], r["rate"], f"{cls} net with fan-out {fb}: drawn as labels in "
                f"{100 * r['rate']:.0f}% of {r['n']} dev cases", "stats")
    # ---------------------------------------------------------------- port sides
    ps = conv.get("port_side", {}).get("by_class", {})
    port_side = {}
    # a differential input / output name pair on a recognised pair: each net on the side of the half it drives
    cats = conv.get("categorical", {})
    for s in structs:
        if s["type"] != "diff_pair" or s["confidence"] == "low":
            continue
        a, b = s["devices"]
        for key, (na, nb) in (("in", tuple(s["nets"]["gates"])), ("out", tuple(s["nets"]["drains"]))):
            if not (na in ctx.declared and nb in ctx.declared and ctx.pair_of.get(na) == nb
                    and net_class(na) == key and net_class(nb) == key):
                continue
            r = cats.get(f"diffpair_inputs_sides@{s['confidence']}", {}) if key == "in" else {}
            if r.get("n", 0) < 5:
                r = cats.get(f"{key}_pair_sides", {})
            rr_ = r.get("rates") or {}
            p_opp = rr_.get("opposite_LR")
            if p_opp is None or r.get("n", 0) < 5 or p_opp < max(rr_.values()):
                continue                               # opposite sides must be the most common choice
            if (a, b) in xrel:
                k, px = xrel[(a, b)]
                left = a if k == 0 else b if k == 2 else None
            elif (b, a) in xrel:
                k, px = xrel[(b, a)]
                left = b if k == 0 else a if k == 2 else None
            else:
                left = None
            if left is None:
                continue
            nl, nr = (na, nb) if left == a else (nb, na)
            for net, side in ((nl, "L"), (nr, "R")):
                port_side[net] = side
                dec("port_side", [net, side], p_opp * px,
                    f"{key} pair {na}/{nb} on opposite sides in {100 * p_opp:.0f}% of {r['n']} dev cases; "
                    f"{net} on the side of {left if net == nl else (b if left == a else a)} (prior x p={px:.2f})",
                    "prior+stats")
    for p in ctx.declared:
        if _rail(p) or p in port_side:
            continue
        cls = "port_" + net_class(p)
        r = ps.get(cls)
        if not r or r.get("n", 0) < 5:
            continue
        sides = {k: v for k, v in r["rates"].items() if k in "LRTB"}
        if not sides:
            continue
        s = max(sorted(sides), key=lambda k: sides[k])
        if sides[s] >= side_min:
            port_side[p] = s
            dec("port_side", [p, s], sides[s], f"{cls[5:]} ports drawn on side {s} in {100 * sides[s]:.0f}% of "
                f"{r['n']} dev cases", "stats")
    # ---------------------------------------------------------------- gate sides (prior x relations + statistics)
    # Only the gate side is proposed. flip_v is never set: an explicit flip_v (even False) makes
    # n2s.place.analyze_devices skip its rail-aware drain/source swap and draws a rail-reversed MOS upside down.
    # Halves of symmetric pairs (st.sym_pairs, which the placer mirrors; diff pairs of any confidence, cross-coupled
    # pairs, two-device mirrors) get no gate side: voted one by one, both halves often get the same side, and the
    # placer keeps two requested sides as they are, so the pair would be drawn un-mirrored.
    units = {tuple(sorted(p_)) for p_ in st.sym_pairs}
    for s in structs:
        if s["type"] in ("diff_pair", "cross_coupled", "mirror", "mirror_load") and len(s["devices"]) == 2:
            units.add(tuple(sorted(s["devices"])))
    in_unit = {x for u in units for x in u}
    orient = {}
    g_rate = rate("gate_faces_net")
    skipped_units = set()
    for d in c.devices:
        if d.kind not in TRANS:
            continue
        g = _ctrl(d)
        if not g or _rail(g) or is_clock(g):
            continue
        if d.name in in_unit:
            skipped_units.update(u for u in units if d.name in u)
            continue
        votes = {"L": 0.0, "R": 0.0}
        for o, _r in ctx.pins.get(g, []):
            if o == d.name:
                continue
            if (d.name, o) in xrel:
                k, p = xrel[(d.name, o)]
                side = {0: "R", 2: "L"}.get(k)           # d left of o -> o is to the right
            elif (o, d.name) in xrel:
                k, p = xrel[(o, d.name)]
                side = {0: "L", 2: "R"}.get(k)
            else:
                continue
            if side:
                votes[side] += p
        tot = votes["L"] + votes["R"]
        if tot <= 0:
            continue
        side = "L" if votes["L"] >= votes["R"] else "R"
        share = votes[side] / tot
        if share < orient_min:
            continue
        why = f"gate toward the other devices on {g} (prior x relations)"
        if g_rate is not None:
            why += f"; dev drawings face the gate to its net in {100 * g_rate:.0f}%"
        orient[d.name] = {"gate": side}
        dec("orient", [d.name, side], share * (g_rate if g_rate is not None else 1.0), why, "prior+stats")
    notes = []
    if skipped_units:
        r_out = (cats.get("diffpair_gates") or {}).get("rates", {}).get("outward")
        devs_ = sorted({x for u in skipped_units for x in u})
        notes.append(f"orient: no gate side proposed for {_compress_names(devs_, 10)} (halves of "
                     f"{len(skipped_units)} pair(s)): left to the placer, which draws symmetric pairs mirrored"
                     + (f" (dev diff pairs: gates outward in {100 * r_out:.0f}%)" if r_out is not None else ""))
    plan = {"relations": relations, "label_nets": sorted(label_nets), "port_side": port_side, "orient": orient}
    out = {"plan": plan, "decisions": decisions, "source": "prior" if prior is not None else "stats-only",
           "tau": tau, "n_pairs_scored": len(preds), "notes": notes}
    out["text"] = proposal_text(out)
    return out


def _rel_why(a, op, b, p, ctx: _Ctx, sid, stype, rate) -> str:
    da, db = ctx.by[a], ctx.by[b]
    common = sid[a] & sid[b]
    tag = ""
    for s in sorted(common):
        t = stype[s]["type"]
        if t == "diff_pair":
            tag = f"halves of diff pair {s}"
        elif t in ("mirror", "mirror_load"):
            tag = f"devices of mirror {s}"
        elif t == "cascode":
            tag = f"cascode stack {s}"
        elif t == "cross_coupled":
            tag = f"cross-coupled pair {s}"
        elif t == "inverter":
            tag = f"inverter {s}"
        if tag:
            break
    if not tag:
        for s in sorted(sid[a] | sid[b]):
            t = stype[s]
            if t["type"] == "tail":
                tl, pair = t["roles"]["tail"], stype.get(t["roles"]["pair"], {}).get("devices", [])
                other = b if tl == a else a if tl == b else None
                if other in pair:
                    tag = f"tail {s} and its pair"
                    break
    shared = sorted({n for n in da.pins.values() if not _rail(n)} & {n for n in db.pins.values() if not _rail(n)})
    if not tag and {da.kind, db.kind} == {"pmos", "nmos"} and op in ("above", "below"):
        r = rate("pmos_above_nmos")
        tag = ("PMOS over the NMOS it connects to" if shared else "PMOS side above NMOS side") + \
            (f" (dev {100 * r:.0f}%)" if r is not None and shared else "")
    if not tag and op in ("above", "below") and shared:
        r = rate("current_flows_down")
        tag = f"current flows down through {shared[0]}" + (f" (dev {100 * r:.0f}%)" if r is not None else "")
    if not tag:
        tag = f"share {', '.join(shared[:2])}" if shared else "linked through a common neighbour"
    return f"prior p={p:.2f}; {tag}"


KIND_ORDER = ("label", "port_side", "orient", "relation")


def _quotas(counts: dict, budget: int) -> dict:
    """Lines per decision kind: every kind gets an equal share of `budget`; a kind that needs less gives the rest to
    the others (small kinds are listed in full, the largest kind takes what is left)."""
    q, left = {}, max(0, budget)
    kinds = sorted((k for k in counts if counts[k]), key=lambda k: counts[k])
    for i, k in enumerate(kinds):
        share = left // (len(kinds) - i)
        q[k] = min(counts[k], share)
        left -= q[k]
    return q


def proposal_text(prop: dict, max_lines: int = 90, max_chars: int = 7600) -> str:
    """The proposal as prompt text: the header counts every kind; label, port-side and orientation decisions come
    first, relations last; each kind gets a fair share of `max_lines` (so many relations never hide the other kinds)
    and the listing stops at `max_chars` (the fixed driver keeps 8000 characters of it). Within a kind the most
    confident decisions are listed; the footer counts what is not listed, by kind with its confidence range."""
    D = prop["decisions"]
    by: dict = defaultdict(list)
    for d in D:
        by[d["kind"]].append(d)
    kinds = [k for k in KIND_ORDER if k in by] + sorted(k for k in by if k not in KIND_ORDER)
    for k in kinds:
        by[k].sort(key=lambda d: (-d["confidence"], d["id"]))
    counts = {k: len(by[k]) for k in kinds}
    L = [f"# Prior proposal ({prop['source']}; tau={prop['tau']}): {len(D)} decisions ("
         + ", ".join(f"{k} {counts[k]}" for k in kinds) + "). Edit it: keep, change or drop decisions, each edit "
         "with a reason."]
    L += list(prop.get("notes") or [])
    if not prop["plan"]["label_nets"]:
        L.append("label nets: none suggested (all non-rail nets as wires)")
    q = _quotas(counts, max_lines)
    size = sum(len(x) + 1 for x in L) + 200                  # room for the footer
    shown: dict = defaultdict(int)
    for k in kinds:
        for d in by[k][:q.get(k, 0)]:
            args = " ".join(str(x) for x in d["args"])
            line = f"{d['id']} {d['kind']} {args} conf={d['confidence']:.2f} - {d['rationale']}"
            if size + len(line) + 1 > max_chars:
                break
            L.append(line)
            size += len(line) + 1
            shown[k] += 1
    rest = [(k, by[k][shown[k]:]) for k in kinds if shown[k] < counts[k]]
    if rest:
        L.append(f"... {sum(len(r) for _k, r in rest)} decisions not listed (all are in the plan; the least confident "
                 "of their kind): " + "; ".join(
                     f"{k} {len(r)} (conf {min(d['confidence'] for d in r):.2f}-{max(d['confidence'] for d in r):.2f})"
                     for k, r in rest))
    return "\n".join(L)


# ============================================================================ exemplars
def exemplars(session, k: int = 3, **kw) -> list[dict]:
    """The k most similar DEV official drawings (n2s.topo_sim.exemplars); never val / test."""
    from ..topo_sim import exemplars as _ex
    return _ex(session, k, **kw)
