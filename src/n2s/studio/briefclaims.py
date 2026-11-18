"""What the analysis brief's statements imply about the drawing, and whether a drawing follows them (LLM_SPEC R5).

The brief (n2s.studio.brief) names structures, paths, stack levels, rail-like nets, high fan-out nets and hypotheses.
With the house rules beside it, most of these statements are drawing guidance: a mirror is "one row" (H4.1), a
cascode "the same column" (H3.6), a signal path "left to right" (H1.2), a list of stack levels reads as rows. This
module turns each statement into a claim with a reference-free test on a drawing, so that one can measure

  - on the official dev drawings, how often designers draw what the statement implies (its precision as drawing
    guidance; scripts/r7/learn_conventions.py records the rates as rates.brief_<kind>.<test>[@qualifier], hold-out
    families excluded), and
  - on a draft, whether the model drew what the statement implies (scripts/r7/analyze_r5.py: the -nobrief knob
    diagnosis).

claims(data)        [{"kind", "qual", ...payload}] from brief.brief_data (or brief_v2 data: same structures)
check(claim, geo)   {test: bool | (followed, instances)} on one drawing (Geo); empty when the drawing lacks the
                    claim's devices (counts / rate read either form)
Geo(drawing)        device centres in the drawing's own pitch (median nearest-neighbour distance), y down; rows and
                    columns with the learn_conventions tolerance (0.35 pitch)
KIND_TESTS          the test of each kind that the rates and the diagnosis report (the drawing implication)

Qualifiers: structures carry the brief's confidence (high / medium / low); cascodes also their node (series: the
node joins only the two devices; shared: it also feeds others; LLM_SPEC R5 (c)); mirrors their number of outputs
(one / several: several outputs are mostly bias distribution); signal paths the basis of their inputs (names /
topology). Hypotheses are checked against the benchmark's own labels where a test exists (recognition precision):
circuit function against the manifest type, port directions against the official port side.
"""
from __future__ import annotations

from collections import defaultdict
from itertools import combinations

TIE = 0.35
NLIKE = ("nmos", "npn", "njfet")

# kind -> (test reported as the drawing implication, house rule / brief line it rests on)
KIND_TESTS = {
    "diff_pair": ("level_mirrored", "H3.1: halves on one row, mirror images"),
    "cross_coupled": ("level_mirrored", "H3.4: level and mirrored"),
    "tail": ("rail_side", "H3.3: tail on the rail side of its pair"),
    "tail_centred": ("centred", "H3.3: tail centred on the pair's axis"),
    "mirror": ("one_row", "H4.1: bias mirror in one row"),
    "mirror_ref_end": ("ref_at_end", "H4.1: reference at an end of the row"),
    "mirror_load": ("one_row", "H3.5: active-load mirror in one row"),
    "load": ("one_row", "loads of a pair level"),
    "cascode": ("same_col", "H3.6: cascode in the column of the device it cascodes"),
    "stack": ("same_col", "stacked input in one column"),
    "inverter": ("stacked", "PMOS directly above the NMOS"),
    "bias_branch": ("outside", "H4.2: bias leg outside the devices it biases"),
    "cm_sense": ("one_row", "CM sense pair level"),
    "source_coupled_group": ("one_row", "source-coupled devices level"),
    "signal_path": ("ltr_step", "H1.2 / H5.1: the path reads left to right (per step)"),
    "feedback": ("outside", "H5.2: feedback element above or below the forward path"),
    "branch": ("same_col_step", "branch line: supply-to-ground chain (read as a column; per step)"),
    "levels": ("same_row", "stack levels: devices of one level (read as one row; per device pair)"),
    "levels_order": ("above", "stack levels: a lower level number above (per device pair of different levels)"),
    "rail_like": ("labelled", "'draw it like a rail': drawn in pieces joined by name"),
    "high_fanout": ("labelled", "high fan-out net (read as a label candidate)"),
    "bias_line": ("labelled", "hypothesis 'net X is a bias line' (H6.2: bias nets as labels)"),
    "port_dir": ("side_ok", "hypothesis 'port X is probably an input / output' (H7.1: inputs left, outputs right)"),
    "function": ("type_ok", "circuit-function hypothesis (recognition: against the benchmark's type label)"),
}

