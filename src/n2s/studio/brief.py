"""Circuit brief, house rules, prior proposal and exemplars for the round-7 studio (builder B).

What an analog engineer reads off a netlist before drawing it, ordered by evidence (after the virtuoso-bridge netlist
skill and the analog-canvas circuit-reading guide: electrical facts first, then recognised structures with their
evidence, then signal / feedback paths, then hypotheses; drawing choices are left to the house rules):

  facts        ports (declared order, name class, topological direction), rails, devices with models and size
               parameters, hierarchy (sub-circuit definitions and instances), .param lines, high fan-out nets
  structures   differential pairs, current mirrors (reference and outputs), loads, tails, cascodes, bias branches,
               CMFB, clocked switches, cross-coupled pairs, inverters - each with its evidence and a confidence:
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

from ..netlist import Circuit, is_ground, is_supply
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
        for x, y in _SUFFIX_PAIRS:
            if a_l.endswith(x) and len(a_l) > len(x):
                b_l = a_l[: -len(x)] + y
                if b_l in S:
                    out.append((a, S[b_l]))
        if a_l + "b" in S and len(a_l) >= 1:
            out.append((a, S[a_l + "b"]))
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
        self.declared = [p for p in (c.ports or []) if p]
        self.supply = sorted({n for n in c.nets() if is_supply(n)})
        self.ground = sorted({n for n in c.nets() if is_ground(n)})
        sizes: dict = defaultdict(set)
        for d in c.devices:
            sizes[d.kind].add(_size(d))
        self.sizes_vary = {k: len(v) > 1 for k, v in sizes.items()}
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

    def driven(self, net: str) -> bool:
        """A channel / output terminal (drain, collector, source of a follower, two-terminal, cell pin) is on it."""
        for dn, r in self.pins.get(net, []):
            d = self.by[dn]
            if d.kind in TRANS and r != CTRL.get(d.kind):
                return True
            if d.kind not in TRANS and d.kind != "cap":
                return True
        return False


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


def facts(c: Circuit, deck_text: str | None = None, ctx: _Ctx | None = None) -> dict:
    ctx = ctx or _Ctx(c)
    ports = []
    names = ctx.declared or [n for n in c.nets() if classify_port(n) in ("in", "out", "bias", "clk")]
    for p in names:
        cls = net_class(p)
        gates = len(ctx.gate_of.get(p, []))
        drv = ctx.driven(p)
        topo = "rail" if cls.startswith("rail") else ("drives gates only" if gates and not drv else
                                                       "driven (drain/collector/passive)" if drv and not gates else
                                                       "gates and driven" if gates and drv else "unconnected")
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
        hier.append({"cell": name, "ports": list(sub.ports), "n_devices": len(sub.devices),
                     "kinds": dict(sorted(kinds.items())), "instances": inst})
    undefined = sorted({d.model for d in c.devices if d.kind == "subckt" and d.model not in (c.subckts or {})})
    fan = sorted(((n, len(v)) for n, v in ctx.pins.items() if not _rail(n) and len(v) >= 4), key=lambda t: -t[1])
    kinds = defaultdict(int)
    for d in c.devices:
        kinds[d.kind] += 1
    return {"cell": c.name, "n_devices": len(c.devices), "n_nets": len(c.nets()), "kinds": dict(sorted(kinds.items())),
            "ports": ports, "rails": {"supply": ctx.supply, "ground": ctx.ground}, "devices": devs,
            "hierarchy": hier, "black_boxes": undefined, "parameters": _deck_params(deck_text),
            "high_fanout_nets": fan[:12], "name_pairs": [list(p) for p in ctx.pairs]}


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
    for a, b, s in st.diff_pairs:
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
        s_ = add("diff_pair", (a, b), {"halves": [a, b]}, {"common": s, "gates": [ga, gb], "drains": [_drn(da), _drn(db)]},
                 ev, _conf(True, cue, conflict))
        pair_ids[(a, b)] = s_["id"]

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
        feed = [x for x, r in ctx.pins.get(g, []) if x not in devs]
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
        if lo in tails or any(up in p_ for p_ in pair_ids):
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
        ev = [f"{a} gate = {b} drain ({_ctrl(da)}), {b} gate = {a} drain ({_ctrl(db)}), common source {_src(da)}"]
        cue = ctx.pair_of.get(_drn(da)) == _drn(db)
        if cue:
            ev.append(f"outputs {_drn(da)}/{_drn(db)} are a name pair")
        clk = [n for n in c.nets() if is_clock(n)]
        if clk:
            ev.append(f"clock nets present ({', '.join(clk[:3])}): regenerative latch")
        add("cross_coupled", (a, b), {"pair": [a, b]}, {"nodes": [_drn(da), _drn(db)]}, ev, _conf(True, cue or bool(clk)))
    for n, p in st.inverters:
        dn_, dp = by[n], by[p]
        i, o = _ctrl(dn_), _drn(dn_)
        cue = classify_port(i) == "in" or classify_port(o) == "out" or ctx.pair_of.get(i) == o
        add("inverter", (n, p), {"nmos": n, "pmos": p}, {"in": i, "out": o},
            [f"{n}/{p} share gate {i} and drain {o}"] + ([f"named in/out ({i} -> {o})"] if cue else []),
            _conf(True, cue))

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
        feed = [x for x, r in ctx.pins.get(g, []) if x != d.name and x not in users]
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

    # ---------------------------------------------------------------- CMFB
    cm_named = [n for n in c.nets() if re.search(r"cmfb|vcm|cm_?fb|^cm$|vocm", n, re.I)]
    out_pairs = [(a, b) for a, b in ctx.pairs if classify_port(a) == "out" or a in pair_drains]
    sense = []
    for a, b in out_pairs:
        na = {x for x, r in ctx.pins.get(a, []) if by[x].kind in ("res", "cap")}
        nb = {x for x, r in ctx.pins.get(b, []) if by[x].kind in ("res", "cap")}
        for x in na:
            for y in nb:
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
    sw, clk_nets = [], defaultdict(list)
    for d in c.devices:
        if d.kind == "switch":
            ctl = [n for r, n in d.pins.items() if r in ("cp", "cn") and n and not _rail(n)]
            sw.append(d.name)
            for n in ctl:
                clk_nets[n].append(d.name)
            continue
        g = _ctrl(d)
        if d.kind in MOS and is_clock(g):
            sw.append(d.name)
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
    return out


# ============================================================================ paths
def _signal_graph(ctx: _Ctx):
    """Directed net graph: control -> channel nets of transistors (weight 1 drain, 1.5 source), pass devices and
    passives both ways (1.5 / 2), cells from input-named pins to the others. Rails excluded."""
    import networkx as nx

    g = nx.DiGraph()

    def edge(u, v, dev, w, how):
        if not u or not v or u == v or _rail(u) or _rail(v):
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
    nets = [n for n in c.nets() if not _rail(n)]
    ins = [n for n in nets if net_class(n) == "in"]
    outs = [n for n in nets if net_class(n) == "out"]
    basis = "names"
    if not ins:
        ins = [p for p in ctx.declared if not _rail(p) and ctx.gate_of.get(p) and not ctx.driven(p)
               and net_class(p) not in ("bias", "clk")]
        basis = "topology (declared ports that only drive gates)"
    if not outs:
        outs = [p for p in ctx.declared if not _rail(p) and ctx.driven(p) and p not in ins
                and net_class(p) not in ("bias", "clk")]
        basis += "; outputs by topology (driven declared ports)"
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
    for d in c.devices:
        if d.kind in ("res", "cap"):
            a, b = list(d.pins.values())[:2]
            if a in depth and b in depth and abs(depth[a] - depth[b]) >= 2:
                hi, lo = (a, b) if depth[a] > depth[b] else (b, a)
                fb.append({"device": d.name, "kind": d.kind, "from": hi, "to": lo,
                           "evidence": f"{d.kind} {d.name} joins {hi} (depth {depth[hi]}) back to {lo} "
                                       f"(depth {depth[lo]})"})
                seen.add(d.name)
        elif d.kind in TRANS and not is_clock(_ctrl(d)):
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
            "feedback": fb[:8], "depth": {n: depth[n] for n in sorted(depth)}, "branches": _branches(ctx)}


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
    if dp and types["mirror_load"]:
        second = []
        for s in dp:
            for n in s["nets"]["drains"]:
                second += [x for x in ctx.gate_of.get(n, []) if x not in s["devices"] and _rail(_src(ctx.by[x]))
                           and not any(x in m["devices"] for m in types["mirror_load"])]
        if second:
            comp = [f["device"] for f in pth["feedback"] if f["kind"] == "cap"]
            add(f"two-stage amplifier: input pair {dp[0]['id']} with mirror load, second stage "
                f"{', '.join(sorted(set(second))[:2])}" + (f", compensation {', '.join(comp[:2])}" if comp else ""),
                "diff pair + active load + common-source device driven by the first-stage output")
        else:
            add(f"single-stage OTA with a current-mirror load (5T-OTA family) around {dp[0]['id']}",
                "diff pair + mirror load + tail")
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
    # port directions that names do not give
    for p in ctx.declared:
        cls = net_class(p)
        if cls in ("other", "internal"):
            if ctx.gate_of.get(p) and not ctx.driven(p):
                add(f"port {p} is probably an input (it only drives gates)", "topology; name gives no class")
            elif ctx.driven(p) and not ctx.gate_of.get(p):
                add(f"port {p} is probably an output (driven, drives no gate)", "topology; name gives no class")
    # unnamed bias lines
    for s in types["bias_branch"]:
        line = s["nets"]["line"]
        if net_class(line) == "internal":
            add(f"net {line} is a bias line (set by diode-connected {s['roles']['diode']})", "topology only")
    for h in ctx.declared:
        pass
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
    L.append("ports: " + (" ".join(f"{p['net']}[{p['class']}; {p['topology']}]" for p in f["ports"]) or "none declared"))
    L.append(f"rails: supply {', '.join(f['rails']['supply']) or '-'}; ground {', '.join(f['rails']['ground']) or '-'}")
    if f["name_pairs"]:
        L.append("name pairs: " + ", ".join(f"{a}/{b}" for a, b in f["name_pairs"][:10]))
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
    L += ["", "## Structures"]
    S = D["structures"]
    if not S:
        L.append("none recognised")
    shown = 0
    by_type = defaultdict(int)
    for s in S:
        by_type[s["type"]] += 1
        if shown >= max_structures or (D["mode"] == "grouped" and by_type[s["type"]] > 8):
            continue
        shown += 1
        roles = s["roles"]
        if s["type"] in ("mirror", "mirror_load"):
            head = f"ref {roles['reference']} -> out {', '.join(roles['outputs'])}"
        elif s["type"] == "tail":
            head = f"{roles['tail']} (tail of {roles['pair']})"
        elif s["type"] == "cascode":
            head = f"{roles['upper']} over {roles['lower']}"
        elif s["type"] == "clocked_switches":
            head = f"{roles['clock']}: {_compress_names(s['devices'], 8)}"
        else:
            head = ",".join(s["devices"][:8])
        L.append(f"{s['id']} {s['type']} {head} [{s['confidence']}]: " + "; ".join(s["evidence"]))
    if shown < len(S):
        rest = defaultdict(int)
        for s in S[shown:]:
            rest[s["type"]] += 1
        L.append(f"... {len(S) - shown} more: " + ", ".join(f"{k} x{v}" for k, v in rest.items()))
    P = D["paths"]
    L += ["", "## Paths"]
    L.append(f"inputs: {', '.join(P['inputs']) or '-'}; outputs: {', '.join(P['outputs']) or '-'} (by {P['basis']})")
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
        return f"{100 * float(val):.0f}%"
    if kind == "n":
        return f"{int(val):,}"
    if kind == "num1":
        return f"{float(val):.1f}"
    return f"{float(val):.2f}"


_PH = re.compile(r"\{\{(pct|n|num|num1):([A-Za-z0-9_.|+\-]+)\}\}")


def render_rules(text: str, conv: dict) -> str:
    """Fill {{pct:path}} {{n:path}} {{num:path}} {{num1:path}} placeholders from the learned conventions."""
    return _PH.sub(lambda m: _fmt(m.group(1), _lookup(conv, m.group(2))), text)


def house_rules(conv: dict | None = None, path=None) -> str:
    """The professional drawing conventions (knowledge/house_rules.md) with every numeric target filled from the dev
    official drawings (knowledge/learned_conventions.json)."""
    text = Path(path or HOUSE_RULES).read_text()
    conv = conventions() if conv is None else conv
    meta = conv.get("meta", {})
    out = render_rules(text, conv)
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
             "source": "prior" | "stats-only", "tau": tau}.
    Relations come from `prior.predict_pairs` (argmax class with p >= tau, weight = 6 * log-odds as in
    LayoutPrior.relations); label nets, port sides and gate sides from the dev statistics in
    learned_conventions.json. The LLM edits this proposal instead of writing a plan from scratch."""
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
    for p in ctx.declared:
        if _rail(p):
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
    orient = {}
    g_rate = rate("gate_faces_net")
    for d in c.devices:
        if d.kind not in TRANS:
            continue
        g = _ctrl(d)
        if not g or _rail(g) or is_clock(g):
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
        conf = votes[side] / tot * (g_rate if g_rate is not None else 1.0)
        if conf >= orient_min * (g_rate if g_rate is not None else 1.0) and votes[side] / tot >= orient_min:
            orient[d.name] = {"gate": side, "flip_v": False}
            dec("orient", [d.name, side, False], conf,
                f"gate toward the other devices on {g} (prior x relations); dev drawings face the gate to its net in "
                f"{100 * g_rate:.0f}%" if g_rate is not None else f"gate toward the other devices on {g}", "prior+stats")
    plan = {"relations": relations, "label_nets": sorted(label_nets), "port_side": port_side, "orient": orient}
    out = {"plan": plan, "decisions": decisions, "source": "prior" if prior is not None else "stats-only",
           "tau": tau, "n_pairs_scored": len(preds)}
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
        tails = {s for s in sid[a] | sid[b] if stype[s]["type"] == "tail"}
        if tails:
            tag = f"tail {sorted(tails)[0]} and its pair"
    if not tag and {da.kind, db.kind} == {"pmos", "nmos"} and op in ("above", "below"):
        r = rate("pmos_above_nmos")
        tag = "PMOS over the NMOS it connects to" + (f" (dev {100 * r:.0f}%)" if r is not None else "")
    if not tag:
        shared = sorted({n for n in da.pins.values() if not _rail(n)} & {n for n in db.pins.values() if not _rail(n)})
        tag = f"share {', '.join(shared[:2])}" if shared else "linked through a common neighbour"
    return f"prior p={p:.2f}; {tag}"


def proposal_text(prop: dict, max_lines: int = 90) -> str:
    D = prop["decisions"]
    L = [f"# Prior proposal ({prop['source']}; tau={prop['tau']}): {len(D)} decisions. Edit it: keep, change or "
         f"drop decisions, each edit with a reason."]
    order = {"relation": 0, "orient": 1, "label": 2, "port_side": 3}
    for d in sorted(D, key=lambda d: (order.get(d["kind"], 9), -d["confidence"]))[:max_lines]:
        args = " ".join(str(x) for x in d["args"])
        L.append(f"{d['id']} {d['kind']} {args} conf={d['confidence']:.2f} - {d['rationale']}")
    if len(D) > max_lines:
        L.append(f"... {len(D) - max_lines} lower-confidence decisions not listed (they are in the plan)")
    if not prop["plan"]["label_nets"]:
        L.append("label nets: none suggested (all non-rail nets as wires)")
    return "\n".join(L)


# ============================================================================ exemplars
def exemplars(session, k: int = 3, **kw) -> list[dict]:
    """The k most similar DEV official drawings (n2s.topo_sim.exemplars); never val / test."""
    from ..topo_sim import exemplars as _ex
    return _ex(session, k, **kw)
