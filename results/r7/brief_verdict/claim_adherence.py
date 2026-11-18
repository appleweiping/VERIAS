"""Claim adherence of the brief v2 on dev_probe30 (runs/r7_594528a4/dev, code 594528a4). Offline, read-only.

For every pair: rebuild the brief-v2 text (n2s.studio.brief2.brief) and check it equals the brief section of the
saved draft_only request; build the claims the v2 text states (n2s.studio.briefclaims.claims on brief_data, filtered
to what the v2 text shows, plus the R8 statements and the inputs/outputs line); check each claim instance on the
official drawing, the brief2 / nobrief / briefv1 scored drawings; classify; and check whether the arrangement
checks (n2s.studio.arrangecheck.findings, mode draft, hold-out prior) flag the claim on the brief2 / nobrief drafts.
"""
from __future__ import annotations

import json
import math
import random
import statistics as S
import sys
from collections import Counter, defaultdict
from pathlib import Path
from types import SimpleNamespace

ROOT = Path("/home/user/Netlist2Schematic")
sys.path.insert(0, str(ROOT / "src"))
RUN = ROOT / "runs/r7_594528a4/dev"
BENCH = ROOT / "data/external/r7_bench"
OUT = Path(__file__).resolve().parent
ARMS = {"brief2": "draft_only", "nobrief": "draft_only-nobrief", "briefv1": "draft_only-briefv1"}
PRIOR = ROOT / "models/r7/layout_prior_devholdout.pkl"


def load(path):
    rows = {}
    for line in path.read_text().splitlines():
        if line.strip():
            r = json.loads(line)
            rows[r["pair"]] = r
    return rows


def session_of(pid):
    from n2s.bench7 import load_design
    from n2s.recognize import recognize
    deck = (RUN / "draft_only" / pid / "input.sp").read_text()
    assert deck == (BENCH / pid / "input.sp").read_text()
    c = load_design(deck, pid, flatten=False)
    return SimpleNamespace(circuit=c, st=recognize(c), deck_text=deck, name=pid)


def official(pid):
    from n2s.drawcheck import resolve_nets
    from n2s.drawing import Drawing
    return resolve_nets(Drawing.from_json((BENCH / pid / "reference.json").read_text()))[0]


def scored(arm, pid, rec):
    from n2s.drawing import Drawing
    k = rec["scored_version"]
    fin = RUN / arm / pid / "final" / "drawing.json"
    ver = RUN / arm / pid / f"v{k}" / "drawing.json"
    a = fin.read_text()
    same = ver.exists() and json.loads(ver.read_text()) == json.loads(a)
    return Drawing.from_json(a), same


def saved_brief(txt):
    if "# Analysis brief\n" not in txt:
        return None
    s = txt.split("# Analysis brief\n", 1)[1].split("\n\n", 1)[1]
    cut = [i for i in (s.find(m) for m in ("\n\n# Hints:", "\n\n# Exemplars", "\n\n# Arrangement of a similar",
                                           "\n\n# Other similar", "\n\nWrite the schematic.")) if i >= 0]
    return s[:min(cut)] if cut else s


# ------------------------------------------------------------------------------------------------ claims (v2)
STRUCT_KEY = {"diff_pair": "brief_diff_pair_level_mirrored", "cross_coupled": "brief_cross_coupled_level_mirrored",
              "tail": "brief_tail_rail_side", "tail_centred": "brief_tail_centred_centred",
              "mirror": "brief_mirror_one_row", "mirror_ref_end": "brief_mirror_ref_end_ref_at_end",
              "mirror_load": "brief_mirror_load_one_row", "load": "brief_load_one_row",
              "cascode": "brief_cascode_same_col", "stack": "brief_stack_same_col",
              "inverter": "brief_inverter_stacked", "bias_branch": "brief_bias_branch_outside",
              "cm_sense": "brief_cm_sense_one_row"}