# circuit-function hypotheses (brief.hypotheses text): (qualifier, text it starts with or contains, benchmark types
# (manifest 'type') that agree); the first match wins
FUNCTION_TYPES = (
    ("latch_comparator", "latch / comparator", {"comparator", "data_converter", "logic"}),
    ("regenerative_latch", "regenerative latch", {"comparator", "oscillator", "logic", "data_converter"}),
    ("bandgap", "bandgap", {"reference_bias"}),
    ("switched_capacitor", "switched-capacitor", {"switched_capacitor", "data_converter", "filter"}),
    ("rf_lc", "RF / LC", {"rf", "oscillator"}),
    ("logic", "logic / inverter", {"logic"}),
    ("small_signal", "small-signal", {"small_signal_model"}),
    ("mirror_bias", "current mirror / bias", {"current_mirror", "reference_bias"}),
    ("ldo", "linear regulator", {"power"}),
    ("feedback_divider", "feedback divider", {"power", "reference_bias", "amplifier"}),
    ("amplifier", "amplifier", {"amplifier", "power", "filter", "rf"}),
    ("differential_stage", "differential stage", {"amplifier", "comparator", "rf", "data_converter", "filter"}),
)


def function_of(text: str):
    """(qualifier, types) of a circuit-function hypothesis, or None."""
    for q, key, types in FUNCTION_TYPES:
        if key in text:
            return q, types
    return None


class Geo:
    """One drawing's device centres in its own pitch units (y down), orientation descriptors, label nets and port /
    marker sides."""

    def __init__(self, dr):
        from .. import fidelity as F
        from ..drawing import label_nets, orientation_descriptor

        cen = {n: d.center() for n, d in dr.devices.items()}
        self.p = F.pitch(cen, fallback=6.0 * (dr.unit or 10.0)) or 1.0
        self.c = {n: (x / self.p, y / self.p) for n, (x, y) in cen.items()}
        self.o = {n: dict(orientation_descriptor(d)) for n, d in dr.devices.items()}
        self.labels = set(label_nets(dr))
        ext = F._extent(cen, self.p)
        self.side = defaultdict(set)
        for lab in dr.labels:
            if lab.net and lab.kind == "port":
                self.side[lab.net].add(F._side(lab.x, lab.y, ext))

    def has(self, *ds) -> bool:
        return all(d in self.c for d in ds)

    def level(self, a, b) -> bool:
        return abs(self.c[a][1] - self.c[b][1]) <= TIE

    def col(self, a, b) -> bool:
        return abs(self.c[a][0] - self.c[b][0]) <= TIE

    def above(self, a, b) -> bool:
        return self.c[a][1] < self.c[b][1] - TIE

    def left_of(self, a, b) -> bool:
        return self.c[a][0] < self.c[b][0] - TIE


def _pin_counts(circuit) -> dict:
    k: dict = defaultdict(int)
    for d in circuit.devices:
        for n in d.pins.values():
            if n:
                k[n] += 1
    return k


