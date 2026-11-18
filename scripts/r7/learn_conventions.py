"""Learn drawing conventions from the DEV official drawings (round 7, studio knowledge).

Reads only pairs with split == 'dev' and reference == 'exact' from data/r7_bench/manifest.json (input.sp and
reference.json under data/external/r7_bench/<id>/). Val and test references are never opened.

Writes
  src/n2s/studio/knowledge/learned_conventions.json   counts and rates (overall and per dataset), distributions
  src/n2s/studio/knowledge/dev_exemplars.json.gz      the dev exemplar index for n2s.topo_sim.exemplars
                                                      (WL signature + official slot grid per dev pair)

Statistics (device names of input.sp and reference.json correspond by construction of the benchmark):
  rates          PMOS above a connected NMOS; current flows down (stacked channel devices); NMOS drain up / PMOS
                 source up; rail-consistent MOS orientation; gate faces the other devices on its net; two-terminal
                 parts vertical; diff-pair halves level, mirrored, level & mirrored; tail below its pair and centred;
                 mirror devices level; mirror reference at an end of its row; cascode stacked in one column;
                 inputs left of outputs; symmetric neighbours (same-kind transistors side by side in one row, by
                 relation: sym_inward@shared_gate, sym_outward@shared_channel, ...; n2s.studio.arrangecheck);
                 R5: brief_<kind>_<test>[@qualifier], each statement of the analysis brief that implies something
                 about the drawing and how often the official drawing follows it (n2s.studio.briefclaims);
                 R6 / R8 / R9 (house_batch): two-terminal axis by end, clocked pass switches, cascodes by node,
                 mirrors by output kind and mirrored per output, foreign devices inside a structure, gate-only
                 ports, latch / bandgap / LDO / capacitor-array type conventions, the R8 brief candidates
                 (symmetric pairs, stage-bridging passives, switching-converter trains)
  categorical    diff-pair gate style (outward / inward / same side); mirror reference position (left / right /
                 between); facing of symmetric neighbours per relation (sym_facing@<relation>)
  labels         P(net drawn as labels | net class, fan-out bucket); by declared-port flag; per dataset; R6: by
                 drawing size class (by_class_size) and by how far apart the net's devices stand (by_class_span)
  port_side      P(side of a port / marker | class) with sides L R T B and I (inside), on the device extent
  distributions  compactness (U, NN median, strip; n2s.fidelity.compactness), device pitch, row / column steps,
                 diff-pair half separation, crossings / bends / net labels per device; R3: aspect@<size class>
                 (the strip finding's table) and label_only_share (with their maximum), rate label_only_over_half

Usage: python scripts/r7/learn_conventions.py [--limit N] [--no-index]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s.bench7 import load_design  # noqa: E402
from n2s.drawcheck import bend_points, crossing_points, resolve_nets  # noqa: E402
from n2s.drawing import Drawing, label_nets, orientation_descriptor  # noqa: E402
from n2s.fidelity import _extent, _side, cluster_ranks, compactness, pitch  # noqa: E402
from n2s.netlist import is_ground, is_supply  # noqa: E402
from n2s.recognize import classify_port, recognize  # noqa: E402

MANIFEST = ROOT / "data/r7_bench/manifest.json"
BENCH = ROOT / "data/external/r7_bench"
KNOW = ROOT / "src/n2s/studio/knowledge"
TIE = 0.35
MOS = ("nmos", "pmos")
TRANS = ("nmos", "pmos", "npn", "pnp")
CTRL = {"nmos": "g", "pmos": "g", "npn": "b", "pnp": "b", "njfet": "g", "pjfet": "g"}


# ============================================================================ accumulators
class Rates:
    """Named binary rates with per-dataset breakdown."""

    def __init__(self):
        self.k = defaultdict(Counter)
        self.n = defaultdict(Counter)
        self.desc: dict = {}

    def add(self, name: str, ok: bool, ds: str, desc: str = ""):
        self.n[name]["*"] += 1
        self.n[name][ds] += 1
        if ok:
            self.k[name]["*"] += 1
            self.k[name][ds] += 1
        if desc:
            self.desc.setdefault(name, desc)

    def addk(self, name: str, k: int, n: int, ds: str, desc: str = ""):
        """k followed of n instances at once (counted tests: device pairs, path steps)."""
        self.n[name]["*"] += n
        self.n[name][ds] += n
        self.k[name]["*"] += k
        self.k[name][ds] += k
        if desc:
            self.desc.setdefault(name, desc)

    def to_json(self) -> dict:
        out = {}
        for name in sorted(self.n):
            n, k = self.n[name], self.k[name]
            out[name] = {"desc": self.desc.get(name, ""), **_rate(k["*"], n["*"]),
                         "by_dataset": {ds: _rate(k[ds], n[ds]) for ds in sorted(n) if ds != "*"}}
        return out


class Cats:
    """Named categorical counts with per-dataset breakdown."""

    def __init__(self):
        self.c = defaultdict(lambda: defaultdict(Counter))
        self.desc: dict = {}

    def add(self, name: str, cat: str, ds: str, desc: str = ""):
        self.c[name]["*"][cat] += 1
        self.c[name][ds][cat] += 1
        if desc:
            self.desc.setdefault(name, desc)

    def to_json(self) -> dict:
        out = {}
        for name in sorted(self.c):
            out[name] = {"desc": self.desc.get(name, ""), **_cat(self.c[name]["*"]),
                         "by_dataset": {ds: _cat(v) for ds, v in sorted(self.c[name].items()) if ds != "*"}}
        return out


class Dists:
    def __init__(self):
        self.v = defaultdict(lambda: defaultdict(list))
        self.desc: dict = {}

    def add(self, name: str, val, ds: str, cx: str, desc: str = ""):
        if val is None or (isinstance(val, float) and not math.isfinite(val)):
            return
        self.v[name]["*"].append(float(val))
        self.v[name]["ds:" + ds].append(float(val))
        self.v[name]["cx:" + cx].append(float(val))
        if desc:
            self.desc.setdefault(name, desc)

    def to_json(self) -> dict:
        out = {}
        for name in sorted(self.v):
            g = self.v[name]
            out[name] = {"desc": self.desc.get(name, ""), **_dist(g["*"]),
                         "by_complexity": {k[3:]: _dist(v) for k, v in sorted(g.items()) if k.startswith("cx:")},
                         "by_dataset": {k[3:]: _dist(v) for k, v in sorted(g.items()) if k.startswith("ds:")}}
        return out


def _rate(k: int, n: int) -> dict:
    return {"k": int(k), "n": int(n), "rate": round(k / n, 4) if n else None}


def _cat(c: Counter) -> dict:
    n = sum(c.values())
    return {"n": n, "counts": dict(sorted(c.items())), "rates": {k: round(v / n, 4) for k, v in sorted(c.items())}}


def _q(vals: list, q: float) -> float:
    s = sorted(vals)
    if not s:
        return float("nan")
    pos = q * (len(s) - 1)
    lo, hi = math.floor(pos), math.ceil(pos)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def _dist(vals: list) -> dict:
    if not vals:
        return {"n": 0}
    return {"n": len(vals), "mean": round(sum(vals) / len(vals), 4),
            **{f"p{int(q * 100)}": round(_q(vals, q), 4) for q in (0.1, 0.25, 0.5, 0.75, 0.9)}}


# ============================================================================ classes
def net_class(net: str) -> str:
    """rail_supply | rail_ground | bias | clk | in | out | other (named, unclassified) | internal (auto name); the
    same classes as the brief (n2s.studio.brief.net_class), so propose() looks up exactly these statistics."""
    from n2s.studio.brief import net_class as _nc
    return _nc(net)


def fanout_bucket(k: int) -> str:
    return "2" if k <= 2 else "3" if k == 3 else "4-5" if k <= 5 else "6+"


def net_pins(c) -> dict:
    """net -> [(device, role)] excluding MOS bulks."""
    out = defaultdict(list)
    for d in c.devices:
        for r, n in d.pins.items():
            if n and not (d.kind in MOS and r == "b"):
                out[n].append((d.name, r))
    return out


# ============================================================================ one pair
def pair_stats(pid: str, row: dict, R: Rates, C: Cats, D: Dists, L: dict, P: dict, ref: Drawing | None = None):
    """Every statistic of one dev pair, measured on its official drawing; `ref` measures another drawing of the same
    circuit instead (a draft: scripts/r7/analyze_r6.py compares how often drafts follow each house rule)."""
    d = BENCH / pid
    c = load_design((d / "input.sp").read_text(), pid, flatten=False)
    if ref is None:
        ref = Drawing.from_json((d / "reference.json").read_text())
    rr, rep = resolve_nets(ref)
    ds, cx = row.get("source", "?"), row.get("complexity", "?")
    st = recognize(c)
    by = {x.name: x for x in c.devices}
    cen = {n: dev.center() for n, dev in rr.devices.items() if n in by}
    if len(cen) < 1:
        return
    p = pitch(cen, fallback=6.0 * (rr.unit or 10.0))
    u = rr.unit or 10.0
    desc = {n: orientation_descriptor(dev) for n, dev in rr.devices.items()}
    npins = net_pins(c)

    def level(a, b):
        return abs(cen[a][1] - cen[b][1]) <= TIE * p

    def above(a, b):              # a drawn above b (screen y down)
        return cen[a][1] < cen[b][1] - TIE * p

    # ---------------------------------------------------------------- polarity order and current flow
    shared = defaultdict(set)
    for n, lst in npins.items():
        if is_ground(n) or is_supply(n):
            continue
        for a, _ in lst:
            for b, _ in lst:
                if a != b:
                    shared[a].add(b)
    for a in cen:
        for b in shared[a]:
            if b not in cen:
                continue
            ka, kb = by[a].kind, by[b].kind
            if (ka, kb) == ("pmos", "nmos"):
                R.add("pmos_above_nmos", above(a, b), ds, "PMOS centre above a connected NMOS (shared non-rail net)")
            if (ka, kb) == ("pnp", "npn"):
                R.add("pnp_above_npn", above(a, b), ds, "PNP centre above a connected NPN")
    from n2s.place import analyze_devices
    infos, _lvl = analyze_devices(c)
    lower_of = defaultdict(list)
    upper_of = defaultdict(list)
    for nm, inf in infos.items():
        if inf.upper is not None and inf.vertical:
            upper_of[inf.upper].append(nm)
            lower_of[inf.lower].append(nm)
    for net, tops in lower_of.items():
        if is_ground(net) or is_supply(net):
            continue
        for t in tops:
            for b in upper_of.get(net, []):
                if t != b and t in cen and b in cen:
                    R.add("current_flows_down", above(t, b), ds,
                          "a device whose lower channel net feeds another device's upper net is drawn above it")

    # ---------------------------------------------------------------- orientation
    for n, dev in by.items():
        if n not in desc:
            continue
        o = desc[n]
        if dev.kind == "nmos" and o.get("drain") in ("U", "D"):
            R.add("nmos_drain_up", o["drain"] == "U", ds, "NMOS drawn drain up")
        if dev.kind == "pmos" and o.get("drain") in ("U", "D"):
            R.add("pmos_source_up", o["drain"] == "D", ds, "PMOS drawn source up (drain down)")
        if dev.kind == "npn" and o.get("drain") in ("U", "D"):
            R.add("npn_collector_up", o["drain"] == "U", ds, "NPN drawn collector up")
        if dev.kind == "pnp" and o.get("drain") in ("U", "D"):
            R.add("pnp_emitter_up", o["drain"] == "D", ds, "PNP drawn emitter up (collector down)")
        if dev.kind in MOS and o.get("drain") in ("U", "D"):
            dn, sn = dev.pins.get("d"), dev.pins.get("s")
            # the rail-side channel pin is the outer one: supply up, ground down
            up_net = dev.pins.get("d") if o["drain"] == "U" else dev.pins.get("s")
            lo_net = sn if up_net == dn else dn
            if any(is_ground(x) or is_supply(x) for x in (dn, sn)):
                ok = not (is_ground(up_net) or is_supply(lo_net))
                R.add("mos_rail_consistent", ok, ds,
                      "MOS channel oriented with its supply-side pin up / ground pin down")
        if dev.kind in ("res", "cap", "ind", "isrc", "vsrc", "diode") and "axis" in o:
            R.add(f"vertical_{dev.kind}", o["axis"] == "V", ds, f"{dev.kind} drawn vertically")
        role = CTRL.get(dev.kind)
        if role and o.get("gate") in ("L", "R"):
            g = dev.pins.get(role)
            if g and not (is_ground(g) or is_supply(g)):
                others = [cen[x] for x, _r in npins.get(g, []) if x != n and x in cen]
                if others:
                    mx = sum(q[0] for q in others) / len(others)
                    dx = mx - cen[n][0]
                    if abs(dx) > TIE * p:
                        side = "L" if dx < 0 else "R"
                        R.add("gate_faces_net", o["gate"] == side, ds,
                              "transistor control pin on the side where the other devices of its control net are")

    # ---------------------------------------------------------------- structures (as the brief reports them)
    from n2s.studio.brief import structures as brief_structures

    def radd(name, ok, conf, desc):
        R.add(name, ok, ds, desc)
        R.add(f"{name}@{conf}", ok, ds, f"{desc} (brief confidence {conf})")

    S = brief_structures(c, st)
    sid = {x["id"]: x for x in S}
    allpins: Counter = Counter(n_ for dv in c.devices for n_ in dv.pins.values() if n_)   # as brief2._pin_count
    for x in S:
        t, conf, devs = x["type"], x["confidence"], [d_ for d_ in x["devices"] if d_ in cen]
        if t in ("diff_pair", "cross_coupled") and len(devs) == 2:
            a, b = devs
            oa, ob = desc.get(a, {}), desc.get(b, {})
            lv = level(a, b)
            mir = bool(oa.get("gate") and ob.get("gate") and oa["gate"] != ob["gate"])
            key = "diffpair" if t == "diff_pair" else "xcoupled"
            radd(f"{key}_level", lv, conf, f"{t} halves on one row")
            radd(f"{key}_mirrored", mir, conf, f"{t} halves mirror images (opposite gate sides)")
            radd(f"{key}_level_mirrored", lv and mir, conf, f"{t} halves level and mirrored")
            if lv and t == "diff_pair":
                D.add("diffpair_sep_pitch", abs(cen[a][0] - cen[b][0]) / p, ds, cx,
                      "horizontal separation of level diff-pair halves, in device pitches")
                left, right = (a, b) if cen[a][0] < cen[b][0] else (b, a)
                gl, gr = desc.get(left, {}).get("gate"), desc.get(right, {}).get("gate")
                if gl and gr:
                    style = "outward" if (gl, gr) == ("L", "R") else "inward" if (gl, gr) == ("R", "L") else "same_side"
                    C.add("diffpair_gates", style, ds, "gate style of level diff-pair halves")
                    C.add(f"diffpair_gates@{conf}", style, ds, f"gate style of level diff-pair halves ({conf})")
        elif t == "tail":
            pair = sid.get(x["roles"].get("pair"))
            tdev = x["roles"]["tail"]
            if pair is None or tdev not in cen or any(h not in cen for h in pair["devices"]):
                continue
            a, b = pair["devices"]
            pk = by[a].kind
            # below an NMOS / NPN pair, above a PMOS / PNP pair (the tail sits on the rail side)
            if pk in ("nmos", "npn", "njfet"):
                ok = cen[tdev][1] > max(cen[a][1], cen[b][1]) + TIE * p
            else:
                ok = cen[tdev][1] < min(cen[a][1], cen[b][1]) - TIE * p
            radd("tail_outside_pair", ok, conf,
                 "tail on the rail side of its pair (below an NMOS pair, above a PMOS one)")
            mid = (cen[a][0] + cen[b][0]) / 2
            radd("tail_centred", abs(cen[tdev][0] - mid) <= TIE * p, conf,
                 "tail centred on its pair's axis (within 0.35 pitch)")
        elif t in ("mirror", "mirror_load"):
            diode = x["roles"]["reference"]
            outs = [o for o in x["roles"]["outputs"] if o in cen]
            if diode not in cen or not outs:
                continue
            radd(f"{t}_level", all(level(diode, o) for o in outs), conf, f"{t} devices on one row")
            # R8: reference and outputs drawn as mirror images (opposite gate sides), per output; the brief's
            # drawn rate for mirrors (brief2 STATEMENTS), qualified like the brief's mirror statements
            gs = [(desc.get(diode, {}).get("gate"), desc.get(o, {}).get("gate")) for o in outs]
            gs = [(a, b) for a, b in gs if a in ("L", "R") and b in ("L", "R")]
            if gs:
                k_ = sum(a != b for a, b in gs)
                q_ = [conf] if t == "mirror_load" else [conf, "one" if len(x["roles"]["outputs"]) == 1 else "several"]
                for qq in [None] + q_ + (["|".join(q_)] if len(q_) > 1 else []):
                    R.addk(f"{t}_mirrored" + (f"@{qq}" if qq else ""), k_, len(gs), ds,
                           f"{t} reference and each output drawn as mirror images (opposite gate sides)")
            if t == "mirror":                     # R6 / H4.1: bias distribution (outputs feed different blocks)
                q = mirror_kind(x, S, by)
                R.add(f"mirror_level@{q}", all(level(diode, o) for o in outs), ds,
                      f"mirror devices on one row ({MIRROR_KINDS[q]})")
            xs = [cen[o][0] for o in outs]
            xd = cen[diode][0]
            pos = "left" if xd < min(xs) - TIE * p else "right" if xd > max(xs) + TIE * p else "between"
            C.add(f"{t}_ref_position", pos, ds, f"{t} reference (diode device) relative to its outputs")
            radd(f"{t}_ref_at_end", pos != "between", conf, f"{t} reference at an end of its row")
            if pos != "between":
                radd(f"{t}_ref_left_given_end", pos == "left", conf,
                     f"{t} reference left of its outputs (given at an end)")
        elif t in ("cascode", "stack") and len(devs) == 2:
            lo, up = x["roles"]["lower"], x["roles"]["upper"]
            if lo in cen and up in cen:
                radd(f"{t}_same_col", abs(cen[lo][0] - cen[up][0]) <= TIE * p, conf, f"{t} pair in one column")
                node = (x.get("nets") or {}).get("node")
                if t == "cascode" and node:       # R6 / H3.6: the node class as the brief reports it (brief2)
                    nq = "series" if allpins.get(node, 0) <= 2 else "shared"
                    R.add(f"cascode_same_col@{nq}", abs(cen[lo][0] - cen[up][0]) <= TIE * p, ds,
                          f"cascode pair in one column, {nq} node (" + ("the node joins only the two devices)"
                                                                      if nq == "series" else "the node also feeds "
                                                                      "other devices)"))
        elif t == "bias_branch":
            diode = x["roles"]["diode"]
            users = [u_ for u_ in x["roles"]["biases"] if u_ in cen]
            if diode in cen and users:
                xs = [cen[u_][0] for u_ in users]
                pos = "left" if cen[diode][0] < min(xs) - TIE * p else \
                    "right" if cen[diode][0] > max(xs) + TIE * p else "between"
                C.add("bias_diode_position", pos, ds, "bias-branch diode relative to the devices it biases")
                radd("bias_diode_at_end", pos != "between", conf, "bias-branch diode outside the devices it biases")

    # ---------------------------------------------------------------- the brief's statements (LLM_SPEC R5)
    # every statement of the analysis brief that implies something about the drawing (n2s.studio.briefclaims: a
    # structure's house-rule arrangement, a signal path left to right, a stack level as a row, a rail-like net drawn
    # as a rail, ...), as brief_<kind>_<test> with qualifiers (@confidence, @series / @shared node, @one / @several
    # outputs, @<function>): the precision of the statement as drawing guidance, the brief's {{pct:...}} rates
    from types import SimpleNamespace

    from n2s.studio.brief import brief_data
    from n2s.studio.briefclaims import KIND_TESTS, Geo, check, claims, counts
    data = brief_data(SimpleNamespace(circuit=c, st=st, deck_text=(d / "input.sp").read_text(), name=pid))
    geo = Geo(rr)
    for cl in claims(data, c):
        test, why = KIND_TESTS[cl["kind"]]
        res = check(cl, geo, circuit_type=row.get("type"))
        if test not in res:
            continue
        k, n = counts(res[test])
        name = f"brief_{cl['kind']}_{test}"
        R.addk(name, k, n, ds, why)
        q = str(cl.get("qual") or "-")
        for qq in ([q] + (q.split("|") if "|" in q else [])) if q != "-" else []:
            R.addk(f"{name}@{qq}", k, n, ds, f"{why} ({qq})")

    # ---------------------------------------------------------------- symmetric neighbours (LLM_SPEC R2, H3.7)
    # same-kind transistors side by side in one row, by what they share (n2s.studio.arrangecheck, the same function
    # the B' post-pass and the look -> fix finding use); facing of the drawn pair: inward / outward / same
    from n2s.studio.arrangecheck import neighbour_pairs
    for e in neighbour_pairs(rr, c):
        rel, drawn = e["relation"], e["drawn"]
        if drawn is None:
            continue
        C.add(f"sym_facing@{rel}", drawn, ds, f"facing of side-by-side same-kind transistors related by {rel} "
                                               "(n2s.studio.arrangecheck.relation)")
        if rel in ("gate+channel", "gate"):
            R.add("sym_inward@shared_gate", drawn == "inward", ds,
                  "side-by-side same-kind transistors on one (non-rail) gate net drawn with the gates facing each "
                  "other")
            R.add("sym_mirrored@shared_gate", drawn != "same", ds,
                  "side-by-side same-kind transistors on one gate net drawn as mirror images")
            R.add("sym_inward@" + ("gate_channel" if rel == "gate+channel" else "gate_only"), drawn == "inward", ds,
                  "gates facing each other: shared gate net " + ("and a shared channel net" if rel == "gate+channel"
                                                                 else "only"))
            # review r7-llm: the mirroring (either facing) per sub-relation, and pairs on one clock gate (two clocked
            # switches) apart, so the look -> fix finding claims a facing only where the dev rate supports one
            R.add("sym_mirrored@" + ("gate_channel" if rel == "gate+channel" else "gate_only"), drawn != "same", ds,
                  "drawn as mirror images (either facing): shared gate net " +
                  ("and a shared channel net" if rel == "gate+channel" else "only"))
            from n2s.studio.brief import is_clock
            if is_clock((e.get("shared") or {}).get("gate")):
                R.add("sym_inward@clock_gate", drawn == "inward", ds,
                      "side-by-side same-kind transistors on one clock gate net drawn with the gates facing each other")
                R.add("sym_mirrored@clock_gate", drawn != "same", ds,
                      "side-by-side same-kind transistors on one clock gate net drawn as mirror images")
        elif rel == "cross_coupled":
            R.add("sym_inward@cross_coupled", drawn == "inward", ds,
                  "side-by-side cross-coupled transistors drawn with the gates facing each other")
        elif rel == "channel":
            R.add("sym_outward@shared_channel", drawn == "outward", ds,
                  "side-by-side same-kind transistors on one non-rail source or drain net (no shared gate) drawn "
                  "with the gates facing outward")
            R.add("sym_mirrored@shared_channel", drawn != "same", ds,
                  "side-by-side same-kind transistors on one non-rail source or drain net drawn as mirror images")
        elif rel == "rail":
            R.add("sym_outward@rail_only", drawn == "outward", ds,
                  "side-by-side same-kind transistors sharing only a rail drawn with the gates facing outward (no "
                  "rule)")
            R.add("sym_mirrored@rail_only", drawn != "same", ds,
                  "side-by-side same-kind transistors sharing only a rail drawn as mirror images")

    # ---------------------------------------------------------------- stage order
    ins = [n for n in c.nets() if classify_port(n) == "in"]
    outs = [n for n in c.nets() if classify_port(n) == "out"]
    if ins and outs:
        ind = {x for n in ins for x, r in npins.get(n, []) if x in cen}
        outd = {x for n in outs for x, r in npins.get(n, []) if x in cen and r != CTRL.get(by[x].kind)}
        ind, outd = ind - outd, outd - ind
        if ind and outd:
            mi = sum(cen[x][0] for x in ind) / len(ind)
            mo = sum(cen[x][0] for x in outd) / len(outd)
            if abs(mi - mo) > TIE * p:
                R.add("inputs_left_of_outputs", mi < mo, ds,
                      "devices on input nets left of devices driving output nets (by name class)")

    # ---------------------------------------------------------------- labels vs wires
    from n2s.studio.arrangecheck import size_class
    sc = size_class(len(cen))
    rk_row = cluster_ranks({n: q[1] / p for n, q in cen.items()}, TIE)
    rk_col = cluster_ranks({n: q[0] / p for n, q in cen.items()}, TIE)
    if rep.get("complete"):
        lnets = label_nets(rr)
        declared = set(c.ports or [])
        for n, lst in npins.items():
            if len(lst) < 2:
                continue
            cls, fb = net_class(n), fanout_bucket(len(lst))
            lab = n in lnets
            for key in (("by_class", cls), ("by_class_fanout", f"{cls}|{fb}"), ("by_fanout", fb),
                        ("by_declared_port", "port" if n in declared else "not_port"),
                        ("by_dataset_class", f"{ds}|{cls}"),
                        ("by_class_size", f"{cls}|{sc}")):          # R6 / H6.5: rails by drawing size
                L[key[0]][key[1]].append(lab)
            # R6 / H6.2 (the readability branch's label policy): named nets by how far apart their devices stand,
            # in slots (row and column clusters: span = rows spanned + columns spanned)
            ds_ = {x for x, _r in lst if x in cen}
            if cls not in ("rail_supply", "rail_ground", "internal") and len(ds_) >= 2:
                span = (max(rk_row[x] for x in ds_) - min(rk_row[x] for x in ds_)
                        + max(rk_col[x] for x in ds_) - min(rk_col[x] for x in ds_))
                L["by_class_span"][f"{cls}|{'far' if span >= SPAN_FAR else 'near'}"].append(lab)
                L["by_class_span"][f"named|{'far' if span >= SPAN_FAR else 'near'}"].append(lab)
        D.add("net_labels_per_device", sum(lab.kind == "net" for lab in rr.labels) / max(1, len(cen)), ds, cx,
              "net-label symbols per device")
    # ---------------------------------------------------------------- port / marker sides
    ext = _extent(cen, p)
    for lab in rr.labels:
        if not lab.net or lab.kind not in ("port", "power", "ground"):
            continue
        if lab.kind == "power":
            cls = "marker_supply"
        elif lab.kind == "ground":
            cls = "marker_ground"
        else:
            cls = "port_" + net_class(lab.net)
        side = _side(lab.x, lab.y, ext)
        P["by_class"][cls][side] += 1
        P["by_dataset_class"][f"{ds}|{cls}"][side] += 1
        if lab.kind == "port" and lab.direction:
            P["by_direction"][lab.direction][side] += 1
    # differential name pairs of ports: on opposite sides (L / R) or on one side
    from n2s.studio.brief import name_pairs
    pside = defaultdict(set)
    for lab in rr.labels:
        if lab.net and lab.kind == "port":
            pside[lab.net].add(_side(lab.x, lab.y, ext))
    for x in S:                                   # the gates of a recognised pair that are input ports
        if x["type"] != "diff_pair":
            continue
        ga, gb = x["nets"]["gates"]
        if net_class(ga) != "in" or net_class(gb) != "in" or len(pside.get(ga, ())) != 1 or len(pside.get(gb, ())) != 1:
            continue
        sa, sb = next(iter(pside[ga])), next(iter(pside[gb]))
        cat = "opposite_LR" if {sa, sb} == {"L", "R"} else "same_side" if sa == sb else "other"
        C.add("diffpair_inputs_sides", cat, ds, "sides of the input ports on the gates of a recognised pair")
        C.add(f"diffpair_inputs_sides@{x['confidence']}", cat, ds,
              f"sides of the input ports on the gates of a recognised pair ({x['confidence']})")
    for a_, b_ in name_pairs([n for n in pside if not (is_ground(n) or is_supply(n))]):
        ca, cb = net_class(a_), net_class(b_)
        if ca != cb or ca not in ("in", "out"):
            continue
        sa, sb = pside[a_], pside[b_]
        if len(sa) != 1 or len(sb) != 1:
            continue
        sa, sb = next(iter(sa)), next(iter(sb))
        cat = "opposite_LR" if {sa, sb} == {"L", "R"} else "same_side" if sa == sb else "other"
        C.add(f"{ca}_pair_sides", cat, ds, f"sides of the two ports of an {ca} name pair (vinp/vinn, outp/outn)")

    # ---------------------------------------------------------------- R6 / R8 / R9 (LLM_SPEC): the house-rule batch
    house_batch(c, rr, row, S, data, cen, p, by, npins, desc, ext, rk_row, ds, sc, R, C, D)

    # ---------------------------------------------------------------- compactness, pitch, wires
    if len(cen) >= 2:
        cp = compactness(rr)
        D.add("util", cp["util"], ds, cx, "utilisation U (n2s.fidelity.compactness)")
        D.add("nn_med_grid", cp["nn_med"], ds, cx, "median nearest-neighbour distance of device centres, grid units")
        D.add("strip", cp["strip"], ds, cx, "strip ratio (long / short side of the padded device box)")
        D.add("pitch_grid", p / u, ds, cx, "device pitch (median nearest-neighbour centre distance), grid units")
        rows = cluster_ranks({n: q[1] / p for n, q in cen.items()}, TIE)
        cols = cluster_ranks({n: q[0] / p for n, q in cen.items()}, TIE)
        D.add("n_rows", max(rows.values()) + 1, ds, cx, "row clusters")
        D.add("n_cols", max(cols.values()) + 1, ds, cx, "column clusters")
        for axis, key, ranks in ((1, "row_step_grid", rows), (0, "col_step_grid", cols)):
            mean = defaultdict(list)
            for n, r in ranks.items():
                mean[r].append(cen[n][axis])
            ms = [sum(v) / len(v) for _r, v in sorted(mean.items())]
            for x0, x1 in zip(ms, ms[1:]):
                D.add(key, (x1 - x0) / u, ds, cx, f"distance between consecutive {key[:3]} clusters, grid units")
        D.add("crossings_per_device", len(crossing_points(rr)) / len(cen), ds, cx, "wire crossings per device")
        D.add("bends_per_device", len(bend_points(rr)) / len(cen), ds, cx, "wire bends per device")
    # ---------------------------------------------------------------- R3 (n2s.studio.arrangecheck): aspect per size
    # class (the strip finding's p90 table) and the label-only share (label_only_device)
    from n2s.studio.arrangecheck import aspect, label_only, size_class
    asp = aspect(rr, c)
    if asp is not None:
        sc = size_class(len(cen))
        D.add(f"aspect@{sc}", asp, ds, cx, f"width / height of the device-centre box in pitches (+1 pitch each), "
              f"drawings of {sc} size (arrangecheck.size_class: <= 10 devices simple, 11-25 medium, more complex)")
    lo = label_only(rr, c)
    if lo["eligible"]:
        D.add("label_only_share", lo["share"], ds, cx, "share of the devices that share a non-rail net with another "
              "device and reach every other device only through labels (arrangecheck.label_only)")
        R.add("label_only_over_half", lo["share"] > 0.5, ds, "more than half of the wireable devices reached only "
              "through labels (the R3 must-fix)")


# ============================================================================ R6 / R8 / R9: the house-rule batch
SPAN_FAR = 4            # slots (rows + columns spanned) from which a named net counts as far apart (labelpolicy span)
BAND_GAP = 2.0          # pitches: a vertical gap between consecutive device rows this large starts a new band
MIRROR_KINDS = {"one_output": "one output", "local": "several outputs feeding one block",
                "distribution": "several outputs feeding different blocks (bias distribution)"}
CTRL_ROLES = {"g", "b"}


def _rail(n) -> bool:
    return bool(n) and (is_ground(n) or is_supply(n))


def mirror_kind(x: dict, S: list, by: dict) -> str:
    """'one_output' | 'local' | 'distribution' of a brief mirror: with several outputs it is a bias distribution when
    the devices on the outputs' drain nets (besides the mirror's own) belong to pairwise different structures (or,
    outside every structure, are different devices): each output feeds its own block. Outputs into one structure
    (the two halves of a pair, a folded node pair) are 'local'."""
    outs = list(x["roles"]["outputs"])
    if len(outs) < 2:
        return "one_output"
    mine = set(x["devices"])
    owners = []
    for o in outs:
        dv = by.get(o)
        drain = dv.pins.get("d", dv.pins.get("c")) if dv is not None else None
        on = {y.name for y in by.values() if y.name not in mine and drain in y.pins.values()} if drain else set()
        own = {s["id"] for s in S if s["id"] != x["id"] and set(s["devices"]) & on} or {f"dev:{n}" for n in on}
        owners.append(own)
    if any(not o for o in owners):
        return "local"
    disjoint = all(not (a & b) for i, a in enumerate(owners) for b in owners[i + 1:])
    return "distribution" if disjoint else "local"


def bands(cen: dict, p: float) -> int:
    """Horizontal bands of a drawing: device rows (cluster centres, tie 0.35 pitch) split where the vertical gap
    between consecutive rows is at least BAND_GAP pitches."""
    rows = cluster_ranks({n: q[1] / p for n, q in cen.items()}, TIE)
    ys: dict = defaultdict(list)
    for n, r in rows.items():
        ys[r].append(cen[n][1] / p)
    ms = [sum(v) / len(v) for _r, v in sorted(ys.items())]
    return 1 + sum(1 for a, b in zip(ms, ms[1:]) if b - a >= BAND_GAP)


def position(a: list, b: list, cen: dict, p: float) -> str:
    """Where device group a stands relative to group b (centroids): above / below / left / right (the larger
    offset decides), or 'same' within 0.35 pitch."""
    ax, ay = (sum(cen[n][i] for n in a) / len(a) for i in (0, 1))
    bx, by_ = (sum(cen[n][i] for n in b) / len(b) for i in (0, 1))
    dx, dy = (ax - bx) / p, (ay - by_) / p
    if max(abs(dx), abs(dy)) <= TIE:
        return "same"
    if abs(dy) >= abs(dx):
        return "above" if dy < 0 else "below"
    return "right" if dx > 0 else "left"


def house_batch(c, rr, row, S, data, cen, p, by, npins, desc, ext, rk_row, ds, sc, R, C, D):
    """The keys of the R6 house-rule batch and the R9 type conventions (LLM_SPEC R6 / R8 / R9), measured on one
    drawing; each key's desc says what is counted."""
    from n2s.fidelity import _side
    from n2s.studio.arrangecheck import sideways
    from n2s.studio.brief2 import bridging_passives, converter_trains, symmetric_pairs
    typ = row.get("type") or "?"

    # H2.3 (and the readability branch's two-terminal axis text): a part with one end on a rail (shunt) stands
    # vertical; a part between two non-rail nets (series) lies horizontal; a vertical shunt part has its rail end
    # on the rail's side (supply up, ground down)
    for n, dev in by.items():
        o = desc.get(n) or {}
        nets = [x for x in dev.pins.values() if x]
        if dev.kind not in ("res", "cap", "ind", "diode") or "axis" not in o or len(nets) != 2:
            continue
        k_rail = sum(_rail(x) for x in nets)
        if k_rail == 1:
            R.add(f"vertical_{dev.kind}@shunt", o["axis"] == "V", ds, f"{dev.kind} with one end on a rail drawn vertical")
            if dev.kind != "diode":
                R.add("vertical_twoterm@shunt", o["axis"] == "V", ds,
                      "resistor / capacitor / inductor with one end on a rail drawn vertical")
            if o["axis"] == "V":
                rr_dev = rr.devices.get(n)
                role = next(r for r, x in dev.pins.items() if _rail(x))
                other = next(r for r, x in dev.pins.items() if x and not _rail(x))
                if rr_dev is not None and role in rr_dev.pins and other in rr_dev.pins:
                    up = rr_dev.pins[role].y < rr_dev.pins[other].y
                    R.add("twoterm_rail_end_outward", up if is_supply(dev.pins[role]) else not up, ds,
                          "vertical two-terminal part with one end on a rail: that end on the rail's side (supply "
                          "end up, ground end down)")
        elif k_rail == 0:
            R.add(f"horizontal_{dev.kind}@series", o["axis"] == "H", ds,
                  f"{dev.kind} between two non-rail nets drawn horizontal")
            if dev.kind != "diode":
                R.add("horizontal_twoterm@series", o["axis"] == "H", ds,
                      "resistor / capacitor / inductor between two non-rail nets drawn horizontal")

    # H2.1 exception: a clocked pass switch (MOS, gate on a clock / phase net, both channel nets non-rail) lies
    # horizontally in the line it interrupts; contrast: other MOS with both channel nets non-rail, and all MOS
    for n, dev in by.items():
        if dev.kind not in MOS or n not in rr.devices:
            continue
        hor = sideways(rr.devices[n])
        R.add("mos_horizontal", hor, ds, "MOS drawn sideways (channel horizontal)")
        dn, sn, g = dev.pins.get("d"), dev.pins.get("s"), dev.pins.get("g")
        if dn and sn and not _rail(dn) and not _rail(sn):
            clocked = bool(g) and net_class(g) == "clk"
            R.add("clocked_pass_horizontal" if clocked else "pass_mos_horizontal@not_clocked", hor, ds,
                  ("clocked pass switch (gate on a clock / phase net, both channel nets non-rail)" if clocked else
                   "MOS with both channel nets non-rail and a gate that is not a clock") + " drawn horizontal")

    # H4.1 / H1.1: no foreign device inside the box of a recognised structure (blocks not interleaved)
    for x in S:
        devs = [d_ for d_ in x["devices"] if d_ in cen]
        if len(devs) < 2:
            continue
        xs, ys = [cen[d_][0] for d_ in devs], [cen[d_][1] for d_ in devs]
        x0, x1, y0, y1 = min(xs) - TIE * p, max(xs) + TIE * p, min(ys) - TIE * p, max(ys) + TIE * p
        intr = [n for n, q in cen.items() if n not in devs and x0 < q[0] < x1 and y0 < q[1] < y1]
        R.add("structure_no_intruder", not intr, ds, "no device of another structure / outside it stands inside the "
                                                    "box of a recognised structure's devices")

    # H7.1: a port that drives only gates (control pins) - on the drawing edge nearest its gates, or inside
    X0, Y0, w, h = ext
    for lab in rr.labels:
        if lab.kind != "port" or not lab.net or _rail(lab.net):
            continue
        lst = npins.get(lab.net) or []
        gates = [x for x, r in lst if x in cen and r in CTRL_ROLES and by[x].kind in CTRL]
        if not lst or len(gates) != len(lst):
            continue
        gx, gy = (sum(cen[x][i] for x in gates) / len(gates) for i in (0, 1))
        dist = {"L": gx - X0, "R": X0 + w - gx, "T": gy - Y0, "B": Y0 + h - gy}
        side = _side(lab.x, lab.y, ext)
        C.add("gate_port_side", side, ds, "side of a port whose net reaches only control pins (gates / bases)")
        R.add("gate_port_nearest_edge", side == min(dist, key=dist.get), ds,
              "gate-only port on the drawing edge nearest the centroid of the gates it drives")
        R.add("gate_port_inside", side == "I", ds, "gate-only port inside the drawing (not on an edge)")

    # R9: comparator latch axis - the cross-coupled devices relative to the input pair
    latch = [d_ for x in S if x["type"] == "cross_coupled" for d_ in x["devices"] if d_ in cen]
    pre = [x for x in S if x["type"] == "diff_pair" and all(d_ in cen for d_ in x["devices"])
           and not set(x["devices"]) & set(latch)]
    if latch and pre:
        pre.sort(key=lambda x: (not all(net_class(g_) == "in" for g_ in x["nets"]["gates"]),
                                {"high": 0, "medium": 1, "low": 2}.get(x["confidence"], 3)))
        pos = position(latch, list(pre[0]["devices"]), cen, p)
        for q in ("", f"@{'comparator' if typ == 'comparator' else 'other_type'}"):
            C.add("latch_position" + q, pos, ds, "cross-coupled devices relative to the input pair (centroids)")
            R.add("latch_stacked" + q, pos in ("above", "below"), ds,
                  "cross-coupled devices above or below the input pair (stacked on its axis), not beside it")

    # R9: bandgap core side - circuits the brief calls a bandgap (diode-connected BJTs with resistors): where the
    # BJTs and diodes stand in the drawing's width (thirds of the device extent)
    hyps = [h_["text"] for h_ in (data.get("hypotheses") or [])]
    bj = [n for n in cen if by[n].kind in ("npn", "pnp", "diode")]
    if any(h_.startswith("bandgap") for h_ in hyps) and len(bj) >= 2 and len(cen) > len(bj):
        u = (sum(cen[n][0] for n in bj) / len(bj) - X0) / w
        third = "left" if u < 1 / 3 else "right" if u > 2 / 3 else "middle"
        C.add("bandgap_core_third", third, ds, "BJT / diode core of a brief-recognised bandgap: third of the drawing "
                                                "width its centroid stands in")
        R.add("bandgap_core_left", third == "left", ds, "bandgap BJT / diode core in the left third of the drawing")

    # R9: LDO band count and pass-device position (the brief's 'linear regulator (LDO)' hypothesis)
    nb = bands(cen, p) if len(cen) >= 2 else 1
    D.add(f"bands@{sc}", nb, ds, sc, f"horizontal bands (device rows split by gaps of >= {BAND_GAP} pitches), "
                                     f"drawings of {sc} size")
    ldo = next((h_ for h_ in hyps if "linear regulator (LDO)" in h_), None)
    if ldo:
        C.add("ldo_bands", "1" if nb == 1 else "2" if nb == 2 else "3+", ds, "bands of an LDO drawing")
        R.add("ldo_two_or_more_bands", nb >= 2, ds, "LDO drawn in two or more bands")
        pas = ldo.split("with pass device ")[-1].split(":")[0].strip()
        dp = [x for x in S if x["type"] == "diff_pair" and all(d_ in cen for d_ in x["devices"])]
        if pas in cen and dp:
            C.add("ldo_pass_position", position([pas], list(dp[0]["devices"]), cen, p), ds,
                  "LDO pass device relative to the error amplifier's input pair")

    # R9: switched-capacitor arrays - three or more capacitors on one non-rail net: one row, one column or other
    for n, lst in npins.items():
        if _rail(n):
            continue
        caps = sorted({x for x, _r in lst if by[x].kind == "cap" and x in cen})
        if len(caps) < 3:
            continue
        row_ = all(abs(cen[x][1] - cen[caps[0]][1]) <= TIE * p for x in caps)
        col_ = all(abs(cen[x][0] - cen[caps[0]][0]) <= TIE * p for x in caps)
        axis = "row" if row_ else "column" if col_ else "other"
        sw = any(y.kind in MOS and net_class(y.pins.get("g") or "") == "clk" for y in by.values())
        for q in ("", "@clocked" if sw else "@unclocked"):
            C.add("cap_array_axis" + q, axis, ds, "three or more capacitors on one non-rail net: in one row, one "
                                                  "column, or neither" + (" (circuit with clocked switches)"
                                                                          if q == "@clocked" else ""))

    # R8: symmetric pairs the brief does not list (same kind, related by a shared gate and / or channel net, one
    # partner each): level, mirrored, and facing as the R2 rule asks
    from n2s.studio.arrangecheck import RULE
    for e in symmetric_pairs(c, S):
        a, b, rel = e["a"], e["b"], e["relation"]
        if a not in cen or b not in cen:
            continue
        ga, gb = (desc.get(x, {}).get("gate") for x in (a, b))
        lv = abs(cen[a][1] - cen[b][1]) <= TIE * p
        mir = ga in ("L", "R") and gb in ("L", "R") and ga != gb
        R.add(f"sympair_level_mirrored@{rel}", lv and mir, ds,
              f"circuit-symmetric pair ({rel}) not listed as a structure: level and mirrored")
        R.add("sympair_level_mirrored", lv and mir, ds, "circuit-symmetric pair not listed as a structure: level and "
                                                        "mirrored")
        if lv and mir:
            left, right = (a, b) if cen[a][0] < cen[b][0] else (b, a)
            gl, gr = desc[left].get("gate"), desc[right].get("gate")
            facing = "inward" if (gl, gr) == ("R", "L") else "outward"
            R.add(f"sympair_facing_rule@{rel}", facing == RULE.get(rel), ds,
                  f"circuit-symmetric pair ({rel}) drawn level and mirrored: facing as the R2 rule asks")

    # R8: passives that bridge a stage at depth gap 1 (a capacitor / resistor between a transistor's gate and drain
    # nets, both reached from the inputs): outside the forward path, horizontal, next to the stage
    fwd = [st_["device"] for pth in ((data.get("paths") or {}).get("signal") or [])[:6] for st_ in pth["steps"]]
    for e in bridging_passives(c, data):
        n, tr = e["device"], e["stage"]
        if n not in cen or tr not in cen:
            continue
        o = desc.get(n) or {}
        ys = [cen[x][1] for x in dict.fromkeys(fwd) if x in cen and x != n]
        if ys:
            R.add("bridge1_outside", cen[n][1] < min(ys) - TIE * p or cen[n][1] > max(ys) + TIE * p, ds,
                  "gap-1 bridging passive above or below every forward-path device")
        if "axis" in o:
            R.add("bridge1_horizontal", o["axis"] == "H", ds, "gap-1 bridging passive drawn horizontal")
        dist = math.hypot(cen[n][0] - cen[tr][0], cen[n][1] - cen[tr][1]) / p
        R.add("bridge1_beside_stage", dist <= 1.5, ds, "gap-1 bridging passive within 1.5 pitches of the transistor "
                                                       "it bridges")

    # R8: switching-converter power trains (a half bridge on an inductor): recognition against the benchmark type,
    # drawn from the input side to the output side left to right
    trains = converter_trains(c)
    if trains:
        R.add("converter_hyp_type_ok", typ == "power", ds, "a switching-converter power train recognised (half bridge "
                                                           "on an inductor): the benchmark's type is power")
    for e in trains:
        sw, ind, out = [x for x in e["switches"] if x in cen], e["inductor"], [x for x in e["output"] if x in cen]
        if not sw or ind not in cen or not out:
            continue
        sx = sum(cen[x][0] for x in sw) / len(sw)
        ox = sum(cen[x][0] for x in out) / len(out)
        steps = [(sx, cen[ind][0]), (cen[ind][0], ox)]       # from the input side to the output side
        if e["order"] == "input-inductor-switch":
            steps = [(ox, cen[ind][0]), (cen[ind][0], sx)]
        R.addk("converter_train_ltr_step", sum(b_ >= a_ - TIE * p for a_, b_ in steps), 2, ds,
               "power train step (switch node -> inductor -> output) not right to left")
        R.add("converter_train_ltr", all(b_ >= a_ - TIE * p for a_, b_ in steps), ds,
              "whole power train (switches, inductor, output) reads left to right")
        R.add("converter_inductor_horizontal", (desc.get(ind) or {}).get("axis") == "H", ds,
              "power-train inductor drawn horizontal")