def v2_claims(s, data, conv):
    """[(claim, meta)] of the statements the v2 brief text makes that imply something about the drawing, one
    instance per testable unit (a signal-path step, a mirror output for the mirrored statement)."""
    from n2s.studio import brief2 as B2
    from n2s.studio.briefclaims import claims
    c = s.circuit
    pins = B2._pin_count(c)
    S_ = data["structures"]
    sid = {x["id"]: x for x in S_}
    out = []
    # which structures the text lists (brief2.brief: max_structures 40, grouped mode at most 8 per type)
    shown, by_type, vis = 0, Counter(), {}
    for x in S_:
        by_type[x["type"]] += 1
        if shown >= 40 or (data["mode"] == "grouped" and by_type[x["type"]] > 8):
            vis[x["id"]] = False
            continue
        shown += 1
        vis[x["id"]] = True
    hidden = 0
    for x in S_:
        sub = {"structures": [x] + ([sid[x["roles"]["pair"]]] if x["type"] == "tail" and x["roles"].get("pair") in sid
                                    else []), "facts": {"devices": data["facts"].get("devices") or []}}
        cl = claims(sub, c)
        if x["type"] == "tail":
            cl = [k for k in cl if k["kind"] in ("tail", "tail_centred")]
        for k in cl:
            kind = k["kind"]
            key = STRUCT_KEY.get(kind)
            conf = x["confidence"]
            if key is None:                                  # listed, no drawing statement (source_coupled_group)
                status, rate = "listed_no_rate", None
            else:
                how = {"cascode": "node", "mirror": "conf|outs", "mirror_ref_end": "conf|outs"}.get(kind, "conf")
                q = B2._qual(x, how, pins)
                if kind == "mirror_ref_end" and q and q.endswith("|one"):
                    continue                                  # v2 leaves it out (an end by construction)
                r = B2._rate(conv, key, q)
                status, rate = ("rated", r[0]) if r else ("listed_no_rate", None)
            if not vis[x["id"]]:
                hidden += 1
                continue
            out.append((k, {"sid": x["id"], "conf": conf, "status": status, "rate": rate, "group": "structure"}))
        # R8: mirror / mirror_load reference and each output as mirror images (stated at >= 0.70)
        if x["type"] in ("mirror", "mirror_load") and vis[x["id"]]:
            key = "mirror_mirrored" if x["type"] == "mirror" else "mirror_load_mirrored"
            q = B2._qual(x, "conf|outs" if x["type"] == "mirror" else "conf", pins)
            r = B2._rate(conv, key, q)
            if r and r[0] >= B2.R8_MIN_PRECISION:
                for o in x["roles"]["outputs"]:
                    out.append(({"kind": f"{x['type']}_mirrored", "qual": q, "ref": x["roles"]["reference"],
                                 "out": o},
                                {"sid": x["id"], "conf": x["confidence"], "status": "rated", "rate": r[0],
                                 "group": "r8"}))
    P = data["paths"]
    sig = P["signal"][:B2.MAX_SIGNAL]
    srate = B2._rate(conv, B2.SIGNAL_KEY)
    basis = str((P.get("basis") or {}).get("inputs") or "").split(" ")[0] or "-"
    steps, fwd = [], []
    for p in sig:
        devs = list(dict.fromkeys(st["device"] for st in p["steps"]))
        fwd += devs
        for a, b in zip(devs, devs[1:]):
            if (a, b) not in steps:
                steps.append((a, b))
    for a, b in steps:
        out.append(({"kind": "signal_path", "qual": basis, "devs": [a, b]},
                    {"sid": None, "conf": basis, "status": "rated" if srate else "listed_no_rate",
                     "rate": srate[0] if srate else None, "group": "path"}))
    frate = B2._rate(conv, B2.FEEDBACK_KEY)
    for fb in P["feedback"][:B2.MAX_FEEDBACK]:
        out.append(({"kind": "feedback", "qual": "-", "dev": fb["device"], "fwd": list(dict.fromkeys(fwd))},
                    {"sid": None, "conf": "-", "status": "rated" if frate else "listed_no_rate",
                     "rate": frate[0] if frate else None, "group": "path"}))
    rrate = B2._rate(conv, B2.RAIL_LIKE_KEY)
    for n in data["facts"]["rail_like"]:
        out.append(({"kind": "rail_like", "qual": "-", "net": n},
                    {"sid": None, "conf": "-", "status": "rated" if rrate else "listed_no_rate",
                     "rate": rrate[0] if rrate else None, "group": "fact"}))
    # inputs / outputs line (kept in v2; H7.1: inputs left, outputs right) - an extension of briefclaims
    for n in P["inputs"]:
        out.append(({"kind": "io_side", "qual": "in", "net": n, "dir": "in"},
                    {"sid": None, "conf": "in", "status": "listed_no_rate", "rate": None, "group": "path"}))
    for n in P["outputs"]:
        out.append(({"kind": "io_side", "qual": "out", "net": n, "dir": "out"},
                    {"sid": None, "conf": "out", "status": "listed_no_rate", "rate": None, "group": "path"}))
    # R8 items: common-gate pairs, stage bridges, converter inductor
    R8 = B2.r8_items(c, data, conv)
    for x in [y for y in R8 if y["kind"] == "common_gate_pair"][:B2.MAX_SYMPAIRS]:
        out.append(({"kind": "common_gate_pair", "qual": "gate", "a": x["a"], "b": x["b"]},
                    {"sid": None, "conf": "-", "status": "rated", "rate": B2._rate(conv, B2.SYMPAIR_KEY)[0],
                     "group": "r8"}))
    for x in [y for y in R8 if y["kind"] == "stage_bridge"][:B2.MAX_BRIDGES]:
        out.append(({"kind": "stage_bridge", "qual": x["part"], "dev": x["device"], "stage": x["stage"]},
                    {"sid": None, "conf": "-", "status": "rated", "rate": B2._rate(conv, B2.BRIDGE_KEY)[0],
                     "group": "r8"}))
    for x in [y for y in R8 if y["kind"] == "converter"]:
        out.append(({"kind": "converter_inductor", "qual": "-", "ind": x["inductor"]},
                    {"sid": None, "conf": "-", "status": "rated", "rate": B2._rate(conv, B2.CONVERTER_KEYS[1])[0],
                     "group": "r8"}))
    # function hypotheses kept in v2 (recognition, not drawing)
    from n2s.studio.briefclaims import function_of
    funcs = []
    for h in data["hypotheses"]:
        t = h["text"]
        if t.startswith(("port ", "net ", "cell ")):
            continue
        fn = function_of(t)
        r = B2._rate(conv, B2.FUNCTION_KEY, fn[0]) if fn else None
        if fn and (r is None or r[0] < B2.FUNCTION_MIN_PRECISION):
            continue
        if fn:
            funcs.append({"qual": fn[0], "types": sorted(fn[1]), "rate": r[0] if r else None})
    return out, hidden, funcs