def claims(data: dict, circuit=None) -> list[dict]:
    """Every drawing-relevant statement of a brief (brief.brief_data) as a claim. `circuit` (the brief's Circuit)
    gives the cascode node class (series / shared); without it the qualifier is 'unknown'."""
    out: list[dict] = []
    S = data.get("structures") or []
    sid = {s["id"]: s for s in S}
    by = {d["name"]: d for d in (data.get("facts") or {}).get("devices") or []}
    pins = _pin_counts(circuit) if circuit is not None else {}
    for s in S:
        t, conf, r = s["type"], s["confidence"], s["roles"]
        if t in ("diff_pair", "cross_coupled") and len(s["devices"]) == 2:
            out.append({"kind": t, "qual": conf, "a": s["devices"][0], "b": s["devices"][1]})
        elif t == "tail":
            pr = sid.get(r.get("pair"))
            if pr and len(pr["devices"]) == 2 and pr["devices"][0] in by:
                c = {"qual": conf, "t": r["tail"], "pair": list(pr["devices"]), "nlike": by[pr["devices"][0]]["kind"]
                     in NLIKE}
                out.append({"kind": "tail", **c})
                out.append({"kind": "tail_centred", **c})
        elif t in ("mirror", "mirror_load"):
            q = conf if t == "mirror_load" else f"{conf}|{'one' if len(r['outputs']) == 1 else 'several'}"
            out.append({"kind": t, "qual": q, "ref": r["reference"], "outs": list(r["outputs"])})
            if t == "mirror":
                out.append({"kind": "mirror_ref_end", "qual": q, "ref": r["reference"], "outs": list(r["outputs"])})
        elif t == "load" and len(s["devices"]) >= 2:
            out.append({"kind": "load", "qual": conf, "devs": list(s["devices"])})
        elif t in ("cascode", "stack"):
            node = s["nets"].get("node")
            nq = ("series" if pins.get(node, 0) <= 2 else "shared") if pins and node else "unknown"
            out.append({"kind": t, "qual": f"{conf}|{nq}" if t == "cascode" else conf, "node_class": nq,
                        "lo": r["lower"], "up": r["upper"]})
        elif t == "inverter":
            out.append({"kind": "inverter", "qual": conf, "n": r["nmos"], "p": r["pmos"]})
        elif t == "bias_branch":
            out.append({"kind": "bias_branch", "qual": conf, "d": r["diode"], "users": list(r["biases"])})
        elif t in ("cm_sense", "source_coupled_group"):
            out.append({"kind": t, "qual": conf, "devs": list(s["devices"])})
    P = data.get("paths") or {}
    basis = str((P.get("basis") or {}).get("inputs") or "").split(" ")[0] or "-"
    fwd: list = []
    for p in (P.get("signal") or [])[:6]:                  # the paths the brief text shows
        devs = list(dict.fromkeys(st["device"] for st in p["steps"]))
        fwd += devs
        out.append({"kind": "signal_path", "qual": basis, "devs": devs})
    for fb in (P.get("feedback") or [])[:6]:
        out.append({"kind": "feedback", "qual": "-", "dev": fb["device"], "fwd": list(dict.fromkeys(fwd))})
    for b in (P.get("branches") or [])[:6]:
        out.append({"kind": "branch", "qual": "-", "devs": [x for x in b if x in by]})
    lv = {int(k): list(v) for k, v in (P.get("levels") or {}).items()}
    if lv:
        shown = dict(list(lv.items())[:10])
        out.append({"kind": "levels", "qual": "-", "levels": shown})
        out.append({"kind": "levels_order", "qual": "-", "levels": shown})
    f = data.get("facts") or {}
    for n in f.get("rail_like") or []:
        out.append({"kind": "rail_like", "qual": "-", "net": n})
    for n, _k in f.get("high_fanout_nets") or []:
        out.append({"kind": "high_fanout", "qual": "-", "net": n})
    for h in data.get("hypotheses") or []:
        txt = h["text"]
        if txt.startswith("port ") and " is probably an " in txt:
            net = txt.split(" ")[1]
            d = "in" if " is probably an input" in txt else "out"
            out.append({"kind": "port_dir", "qual": d, "net": net, "dir": d})
        elif txt.startswith("net ") and " is a bias line" in txt:
            out.append({"kind": "bias_line", "qual": "-", "net": txt.split(" ")[1]})
        elif not txt.startswith(("net ", "port ", "cell ")):
            fn = function_of(txt)
            if fn:
                out.append({"kind": "function", "qual": fn[0], "types": sorted(fn[1]), "text": txt})
    return out