# ============================================================================ main
def summarise_labels(L: dict) -> dict:
    out = {}
    for key, g in L.items():
        out[key] = {k: _rate(sum(v), len(v)) for k, v in sorted(g.items())}
    return out


def summarise_sides(P: dict) -> dict:
    return {key: {k: _cat(v) for k, v in sorted(g.items())} for key, g in P.items()}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--limit", type=int, default=0, help="only the first N dev pairs (smoke runs)")
    ap.add_argument("--no-index", action="store_true", help="do not write the dev exemplar index")
    ap.add_argument("--out", default=str(KNOW / "learned_conventions.json"))
    a = ap.parse_args()

    man_bytes = MANIFEST.read_bytes()
    man = json.loads(man_bytes)
    rows = [r for r in man["pairs"] if r.get("split") == "dev" and r.get("reference") == "exact"]
    rows.sort(key=lambda r: r["id"])
    # the statistics leave out the families of the dev evaluation pairs (DEV_SUBSETS.json holdout_families) and every
    # dev pair that is a near duplicate (topology similarity >= NEAR_DUPLICATE_SIM) of a dev_confirm90 pair in another
    # family (n2s.topo_sim.holdout_ids), so the house rules, label rates and hints a dev evaluation sees were never
    # fitted on its own official drawing or an isomorphic one; one knowledge file serves dev, val and test alike. The
    # exemplar index keeps every dev pair (exemplars() excludes the query's own family and near duplicates at
    # look-up time).
    subsets = ROOT / "data/r7_bench/DEV_SUBSETS.json"
    held = {"families": [], "near_duplicates": {}, "ids": []}
    if subsets.exists():
        from n2s.topo_sim import holdout_ids
        held = holdout_ids(subsets)
    holdout = set(held["ids"])
    if a.limit:
        rows = rows[: a.limit]
    R, C, D = Rates(), Cats(), Dists()
    L: dict = defaultdict(lambda: defaultdict(list))
    P: dict = defaultdict(lambda: defaultdict(Counter))
    entries, failed, used = [], [], Counter()
    t0 = time.time()
    from n2s.topo_sim import signature, slot_grid
    for k, r in enumerate(rows):
        assert r["split"] == "dev"
        if r["id"] not in holdout:
            try:
                pair_stats(r["id"], r, R, C, D, L, P)
                used[r.get("source", "?")] += 1
            except Exception as e:  # noqa: BLE001 - a pair that cannot be read is counted, not fatal
                failed.append({"id": r["id"], "error": f"{type(e).__name__}: {str(e)[:160]}"})
                continue
        if not a.no_index:
            try:
                d = BENCH / r["id"]
                c = load_design((d / "input.sp").read_text(), r["id"], flatten=False)
                ref = Drawing.from_json((d / "reference.json").read_text())
                entries.append({"id": r["id"], "split": "dev", "source": r.get("source"), "type": r.get("type"),
                                "complexity": r.get("complexity"), "title": (r.get("title") or "")[:120],
                                "sig": signature(c).to_dict(), **slot_grid(ref)})
            except Exception:  # noqa: BLE001
                pass
        if (k + 1) % 500 == 0:
            print(f"  {k + 1}/{len(rows)} pairs, {time.time() - t0:.0f}s", file=sys.stderr)
    res = {
        "meta": {
            "generated_by": "scripts/r7/learn_conventions.py",
            "split": "dev", "reference": "exact",
            "manifest_sha256": hashlib.sha256(man_bytes).hexdigest(),
            "n_pairs": len(rows), "n_used": sum(used.values()), "n_failed": len(failed),
            "used_by_dataset": dict(sorted(used.items())), "failed": failed[:50],
            "row_col_tie_pitch": TIE, "seconds": round(time.time() - t0, 1),
            "note": "dev official drawings only; never val or test",
            "holdout_families": len(held["families"]),
            "holdout_pairs": sum(1 for r in rows if r["id"] in holdout),
            "holdout_near_duplicates": sorted(set(held["near_duplicates"]) & {r["id"] for r in rows}),
        },
        "rates": R.to_json(),
        "categorical": C.to_json(),
        "labels": summarise_labels(L),
        "port_side": summarise_sides(P),
        "distributions": D.to_json(),
    }
    for name in [k for k in D.v if k.startswith("aspect@") or k == "label_only_share"]:   # R3 keys: their maximum
        if D.v[name]["*"]:
            res["distributions"][name]["max"] = round(max(D.v[name]["*"]), 4)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res, indent=1, sort_keys=False) + "\n")
    print(f"wrote {a.out}: {res['meta']['n_used']} pairs used, {len(failed)} failed")
    if not a.no_index:
        from n2s.topo_sim import save_index
        p = save_index(entries)
        print(f"wrote {p}: {len(entries)} dev exemplars, {p.stat().st_size // 1024} KiB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