# ------------------------------------------------------------------------------------------------ tests
TEST = {"diff_pair": "level_mirrored", "cross_coupled": "level_mirrored", "tail": "rail_side",
        "tail_centred": "centred", "mirror": "one_row", "mirror_ref_end": "ref_at_end", "mirror_load": "one_row",
        "load": "one_row", "cascode": "same_col", "stack": "same_col", "inverter": "stacked",
        "bias_branch": "outside", "cm_sense": "one_row", "source_coupled_group": "one_row",
        "signal_path": "ltr_step", "feedback": "outside", "rail_like": "labelled"}


def _gs(g, n):
    x = g.o.get(n, {}).get("gate")
    return x if x in ("L", "R") else None


def test(cl, g, dr):
    """(followed bool, detail dict) or None when the drawing cannot answer."""
    from n2s.studio.briefclaims import check
    k = cl["kind"]
    if k in TEST:
        r = check(cl, g)
        v = r.get(TEST[k])
        if v is None:
            return None
        if isinstance(v, tuple):
            assert v[1] == 1, (k, v)
            v = bool(v[0])
        det = {}
        if k in ("diff_pair", "cross_coupled"):
            det = {"level": r["level"], "mirrored": r["mirrored"]}
        if k == "inverter":
            det = {"same_col": r["same_col"], "above": g.above(cl["p"], cl["n"])}
        return bool(v), det
    if k in ("mirror_mirrored", "mirror_load_mirrored"):
        a, b = _gs(g, cl["ref"]), _gs(g, cl["out"])
        if not g.has(cl["ref"], cl["out"]) or a is None or b is None:
            return None
        return a != b, {}
    if k == "common_gate_pair":
        if not g.has(cl["a"], cl["b"]):
            return None
        ga, gb = _gs(g, cl["a"]), _gs(g, cl["b"])
        lv = g.level(cl["a"], cl["b"])
        mir = ga is not None and gb is not None and ga != gb
        return lv and mir, {"level": lv, "mirrored": mir}
    if k == "stage_bridge":
        if not g.has(cl["dev"], cl["stage"]):
            return None
        (x1, y1), (x2, y2) = g.c[cl["dev"]], g.c[cl["stage"]]
        return math.hypot(x1 - x2, y1 - y2) <= 1.5, {}
    if k == "converter_inductor":
        from n2s.drawing import orientation_descriptor
        d = dr.devices.get(cl["ind"])
        if d is None:
            return None
        ax = orientation_descriptor(d).get("axis")
        if ax is None:
            return None
        return ax == "H", {}
    if k == "io_side":
        sides = g.side.get(cl["net"])
        if not sides:
            return None
        return ("L" if cl["dir"] == "in" else "R") in sides, {}
    raise KeyError(k)


