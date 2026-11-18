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
                 about the drawing and how often the official drawing follows it (n2s.studio.briefclaims)
  categorical    diff-pair gate style (outward / inward / same side); mirror reference position (left / right /
                 between); facing of symmetric neighbours per relation (sym_facing@<relation>)
  labels         P(net drawn as labels | net class, fan-out bucket); by declared-port flag; per dataset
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
def pair_stats(pid: str, row: dict, R: Rates, C: Cats, D: Dists, L: dict, P: dict):
    d = BENCH / pid
    c = load_design((d / "input.sp").read_text(), pid, flatten=False)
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
                        ("by_dataset_class", f"{ds}|{cls}")):
                L[key[0]][key[1]].append(lab)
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
    # the statistics leave out the families of the dev evaluation pairs (DEV_SUBSETS.json holdout_families), so the
    # house rules, label rates and hints a dev evaluation sees were never fitted on its own official drawing; one
    # knowledge file serves dev, val and test alike. The exemplar index keeps every dev pair (exemplars() excludes
    # the query's own family at look-up time).
    subsets = ROOT / "data/r7_bench/DEV_SUBSETS.json"
    holdout = set(json.loads(subsets.read_text())["holdout_families"]) if subsets.exists() else set()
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
        if r.get("family") not in holdout:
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
            "holdout_families": len(holdout),
            "holdout_pairs": sum(1 for r in rows if r.get("family") in holdout),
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
