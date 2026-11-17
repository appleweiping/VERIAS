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
                 inputs left of outputs
  categorical    diff-pair gate style (outward / inward / same side); mirror reference position (left / right /
                 between)
  labels         P(net drawn as labels | net class, fan-out bucket); by declared-port flag; per dataset
  port_side      P(side of a port / marker | class) with sides L R T B and I (inside), on the device extent
  distributions  compactness (U, NN median, strip; n2s.fidelity.compactness), device pitch, row / column steps,
                 diff-pair half separation, crossings / bends / net labels per device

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
    """rail_supply | rail_ground | bias | clk | in | out | other (named, unclassified) | internal (auto name)."""
    if is_ground(net):
        return "rail_ground"
    if is_supply(net):
        return "rail_supply"
    c = classify_port(net)
    return "internal" if c is None else c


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
                R.add("mos_rail_consistent", ok, ds, "MOS channel oriented with its supply-side pin up / ground pin down")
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

    # ---------------------------------------------------------------- structures
    for a, b, s in st.diff_pairs:
        if a not in cen or b not in cen:
            continue
        oa, ob = desc.get(a, {}), desc.get(b, {})
        lv = level(a, b)
        mir = bool(oa.get("gate") and ob.get("gate") and oa["gate"] != ob["gate"])
        R.add("diffpair_level", lv, ds, "diff-pair halves on one row")
        R.add("diffpair_mirrored", mir, ds, "diff-pair halves mirror images (opposite gate sides)")
        R.add("diffpair_level_mirrored", lv and mir, ds, "diff-pair halves level and mirrored")
        if lv:
            D.add("diffpair_sep_pitch", abs(cen[a][0] - cen[b][0]) / p, ds, cx,
                  "horizontal separation of level diff-pair halves, in device pitches")
            left, right = (a, b) if cen[a][0] < cen[b][0] else (b, a)
            gl, gr = desc.get(left, {}).get("gate"), desc.get(right, {}).get("gate")
            if gl and gr:
                style = "outward" if (gl, gr) == ("L", "R") else "inward" if (gl, gr) == ("R", "L") else "same_side"
                C.add("diffpair_gates", style, ds, "gate style of level diff-pair halves")
        for t in st.tails:
            dt = by.get(t)
            if dt is None or t not in cen or s not in dt.pins.values():
                continue
            below = cen[t][1] > max(cen[a][1], cen[b][1]) + TIE * p
            R.add("tail_below_pair", below, ds, "tail device below its diff pair")
            mid = (cen[a][0] + cen[b][0]) / 2
            R.add("tail_centred", abs(cen[t][0] - mid) <= TIE * p, ds,
                  "tail device centred under its diff pair (within 0.35 pitch)")
    for devs, g, diode in st.mirrors:
        devs = [x for x in devs if x in cen]
        outs = [x for x in devs if x != diode]
        if diode not in cen or not outs:
            continue
        R.add("mirror_level", all(level(diode, o) for o in outs), ds, "mirror devices on one row")
        xs = [cen[o][0] for o in outs]
        xd = cen[diode][0]
        if xd < min(xs) - TIE * p:
            pos = "left"
        elif xd > max(xs) + TIE * p:
            pos = "right"
        else:
            pos = "between"
        C.add("mirror_ref_position", pos, ds, "mirror reference (diode device) relative to its outputs")
        R.add("mirror_ref_at_end", pos != "between", ds, "mirror reference at an end of the mirror")
        if pos != "between":
            R.add("mirror_ref_left_given_end", pos == "left", ds, "mirror reference left of its outputs (given at an end)")
    for lo, up in st.cascodes:
        if lo in cen and up in cen:
            R.add("cascode_same_col", abs(cen[lo][0] - cen[up][0]) <= TIE * p, ds, "cascode pair in one column")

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
        },
        "rates": R.to_json(),
        "categorical": C.to_json(),
        "labels": summarise_labels(L),
        "port_side": summarise_sides(P),
        "distributions": D.to_json(),
    }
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