def devices_of(cl):
    k = cl["kind"]
    if k in ("diff_pair", "cross_coupled", "common_gate_pair"):
        return {cl["a"], cl["b"]}
    if k in ("tail", "tail_centred"):
        return {cl["t"], *cl["pair"]}
    if k in ("mirror", "mirror_load", "mirror_ref_end"):
        return {cl["ref"], *cl["outs"]}
    if k in ("mirror_mirrored", "mirror_load_mirrored"):
        return {cl["ref"], cl["out"]}
    if k in ("load", "cm_sense", "source_coupled_group", "signal_path"):
        return set(cl["devs"])
    if k in ("cascode", "stack"):
        return {cl["lo"], cl["up"]}
    if k == "inverter":
        return {cl["n"], cl["p"]}
    if k == "bias_branch":
        return {cl["d"], *cl["users"]}
    if k == "feedback":
        return {cl["dev"], *cl["fwd"]}
    if k == "stage_bridge":
        return {cl["dev"], cl["stage"]}
    if k == "converter_inductor":
        return {cl["ind"]}
    return set()


def anchor_pairs(cl):
    """Device pairs a finding must name to be about this claim (the claim's own relations)."""
    k = cl["kind"]
    if k in ("diff_pair", "cross_coupled", "common_gate_pair"):
        return {frozenset((cl["a"], cl["b"]))}
    if k in ("tail", "tail_centred"):
        return {frozenset((cl["t"], x)) for x in cl["pair"]}
    if k in ("mirror", "mirror_load", "mirror_ref_end"):
        return {frozenset((cl["ref"], o)) for o in cl["outs"]}
    if k in ("mirror_mirrored", "mirror_load_mirrored"):
        return {frozenset((cl["ref"], cl["out"]))}
    if k in ("load", "cm_sense", "source_coupled_group"):
        ds = cl["devs"]
        return {frozenset((a, b)) for i, a in enumerate(ds) for b in ds[i + 1:]}
    if k == "signal_path":
        return {frozenset(cl["devs"])}
    if k in ("cascode", "stack"):
        return {frozenset((cl["lo"], cl["up"]))}
    if k == "inverter":
        return {frozenset((cl["n"], cl["p"]))}
    if k == "bias_branch":
        return {frozenset((cl["d"], u)) for u in cl["users"]}
    if k == "feedback":
        return {frozenset((cl["dev"], u)) for u in cl["fwd"] if u != cl["dev"]}
    if k == "stage_bridge":
        return {frozenset((cl["dev"], cl["stage"]))}
    return set()


def aligned(cl, f, det, g):
    """Does finding f (touching the claim) ask for a change toward the claim's drawing (on an aspect the draft
    breaks)?"""
    k = cl["kind"]
    code = f["code"]
    ev = f.get("evidence") or {}
    if code == "mirror_same_side":
        if k in ("diff_pair", "cross_coupled", "common_gate_pair"):
            return det.get("mirrored") is False
        return k in ("mirror_mirrored", "mirror_load_mirrored")
    if code != "prior_conflict":
        return False
    ax, want = ev["axis"], ev["want"]
    a, b = f["devices"]
    if k in ("diff_pair", "cross_coupled", "common_gate_pair"):
        return ax == "y" and want == "same_row" and det.get("level") is False
    if k in ("mirror", "mirror_load", "load", "cm_sense", "source_coupled_group"):
        return ax == "y" and want == "same_row"
    if k in ("cascode", "stack"):
        return ax == "x" and want == "same_col"
    if k == "inverter":
        if det.get("same_col") is False and ax == "x" and want == "same_col":
            return True
        if det.get("above") is False and ax == "y":
            return (a == cl["p"] and want == "above") or (a == cl["n"] and want == "below")
        return False
    if k == "tail":
        if ax != "y":
            return False
        tail_is_a = a == cl["t"]
        want_below = cl["nlike"]
        return (want == "below") == (want_below == tail_is_a) and want != "same_row"
    if k in ("tail_centred", "mirror_ref_end", "bias_branch"):
        return ax == "x"
    if k == "signal_path":
        p, q = cl["devs"]
        if ax != "x":
            return False
        return (a == p and want in ("left_of", "same_col")) or (a == q and want in ("right_of", "same_col"))
    if k == "feedback":
        return ax == "y" and want != "same_row"
    if k == "stage_bridge":
        return True
    return False


# ------------------------------------------------------------------------------------------------ main
def classify(b2, nb, off):
    if b2 and nb:
        return "redundant"
    if b2 and not nb:
        return "helped" if off else "hurt"
    if off and not b2 and not nb:
        return "ignored"
    return "other"


def other_sub(b2, nb, off):
    if not b2 and nb:
        return "nobrief_only_off" if off else "nobrief_only_notoff"
    if not b2 and not nb and not off:
        return "none_follow"
    return None