def check(cl: dict, g: Geo, *, circuit_type: str | None = None) -> dict:
    """{test: bool | (followed, instances)} of one claim on one drawing; {} when the drawing cannot answer it."""
    k, R = cl["kind"], {}
    if k in ("diff_pair", "cross_coupled"):
        a, b = cl["a"], cl["b"]
        if g.has(a, b):
            ga, gb = g.o[a].get("gate"), g.o[b].get("gate")
            R["level"] = g.level(a, b)
            R["mirrored"] = bool(ga and gb and ga != gb)
            R["level_mirrored"] = R["level"] and R["mirrored"]
    elif k in ("tail", "tail_centred"):
        t, (a, b) = cl["t"], cl["pair"]
        if g.has(t, a, b):
            if cl["nlike"]:
                R["rail_side"] = g.c[t][1] > max(g.c[a][1], g.c[b][1]) + TIE
            else:
                R["rail_side"] = g.c[t][1] < min(g.c[a][1], g.c[b][1]) - TIE
            R["centred"] = abs(g.c[t][0] - (g.c[a][0] + g.c[b][0]) / 2) <= TIE
    elif k in ("mirror", "mirror_load", "mirror_ref_end"):
        outs = [o for o in cl["outs"] if o in g.c]
        if cl["ref"] in g.c and outs:
            R["one_row"] = all(g.level(cl["ref"], o) for o in outs)
            xs = [g.c[o][0] for o in outs]
            xd = g.c[cl["ref"]][0]
            R["ref_at_end"] = xd < min(xs) - TIE or xd > max(xs) + TIE
    elif k in ("load", "cm_sense", "source_coupled_group"):
        ds = [d for d in cl["devs"] if d in g.c]
        if len(ds) >= 2:
            R["one_row"] = all(g.level(ds[0], d) for d in ds[1:])
    elif k in ("cascode", "stack"):
        if g.has(cl["lo"], cl["up"]):
            R["same_col"] = g.col(cl["lo"], cl["up"])
    elif k == "inverter":
        if g.has(cl["n"], cl["p"]):
            R["same_col"] = g.col(cl["n"], cl["p"])
            R["stacked"] = R["same_col"] and g.above(cl["p"], cl["n"])
    elif k == "bias_branch":
        users = [u for u in cl["users"] if u in g.c]
        if cl["d"] in g.c and users:
            xs = [g.c[u][0] for u in users]
            xd = g.c[cl["d"]][0]
            R["outside"] = xd < min(xs) - TIE or xd > max(xs) + TIE
            R["level_with_user"] = any(g.level(cl["d"], u) for u in users)
    elif k == "signal_path":
        ds = [d for d in cl["devs"] if d in g.c]
        if len(ds) >= 2:
            steps = list(zip(ds, ds[1:]))
            R["ltr_step"] = (sum(not g.left_of(b, a) for a, b in steps), len(steps))
            R["ltr_all"] = all(not g.left_of(b, a) for a, b in steps)
            R["one_row"] = all(g.level(ds[0], d) for d in ds[1:])
    elif k == "feedback":
        fwd = [d for d in cl["fwd"] if d in g.c and d != cl["dev"]]
        if cl["dev"] in g.c and fwd:
            y = g.c[cl["dev"]][1]
            ys = [g.c[d][1] for d in fwd]
            R["outside"] = y < min(ys) - TIE or y > max(ys) + TIE
    elif k == "branch":
        ds = [d for d in cl["devs"] if d in g.c]
        if len(ds) >= 2:
            steps = list(zip(ds, ds[1:]))
            R["same_col_step"] = (sum(g.col(a, b) for a, b in steps), len(steps))
            R["one_col"] = all(g.col(ds[0], d) for d in ds[1:])
    elif k in ("levels", "levels_order"):
        devs = {d: lvl for lvl, v in cl["levels"].items() for d in v if d in g.c}
        same = [(a, b) for a, b in combinations(sorted(devs), 2) if devs[a] == devs[b]]
        diff = [(a, b) if devs[a] < devs[b] else (b, a) for a, b in combinations(sorted(devs), 2)
                if devs[a] != devs[b]]
        if k == "levels" and same:
            R["same_row"] = (sum(g.level(a, b) for a, b in same), len(same))
        if k == "levels_order" and diff:
            R["above"] = (sum(g.above(a, b) for a, b in diff), len(diff))
            R["not_level"] = (sum(not g.level(a, b) for a, b in diff), len(diff))
    elif k in ("rail_like", "high_fanout", "bias_line"):
        R["labelled"] = cl["net"] in g.labels
    elif k == "port_dir":
        sides = g.side.get(cl["net"])
        if sides:
            R["side_ok"] = ("L" if cl["dir"] == "in" else "R") in sides
    elif k == "function" and circuit_type:
        R["type_ok"] = circuit_type in cl["types"]
    return R


def counts(v) -> tuple[int, int]:
    """(followed, instances) of one test result: a bool is one instance; a counted test ((k, n): device pairs of
    the stack levels, steps of a path or branch) stands for n instances."""
    if isinstance(v, tuple):
        return int(v[0]), int(v[1])
    return int(bool(v)), 1


def rate(v) -> float:
    k, n = counts(v)
    return k / n if n else float("nan")


__all__ = ["FUNCTION_TYPES", "KIND_TESTS", "Geo", "check", "claims", "counts", "function_of", "rate"]