def main():
    from n2s.studio.arrangecheck import findings as ac_findings
    from n2s.studio.brief import brief as brief_v1
    from n2s.studio.brief import brief_data, conventions
    from n2s.studio.brief2 import brief as brief_v2
    from n2s.studio.briefclaims import Geo
    from n2s.studio.tools import load_prior

    conv = conventions()
    prior = load_prior(PRIOR)
    man = {r["id"]: r for r in json.loads((ROOT / "data/r7_bench/manifest.json").read_text())["pairs"]}
    pairs = json.loads((ROOT / "data/r7_bench/DEV_SUBSETS.json").read_text())["dev_probe30"]
    recs = {k: load(RUN / f"{a}.jsonl") for k, a in ARMS.items()}
    rows, per_pair, checks = [], {}, {"brief2_equal": 0, "briefv1_equal": 0, "nobrief_has_brief": 0,
                                      "final_eq_scored": Counter(), "hidden": 0, "unanswerable": Counter(),
                                      "functions": []}
    for pid in pairs:
        s = session_of(pid)
        data = brief_data(s)
        b2 = brief_v2(s, conv=conv)
        sv = saved_brief((RUN / "draft_only" / pid / "draft_request.txt").read_text())
        checks["brief2_equal"] += sv is not None and sv.strip() == b2.strip()
        sv1 = saved_brief((RUN / "draft_only-briefv1" / pid / "draft_request.txt").read_text())
        checks["briefv1_equal"] += sv1 is not None and sv1.strip() == brief_v1(s).strip()
        checks["nobrief_has_brief"] += saved_brief((RUN / "draft_only-nobrief" / pid / "draft_request.txt")
                                                   .read_text()) is not None
        cls, hidden, funcs = v2_claims(s, data, conv)
        checks["hidden"] += hidden
        for f in funcs:
            checks["functions"].append({"pair": pid, **f, "type": man[pid]["type"],
                                        "type_ok": man[pid]["type"] in f["types"]})
        D = {"official": official(pid)}
        for k, a in ARMS.items():
            D[k], same = scored(a, pid, recs[k][pid])
            checks["final_eq_scored"][(k, same)] += 1
        G = {k: Geo(d) for k, d in D.items()}
        pred = prior.predict_pairs(s.circuit, s.st)
        AC = {k: ac_findings(D[k], s.circuit, st=s.st, conv=conv, mode="draft", pred=pred, rationale=False)
              for k in ("brief2", "nobrief", "briefv1", "official")}
        per_pair[pid] = {"dfx": {k: recs[k][pid]["df_named"]["DF_X"] for k in ARMS},
                         "ac_summary": {k: v["summary"] for k, v in AC.items()},
                         "n_claims": 0}
        for cl, meta in cls:
            res = {k: test(cl, G[k], D[k]) for k in D}
            if any(v is None for v in res.values()):
                checks["unanswerable"][cl["kind"]] += 1
                continue
            fol = {k: v[0] for k, v in res.items()}
            cat = classify(fol["brief2"], fol["nobrief"], fol["official"])
            row = {"pair": pid, "kind": cl["kind"], "qual": cl.get("qual"), **meta,
                   "what": {k: v for k, v in cl.items() if k not in ("kind", "qual", "fwd")},
                   **{f"f_{k}": v for k, v in fol.items()}, "cat": cat,
                   "sub": other_sub(fol["brief2"], fol["nobrief"], fol["official"]),
                   "tier": man[pid]["complexity"], "type": man[pid]["type"]}
            anchors = anchor_pairs(cl)
            for k in ("brief2", "nobrief", "briefv1"):
                fs = AC[k]["findings"]
                touch = [f for f in fs if f["code"] in ("mirror_same_side", "prior_conflict")
                         and frozenset(f["devices"][:2]) in anchors]
                al = [f for f in touch if not fol[k] and aligned(cl, f, res[k][1], G[k])]
                row[f"ac_touch_{k}"] = len(touch)
                row[f"ac_aligned_{k}"] = len(al)
                row[f"ac_codes_{k}"] = sorted({f["code"] for f in al})
            rows.append(row)
            per_pair[pid]["n_claims"] += 1
    (OUT / "claims_rows.json").write_text(json.dumps({"rows": rows, "per_pair": per_pair,
                                                       "checks": {**checks, "final_eq_scored": {
                                                           f"{a}|{b}": v for (a, b), v in
                                                           checks["final_eq_scored"].items()},
                                                           "unanswerable": dict(checks["unanswerable"])}},
                                                      indent=1, default=str))
    print("saved", len(rows), "rows")


if __name__ == "__main__":
    main()
