"""R5 (LLM_SPEC): what the draft is shown. Offline, no model calls.

Part 1 (knobs): the live knob ablations of the draft (draft_only and draft_only-<knob> on dev_probe30, code b0577d19,
one live draft per pair and arm; draft_only replays the pilot's draft) re-scored under DF-X version 2
(scripts/r7/rescore_dfx.py --src <main checkout>/runs/r7 --out runs/r5_dfx2), paired against draft_only under both
versions: mean difference, paired bootstrap 95% CI (analyze7.boot_ci: 2000 resamples, seed 0), wins / ties / losses
(|d| > 1e-9), Wilcoxon p, per tier / type / source, and the term differences.

Part 2 (brief): why the brief hurt.
  - lengths: the saved draft requests (<main>/runs/r7/dev/<arm>/<pair>/draft_request.txt) split into sections; the
    brief's own sections rebuilt with n2s.studio.brief.brief (identical to the saved text, checked per pair);
  - claims on the drafts: every statement of the brief that implies something about the drawing
    (n2s.studio.briefclaims) checked on the official drawing and on each arm's scored drawing; per pair the
    statements the brief draft followed where the official drawing does not and the nobrief draft does not
    ("implicated"), and the reverse ("helped");
  - per-claim precision dev-wide: the brief_<kind>_<test> rates of learned_conventions.json (dev official drawings,
    hold-out families excluded, scripts/r7/learn_conventions.py).

Writes --out (JSON) and prints a short summary. Usage:
  python scripts/r7/analyze_r5.py --main /home/user/Netlist2Schematic --root runs/r5_dfx2 --out results/r7/r5_brief.json
"""
from __future__ import annotations

import argparse
import json
import os
import statistics as S
import sys
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from analyze7 import boot_ci, wilcoxon_p  # noqa: E402

BENCH = ROOT / "data/external/r7_bench"
EPS = 1e-9
TERMS = ["tau_x_abs", "tau_y_pos", "row_ari", "col_ari", "orient_inv", "pair_recall", "port_side", "label_f1"]
KNOB_ARMS = ["draft_only-noprior", "draft_only-noex", "draft_only-nobrief", "draft_only-norules", "llm_direct"]
TIERS = ("simple", "medium", "complex")


def manifest() -> dict:
    return {r["id"]: r for r in json.loads((ROOT / "data/r7_bench/manifest.json").read_text())["pairs"]}


def probe() -> list:
    return json.loads((ROOT / "data/r7_bench/DEV_SUBSETS.json").read_text())["dev_probe30"]


def load(path: Path) -> dict:
    rows = {}
    if path.exists():
        for line in path.read_text().splitlines():
            if line.strip():
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:          # a record being written by a live run
                    continue
                rows[r["pair"]] = r
    return rows


def score(r: dict, version: int):
    d = (r or {}).get("df_named") or {}
    if version == 1:
        return d.get("DF_X_v1", d.get("DF_X")) if "DF_X_v1" in d else d.get("DF_X")
    return d.get("DF_X")


def term(r: dict, t: str, version: int):
    d = (r or {}).get("df_named") or {}
    if version == 1 and isinstance(d.get("v1"), dict):
        d = d["v1"]
    return d.get(t)


def paired(base: dict, arm: dict, pairs: list, version: int) -> dict:
    ds = [(score(arm[p], version) or 0.0) - (score(base[p], version) or 0.0) for p in pairs]
    lo, hi = boot_ci(ds)
    return {"n": len(ds), "mean_base": S.fmean(score(base[p], version) or 0.0 for p in pairs) if pairs else None,
            "mean_arm": S.fmean(score(arm[p], version) or 0.0 for p in pairs) if pairs else None,
            "diff": S.fmean(ds) if ds else None, "ci": [lo, hi],
            "w": sum(d > EPS for d in ds), "t": sum(abs(d) <= EPS for d in ds), "l": sum(d < -EPS for d in ds),
            "wilcoxon_p": wilcoxon_p(ds)}


def knobs(root: Path, man: dict, pairs: list) -> dict:
    """Part 1: every knob arm against draft_only, both DF-X versions, overall and per tier / type / source."""
    base = load(root / "dev/draft_only.jsonl")
    out: dict = {"arms": {}, "n_records": {}}
    for arm in KNOB_ARMS:
        rows = load(root / f"dev/{arm}.jsonl")
        out["n_records"][arm] = len(rows)
        common = [p for p in pairs if p in rows and p in base and not rows[p].get("infra_error")]
        ent: dict = {"pairs": len(common)}
        for v in (2, 1):
            e = {"all": paired(base, rows, common, v)}
            for key in ("complexity", "type", "source"):
                g = defaultdict(list)
                for p in common:
                    g[man[p].get(key)].append(p)
                e[key] = {k: paired(base, rows, ps, v) for k, ps in sorted(g.items())}
            e["terms"] = {t: {"base": _mean(term(base[p], t, v) for p in common),
                              "arm": _mean(term(rows[p], t, v) for p in common)} for t in TERMS}
            for x in ("crossings", "bends"):
                e["terms"][x] = {"base": _mean((base[p].get("df_named") or {}).get(f"{x}_cand") for p in common),
                                 "arm": _mean((rows[p].get("df_named") or {}).get(f"{x}_cand") for p in common)}
            ent[f"v{v}"] = e
        ent["per_pair_v2"] = {p: (score(rows[p], 2) or 0.0) - (score(base[p], 2) or 0.0) for p in common}
        out["arms"][arm] = ent
    return out


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return S.fmean(xs) if xs else None


# ============================================================================ part 2: the brief
def session_of(pid: str):
    from n2s.bench7 import load_design
    from n2s.recognize import recognize
    deck = (BENCH / pid / "input.sp").read_text()
    c = load_design(deck, pid, flatten=False)
    return SimpleNamespace(circuit=c, st=recognize(c), deck_text=deck, name=pid)


def official(pid: str):
    from n2s.drawcheck import resolve_nets
    from n2s.drawing import Drawing
    return resolve_nets(Drawing.from_json((BENCH / pid / "reference.json").read_text()))[0]


def scored_drawing(run_root: Path, arm: str, pid: str, rec: dict):
    from n2s.drawing import Drawing
    k = rec.get("scored_version")
    dirs = [run_root / arm / pid / "final", run_root / arm / pid / f"v{k}"]
    if arm == "llm_direct":
        dirs.reverse()
    for d in dirs:
        if (d / "drawing.json").exists():
            return Drawing.from_json((d / "drawing.json").read_text())
    return None


def request_sections(text: str) -> dict:
    """Character counts of the user message of a saved draft request (draft_request.txt) by section."""
    u = text.split("===== user =====\n\n", 1)[1]
    pos: dict = {}
    for k, m in (("rules", "House rules:\n"), ("note", "# Engineering context"), ("brief", "# Analysis brief\n"),
                 ("hints", "# Hints: "), ("exemplars", "# Exemplars\n"),
                 ("exemplars", "# Arrangement of a similar official drawing"), ("end", "Write the schematic.")):
        i = u.find(m)
        if i >= 0 and k not in pos:
            pos[k] = i
    order = sorted(pos.items(), key=lambda t: t[1])
    out = {"total": len(u), "netlist_symbols_format": order[0][1] if order else len(u)}
    for (k, a), (_k2, b) in zip(order, order[1:]):
        out[k] = b - a
    return out


def brief_sections(text: str) -> dict:
    """Character counts of a version-1 brief by part."""
    sec = defaultdict(int)
    cur = "header"
    for line in text.splitlines():
        if line.startswith("## Facts"):
            cur = "facts"
        elif line.startswith("## Structures"):
            cur = "structures"
        elif line.startswith("## Paths"):
            cur = "paths"
        elif line.startswith("## Hypotheses"):
            cur = "hypotheses"
        n = len(line) + 1
        if cur == "facts":
            sec["devices" if line.startswith(("devices", "  ")) else
                "high_fanout" if line.startswith("high fan-out") else "facts_other"] += n
        elif cur == "paths":
            sec["branches" if line.startswith("branch:") else "levels" if line.startswith("stack levels") else
                "signal_feedback"] += n
        else:
            sec[cur] += n
    return dict(sec)


def brief_lengths(main_runs: Path, man: dict, pairs: list) -> dict:
    """Prompt lengths per tier (saved draft_only requests) and the brief's parts; the rebuilt brief equals the
    saved one (count of pairs where it does)."""
    from n2s.studio.brief import brief
    rows, same = [], 0
    for p in pairs:
        f = main_runs / "draft_only" / p / "draft_request.txt"
        if not f.exists():
            continue
        txt = f.read_text()
        sec = request_sections(txt)
        b = brief(session_of(p))
        saved = txt.split("# Analysis brief\n", 1)[1].split("\n\n", 1)[1]
        saved = saved[:min(i for i in (saved.find("\n\n# Hints:"), saved.find("\n\n# Exemplars"),
                                       saved.find("\n\nWrite the schematic.")) if i >= 0)]
        same += saved.strip() == b.strip()
        rows.append({"pair": p, "tier": man[p]["complexity"], "n_dev": man[p]["n_dev"], "request": sec,
                     "brief_chars": len(b), "brief_parts": brief_sections(b)})
    out = {"rebuilt_equal_saved": same, "n": len(rows), "per_pair": rows, "by_tier": {}}
    for t in TIERS:
        R = [r for r in rows if r["tier"] == t]
        if not R:
            continue
        parts = sorted({k for r in R for k in r["brief_parts"]})
        out["by_tier"][t] = {
            "n": len(R), "n_dev_median": S.median(r["n_dev"] for r in R),
            "request_chars": S.fmean(r["request"]["total"] for r in R),
            "brief_section_chars": S.fmean(r["request"].get("brief", 0) for r in R),
            "brief_share": S.fmean(r["request"].get("brief", 0) / r["request"]["total"] for r in R),
            "hints_chars": S.fmean(r["request"].get("hints", 0) for r in R),
            "exemplars_chars": S.fmean(r["request"].get("exemplars", 0) for r in R),
            "rules_chars": S.fmean(r["request"].get("rules", 0) for r in R),
            "brief_parts": {k: S.fmean(r["brief_parts"].get(k, 0) for r in R) for k in parts}}
    return out


def drafts_claims(main_runs: Path, root: Path, man: dict, pairs: list, arms: list) -> dict:
    """Claims of the version-1 brief checked on the official drawing and on each arm's scored drawing."""
    from n2s.studio.brief import brief_data
    from n2s.studio.briefclaims import KIND_TESTS, Geo, check, claims, counts
    recs = {a: load(root / f"dev/{a}.jsonl") for a in arms}
    rows = []
    for p in pairs:
        s = session_of(p)
        data = brief_data(s)
        G = {"official": Geo(official(p))}
        for a in arms:
            if p in recs[a]:
                d = scored_drawing(main_runs, a, p, recs[a][p])
                if d is not None:
                    G[a] = Geo(d)
        for cl in claims(data, s.circuit):
            test = KIND_TESTS[cl["kind"]][0]
            res = {a: check(cl, g, circuit_type=man[p]["type"]).get(test) for a, g in G.items()}
            res = {a: counts(v) for a, v in res.items() if v is not None}
            if "official" not in res:
                continue
            what = {k: v for k, v in cl.items() if k in ("a", "b", "t", "ref", "lo", "up", "net", "dev", "d", "n",
                                                       "p", "dir", "outs", "pair", "users", "text")}
            rows.append({"pair": p, "kind": cl["kind"], "qual": cl["qual"], "test": test, "what": what, **{
                a: list(v) for a, v in res.items()}})
    return {"arms": arms, "rows": rows}


def rate_of(rows: list, arm: str, kinds=None) -> dict:
    out = {}
    for k in sorted({r["kind"] for r in rows}) if kinds is None else kinds:
        R = [r for r in rows if r["kind"] == k and arm in r]
        kk = sum(r[arm][0] for r in R)
        nn = sum(r[arm][1] for r in R)
        out[k] = {"k": kk, "n": nn, "rate": kk / nn if nn else None}
    return out


def implicated(rows: list, dd: dict, a: str = "draft_only", b: str = "draft_only-nobrief", margin: float = 0.05):
    """Per pair with a non-zero difference (dd: b - a): the statements draft a followed more than draft b where the
    official drawing follows them less ('away'), and where it follows them as much ('helped'); and the reverse."""
    out = {}
    for p, d in dd.items():
        if abs(d) <= EPS:
            continue
        ent = {"d": d, "brief_away": [], "brief_helped": [], "nobrief_away": [], "nobrief_helped": []}
        for r in rows:
            if r["pair"] != p or a not in r or b not in r:
                continue
            o = r["official"][0] / r["official"][1]
            x = r[a][0] / r[a][1]
            y = r[b][0] / r[b][1]
            item = {"kind": r["kind"], "qual": r["qual"], "what": r["what"], "official": round(o, 3),
                    "brief": round(x, 3), "nobrief": round(y, 3), "n": r["official"][1]}
            if x - y > margin:
                ent["brief_away" if o < x - margin else "brief_helped"].append(item)
            elif y - x > margin:
                ent["nobrief_away" if o < y - margin else "nobrief_helped"].append(item)
        out[p] = ent
    agg = defaultdict(lambda: defaultdict(int))
    for p, e in out.items():
        grp = "win" if e["d"] > 0 else "loss"
        for key in ("brief_away", "brief_helped", "nobrief_away", "nobrief_helped"):
            for k in sorted({i["kind"] for i in e[key]}):
                agg[k][f"{key}_{grp}"] += 1
    return {"pairs": out, "by_kind": {k: dict(v) for k, v in sorted(agg.items())}}


def levels_vs_rows(rows: list, root: Path, a: str = "draft_only", b: str = "draft_only-nobrief") -> dict:
    """Per pair: how much more the brief draft put same-level devices in one row than the nobrief draft (the
    'levels' claim), against the row_ari and DF-X differences (Spearman)."""
    from scipy.stats import spearmanr
    A, Bn = load(root / f"dev/{a}.jsonl"), load(root / f"dev/{b}.jsonl")
    xs, dr, dd, per = [], [], [], {}
    for r in rows:
        if r["kind"] != "levels" or a not in r or b not in r:
            continue
        p = r["pair"]
        x = r[a][0] / r[a][1] - r[b][0] / r[b][1]
        y = (term(Bn[p], "row_ari", 2) or 0.0) - (term(A[p], "row_ari", 2) or 0.0)
        z = (score(Bn[p], 2) or 0.0) - (score(A[p], 2) or 0.0)
        xs.append(x), dr.append(y), dd.append(z)
        per[p] = {"pull": round(x, 3), "d_row_ari": round(y, 3), "d_dfx": round(z, 3),
                  "official": round(r["official"][0] / r["official"][1], 3)}
    s1, s2 = spearmanr(xs, dr), spearmanr(xs, dd)
    return {"n": len(xs), "spearman_row_ari": [float(s1.statistic), float(s1.pvalue)],
            "spearman_dfx": [float(s2.statistic), float(s2.pvalue)], "per_pair": per}


# ============================================================================ part 3: the redesigned brief
DROPPED_V2 = ("levels", "levels_order", "branch", "high_fanout", "bias_line", "port_dir")


def claim_rate(cl: dict, conv: dict):
    """Dev rate of the drawing a claim implies (its qualifier's rate when it has enough cases, else the pooled)."""
    from n2s.studio.brief2 import _rate
    from n2s.studio.briefclaims import KIND_TESTS
    key = f"brief_{cl['kind']}_{KIND_TESTS[cl['kind']][0]}"
    q = cl.get("qual")
    r = _rate(conv, key, None if q in (None, "-") else q)
    return r[0] if r else None


def v2_status(cl: dict, conv: dict) -> str:
    """What the version-2 brief does with a version-1 statement: 'gone', 'fact' (said as a fact with its rate) or
    'rate' (kept, its drawing rate stated)."""
    from n2s.studio.brief2 import FUNCTION_KEY, FUNCTION_MIN_PRECISION, _rate
    k = cl["kind"]
    if k in DROPPED_V2:
        return "gone"
    if k == "function":
        r = _rate(conv, FUNCTION_KEY, cl["qual"])
        return "rate" if r and r[0] >= FUNCTION_MIN_PRECISION else "gone"
    if k == "rail_like":
        return "fact"
    return "rate"


def brief_v2_report(main_runs: Path, man: dict, pairs: list, implicated_pairs: dict) -> dict:
    """Lengths (brief, request with the brief replaced) and statements before / after per pair and tier; what
    happened to each implicated statement of the knob diagnosis."""
    from n2s.studio.brief import brief as brief_v1
    from n2s.studio.brief import brief_data, conventions
    from n2s.studio.brief2 import brief as brief_v2
    from n2s.studio.briefclaims import claims
    conv = conventions()
    rows = []
    for p in pairs:
        s = session_of(p)
        b1, b2 = brief_v1(s), brief_v2(s, conv=conv)
        f = main_runs / "draft_only" / p / "draft_request.txt"
        req = f.read_text().split("===== user =====\n\n", 1)[1] if f.exists() else ""
        req2 = req.replace(b1, b2, 1) if b1 in req else None
        cl = claims(brief_data(s), s.circuit)
        st = []
        for c in cl:
            r = claim_rate(c, conv)
            st.append({"kind": c["kind"], "qual": c["qual"], "rate": r, "v2": v2_status(c, conv)})
        rows.append({"pair": p, "tier": man[p]["complexity"], "brief_v1": len(b1), "brief_v2": len(b2),
                     "request_v1": len(req), "request_v2": len(req2) if req2 is not None else None,
                     "statements": st})
    by_tier = {}
    for t in TIERS:
        R = [r for r in rows if r["tier"] == t]
        st1 = [x for r in R for x in r["statements"]]
        st2 = [x for x in st1 if x["v2"] != "gone"]
        low = lambda xs: [x for x in xs if x["rate"] is not None and x["rate"] < 0.70]
        by_tier[t] = {
            "n": len(R), "brief_v1": S.fmean(r["brief_v1"] for r in R), "brief_v2": S.fmean(r["brief_v2"] for r in R),
            "request_v1": S.fmean(r["request_v1"] for r in R),
            "request_v2": S.fmean(r["request_v2"] for r in R if r["request_v2"] is not None),
            "statements_v1": len(st1) / len(R), "statements_v2": len(st2) / len(R),
            "below70_v1": len(low(st1)) / len(R), "below70_v2_unrated": 0.0,
            "below70_v2_with_rate": len(low([x for x in st2 if x["v2"] in ("rate", "fact")])) / len(R),
            "mean_rate_v1": _mean(x["rate"] for x in st1), "mean_rate_v2": _mean(x["rate"] for x in st2)}
    kinds = defaultdict(lambda: {"n_v1": 0, "n_v2": 0, "rates": []})
    for r in rows:
        for x in r["statements"]:
            kinds[x["kind"]]["n_v1"] += 1
            kinds[x["kind"]]["n_v2"] += x["v2"] != "gone"
            if x["rate"] is not None:
                kinds[x["kind"]]["rates"].append(x["rate"])
    per_kind = {k: {"n_v1": v["n_v1"], "n_v2": v["n_v2"], "mean_rate": _mean(v["rates"])} for k, v in kinds.items()}
    from n2s.studio.brief2 import FUNCTION_MIN_PRECISION  # noqa: F401 - the threshold is part of the status rule
    imp = {}
    for p, e in implicated_pairs.items():
        items = []
        for key in ("brief_away", "brief_helped"):
            for i in e[key]:
                c = {"kind": i["kind"], "qual": i["qual"]}
                # the rate the version-2 text states: cascodes by their node only (brief2.STATEMENTS)
                said = {**c, "qual": c["qual"].split("|")[-1]} if c["kind"] == "cascode" else \
                    {**c, "qual": "-"} if c["kind"] in ("signal_path", "feedback", "rail_like") else c
                items.append({"list": key, "kind": i["kind"], "qual": i["qual"], "what": i["what"],
                              "v2": v2_status(c, conv), "rate": claim_rate(said, conv)})
        imp[p] = {"d": e["d"], "items": items}
    return {"per_pair": rows, "by_tier": by_tier, "per_kind": per_kind, "implicated": imp}


# ============================================================================ part 4: the prior hints
PRIOR = ROOT / "models/r7/layout_prior_devholdout.pkl"
MAIN_RUNS = Path("/home/user/Netlist2Schematic/runs/r7/dev")      # the saved proposals of the knob runs (read only)
REL_CLASS = {"left_of": ("x", 0), "same_col": ("x", 1), "right_of": ("x", 2),
             "above": ("y", 0), "same_row": ("y", 1), "below": ("y", 2)}


def hint_checks(prop: dict, ref, circuit) -> list:
    """Every decision of a proposal checked against the official drawing: relations as the prior reads drawings
    (n2s.prior.reference_slots / rel_labels; literal, and mirror-free for x as arrangecheck.prior_conflicts),
    orientation (gate side), label nets (drawn by labels), port sides (the port's side on the device extent)."""
    from n2s.drawing import label_nets, orientation_descriptor
    from n2s.prior import reference_slots, rel_labels
    from n2s.studio.briefclaims import Geo
    names = [d.name for d in circuit.devices]
    pos = reference_slots(ref, names)
    D = [d for d in prop.get("decisions") or [] if isinstance(d, dict)]
    rels = []
    for d in D:
        a = d.get("args") or []
        if d.get("kind") == "relation" and len(a) == 3 and a[0] in pos and a[2] in pos and a[1] in REL_CLASS:
            rels.append((d, rel_labels(pos[a[0]], pos[a[2]])))
    agree = sum(1 for d, (xc, _yc) in rels if REL_CLASS[d["args"][1]][0] == "x" and REL_CLASS[d["args"][1]][1] == xc)
    flip = {0: 2, 1: 1, 2: 0}
    mir = sum(1 for d, (xc, _yc) in rels if REL_CLASS[d["args"][1]][0] == "x" and
              REL_CLASS[d["args"][1]][1] == flip[xc])
    mirrored = mir > agree
    out = []
    lab = label_nets(ref)
    g = Geo(ref)
    for d, (xc, yc) in rels:
        axis, want = REL_CLASS[d["args"][1]]
        got = xc if axis == "x" else yc
        ok = want == got
        ok_mf = ok if axis == "y" else (want == (flip[xc] if mirrored else xc))
        out.append({"kind": "relation", "axis": axis, "p": float(d.get("confidence") or 0), "ok": ok, "ok_mf": ok_mf,
                    "id": d.get("id")})
    for d in D:
        a = [str(x) for x in d.get("args") or []]
        k = d.get("kind")
        if k == "orient" and len(a) >= 2 and a[0] in ref.devices:
            gs = orientation_descriptor(ref.devices[a[0]]).get("gate")
            if gs in ("L", "R"):
                out.append({"kind": "orient", "p": float(d.get("confidence") or 0), "ok": gs == a[1],
                            "ok_mf": gs == ({"L": "R", "R": "L"}[a[1]] if mirrored else a[1]), "id": d.get("id")})
        elif k == "label" and a:
            out.append({"kind": "label", "p": float(d.get("confidence") or 0), "ok": a[0] in lab, "ok_mf": a[0] in lab,
                        "id": d.get("id")})
        elif k == "port_side" and len(a) == 2 and g.side.get(a[0]):
            sides = g.side[a[0]]
            mf = {"L": "R", "R": "L"}.get(a[1], a[1]) if mirrored else a[1]
            out.append({"kind": "port_side", "p": float(d.get("confidence") or 0), "ok": a[1] in sides,
                        "ok_mf": mf in sides, "id": d.get("id")})
    return out


def _shown_ids(prop: dict, version: int) -> set:
    """Decision ids the draft request shows (version 1: drivers.draft_hints; 2: drivers.confident_hints)."""
    from n2s.studio.drivers import HINT_LINES, HINT_MIN_CONF
    D = [d for d in prop.get("decisions") or [] if isinstance(d, dict)]
    conf = lambda d: float(d.get("confidence") or 0.0)
    if version == 2:
        rels = sorted((d for d in D if d.get("kind") == "relation" and conf(d) >= HINT_MIN_CONF and
                       len(d.get("args") or []) == 3), key=lambda d: -conf(d))
        return {d.get("id") for d in rels[:HINT_LINES]}
    order = {"orient": 0, "label": 1, "port_side": 2}
    rest = sorted((d for d in D if d.get("kind") != "relation"), key=lambda d: (order.get(d.get("kind"), 9), -conf(d)))
    rels = sorted((d for d in D if d.get("kind") == "relation"), key=lambda d: -conf(d))
    return {d.get("id") for d in (rest + rels)[:HINT_LINES]}


def hints_report(man: dict, pairs: list, label: str) -> dict:
    """The hold-out prior's proposal on each pair (no model call), the hints of both versions, and how often each
    shown hint matches the official drawing (the pairs are in the hold-out families: the prior never saw them)."""
    from n2s.studio.brief import propose
    from n2s.studio.tools import load_prior
    prior = load_prior(PRIOR)
    rows = []
    for p in pairs:
        s = session_of(p)
        prop = propose(s, prior)
        chk = {c["id"]: c for c in hint_checks(prop, official(p), s.circuit)}
        v1, v2 = _shown_ids(prop, 1), _shown_ids(prop, 2)
        from n2s.studio.drivers import confident_hints, draft_hints
        saved = MAIN_RUNS / "draft_only" / p / "proposal.json"
        same = None
        if saved.exists():
            sd = json.loads(saved.read_text()).get("decisions")
            same = [(d["kind"], d["args"], d["confidence"]) for d in sd] == \
                [(d["kind"], [str(x) if not isinstance(x, (str, bool)) else x for x in d["args"]], d["confidence"])
                 for d in json.loads(json.dumps(prop["decisions"], default=str))]
        rows.append({"pair": p, "tier": man[p]["complexity"], "n_decisions": len(prop.get("decisions") or []),
                     "chars_v1": len(draft_hints(prop)), "chars_v2": len(confident_hints(prop)),
                     "same_as_saved": same,
                     "v1": [chk[i] for i in v1 if i in chk], "v2": [chk[i] for i in v2 if i in chk],
                     "n_v1": len(v1), "n_v2": len(v2),
                     "all_rel": [c for c in chk.values() if c["kind"] == "relation"]})

    def prec(items, key="ok"):
        return {"n": len(items), "rate": (sum(c[key] for c in items) / len(items)) if items else None}

    def summary(R):
        out = {"pairs": len(R), "lines_v1": sum(r["n_v1"] for r in R), "lines_v2": sum(r["n_v2"] for r in R),
               "chars_v1": S.fmean(r["chars_v1"] for r in R), "chars_v2": S.fmean(r["chars_v2"] for r in R),
               "no_hints_v2": sum(r["n_v2"] == 0 for r in R),
               "same_as_saved": [sum(r["same_as_saved"] is True for r in R),
                                 sum(r["same_as_saved"] is not None for r in R)]}
        out["kept_share"] = out["lines_v2"] / out["lines_v1"] if out["lines_v1"] else None
        for ver in ("v1", "v2"):
            items = [c for r in R for c in r[ver]]
            out[ver] = {"all": prec(items), "all_mirror_free": prec(items, "ok_mf")}
            for k in ("relation", "orient", "label", "port_side"):
                it = [c for c in items if c["kind"] == k]
                out[ver][k] = prec(it)
                out[ver][k + "_mirror_free"] = prec(it, "ok_mf")
            for ax in ("x", "y"):
                it = [c for c in items if c["kind"] == "relation" and c["axis"] == ax]
                out[ver][f"relation_{ax}"] = prec(it)
                out[ver][f"relation_{ax}_mirror_free"] = prec(it, "ok_mf")
        bins = {}
        for lo, hi in ((0.0, 0.7), (0.7, 0.8), (0.8, 0.85), (0.85, 0.9), (0.9, 0.95), (0.95, 1.01)):
            it = [c for r in R for c in r["all_rel"] if lo <= c["p"] < hi]
            bins[f"{lo:.2f}-{min(hi, 1.0):.2f}"] = {**prec(it), "mirror_free": prec(it, "ok_mf")["rate"]}
        out["relation_bins"] = bins
        return out
    res = {"set": label, "all": summary(rows), "by_tier": {t: summary([r for r in rows if r["tier"] == t])
                                                         for t in TIERS if any(r["tier"] == t for r in rows)}}
    return res


# ============================================================================ part 5: exemplars, whole request
BRIEF_PREFIX = ("Evidence: analysis of the netlist (facts first, then recognised structures with their confidence, "
                "then hypotheses); not a check of any drawing.\n\n")          # tools.Workbench._t_brief
EX_PREFIX = ("Evidence: official dev drawings of the closest topologies (device names differ from this circuit); how "
             "designers drew similar circuits, not a rule.\n\n")              # tools.Workbench._t_exemplars


def build_request(s, version: int, prior) -> tuple[str, dict]:
    """The draft_only request of a session as run_draft builds it, every section at version 1 (b0577d19) or at the
    R5 defaults (brief2, confident_hints, exemplar_section), without a Workbench or a model call. The symbol table is
    run_draft's, symbol_table(s.circuit) (r7-kblocks: role blocks and the coupling note for decks with sub-circuit
    instances or K cards; the same text as before for every other deck)."""
    from n2s.baselines.llm_direct7 import XSCHEM_FORMAT, instance_attributes, symbol_table
    from n2s.studio import brief as B
    from n2s.studio.brief2 import brief as brief_v2
    from n2s.studio.drivers import DRAFT_EXEMPLARS, EX_MIN_SIM, confident_hints, draft_hints, exemplar_section
    from n2s.studio.prompts import draft_request
    brief = BRIEF_PREFIX + (B.brief(s) if version == 1 else brief_v2(s))
    prop = B.propose(s, prior)
    hints = draft_hints(prop) if version == 1 else confident_hints(prop)
    info: dict = {}
    if version == 1:
        ex = B.exemplars(s, DRAFT_EXEMPLARS)
        ex_text = EX_PREFIX + "\n\n".join(e["text"] for e in ex)
        info["grid_devices"] = sum(min(len(e["grid"]), 30) for e in ex[:1])
    else:
        ex = B.exemplars(s, DRAFT_EXEMPLARS, min_sim=EX_MIN_SIM)
        ex_text, tr = exemplar_section(s, ex)
        info["transfer"] = tr
        info["grid_devices"] = (tr or {}).get("matched", 0) if (tr or {}).get("shown") else \
            sum(min(len(e["grid"]), 30) for e in ex[:1])
    info["n_exemplars"] = len(ex)
    info["top"] = (ex[0]["id"], ex[0]["sim"], len(ex[0]["grid"])) if ex else None
    user, sections = draft_request(s.deck_text, symbol_table(s.circuit), instance_attributes(s.circuit),
                                   XSCHEM_FORMAT, rules=B.house_rules(), brief=brief, hints=hints, exemplars=ex_text,
                                   hints_version=version, exemplars_version=version)
    info["sections"] = sections
    return user, info


def requests_report(man: dict, pairs: list, label: str, check_saved: bool = False) -> dict:
    """Whole-request lengths and the exemplar section per pair at version 1 and at the R5 defaults."""
    from n2s.studio.tools import load_prior
    prior = load_prior(PRIOR)
    rows, same = [], 0
    for p in pairs:
        s = session_of(p)
        u1, i1 = build_request(s, 1, prior)
        u2, i2 = build_request(s, 2, prior)
        if check_saved:
            # the saved requests predate r7-kblocks: compare with the symbol table they carried (symbol_table() without
            # a circuit; it differs only for decks with sub-circuit instances or K cards)
            from n2s.baselines.llm_direct7 import symbol_table
            u1_saved = u1.replace(symbol_table(s.circuit), symbol_table(), 1)
            f = MAIN_RUNS / "draft_only" / p / "draft_request.txt"
            same += f.exists() and f.read_text().split("===== user =====\n\n", 1)[1] == u1_saved
        sec1, sec2 = request_sections("x===== user =====\n\n" + u1), request_sections("x===== user =====\n\n" + u2)
        rows.append({"pair": p, "tier": man[p]["complexity"], "n_dev": man[p]["n_dev"], "v1": sec1, "v2": sec2,
                     "ex_v1": i1, "ex_v2": i2})
    out = {"set": label, "n": len(rows), "rebuilt_v1_equal_saved": same if check_saved else None, "by_tier": {}}
    for t in TIERS:
        R = [r for r in rows if r["tier"] == t]
        if not R:
            continue
        g = lambda v, k: S.fmean(r[v].get(k, 0) for r in R)
        out["by_tier"][t] = {
            "n": len(R), "request_v1": g("v1", "total"), "request_v2": g("v2", "total"),
            **{f"{k}_{v}": g(v, k) for k in ("brief", "hints", "exemplars", "rules", "note") for v in ("v1", "v2")},
            "close_exemplar": sum(r["ex_v2"]["n_exemplars"] > 0 for r in R),
            "transfer_shown": sum(bool((r["ex_v2"].get("transfer") or {}).get("shown")) for r in R),
            "over_30_devices": sum(r["n_dev"] > 30 for r in R),
            "top_grid_devices_v1": S.fmean(r["ex_v1"]["grid_devices"] for r in R),
            "top_grid_devices_v2": S.fmean(r["ex_v2"]["grid_devices"] for r in R)}
    tr = [r["ex_v2"]["transfer"] for r in rows if r["ex_v2"].get("transfer")]
    out["transfer"] = {"pairs": len(tr), "shown": sum(bool(x.get("shown")) for x in tr),
                       "coverage_mean": _mean(x.get("coverage") for x in tr),
                       "truncated_v1": sum(1 for r in rows if r["ex_v1"]["top"] and r["ex_v1"]["top"][2] > 30
                                           and r["ex_v1"]["top"][1] >= 0.6)}
    out["per_pair"] = [{k: r[k] for k in ("pair", "tier", "n_dev")} | {"total_v1": r["v1"]["total"],
                       "total_v2": r["v2"]["total"], "top_v1": r["ex_v1"]["top"], "transfer": r["ex_v2"].get("transfer")}
                       for r in rows]
    return out


def devwide_rates(conv: dict) -> dict:
    return {k: {kk: v[kk] for kk in ("k", "n", "rate")} for k, v in sorted((conv.get("rates") or {}).items())
            if k.startswith("brief_")}


def _print_knobs(res: dict) -> None:
    for arm, e in res["knobs"]["arms"].items():
        for v in ("v2", "v1"):
            x = e[v]["all"]
            if not x["n"]:
                print(f"{arm:22s} {v} no records")
                continue
            print(f"{arm:22s} {v} n={x['n']} diff {x['diff']:+.4f} [{x['ci'][0]:+.4f}, {x['ci'][1]:+.4f}] "
                  f"{x['w']}/{x['t']}/{x['l']} p={x['wilcoxon_p']}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--main", default="/home/user/Netlist2Schematic", help="checkout whose runs/r7 holds the live "
                                                                          "knob runs (read only)")
    ap.add_argument("--root", default=str(ROOT / "runs/r5_dfx2"), help="re-scored records (rescore_dfx --out)")
    ap.add_argument("--out", default=str(ROOT / "results/r7/r5_brief.json"))
    ap.add_argument("--knobs-only", action="store_true", help="part 1 only (the knob table), to --out")
    ap.add_argument("--part4", action="store_true", help="the prior hints only (hold-out prior on dev_confirm90 and "
                                                       "probe30): kept share and precision of both versions, to --out")
    ap.add_argument("--part5", action="store_true", help="exemplars and the whole request at version 1 and at the R5 "
                                                       "defaults (probe30, dev_confirm90), to --out")
    ap.add_argument("--part3", action="store_true", help="also the redesigned brief (n2s.studio.brief2): lengths and "
                                                       "statements before / after, implicated statements")
    a = ap.parse_args(argv)
    man, pairs = manifest(), probe()
    root, main_runs = Path(a.root), Path(a.main) / "runs/r7/dev"
    res: dict = {"knobs": knobs(root, man, pairs)}
    if a.part4:
        sub = json.loads((ROOT / "data/r7_bench/DEV_SUBSETS.json").read_text())
        res = {"hints_dev90": hints_report(man, sub["dev_confirm90"], "dev_confirm90"),
               "hints_probe30": hints_report(man, pairs, "dev_probe30")}
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(res, indent=1, default=str))
        for key, e in res.items():
            x = e["all"]
            print(key, f"lines v1 {x['lines_v1']} -> v2 {x['lines_v2']} (kept {x['kept_share']:.3f})",
                  {v: {k: (y["n"], None if y["rate"] is None else round(y["rate"], 3)) for k, y in x[v].items()}
                   for v in ("v1", "v2")})
            print("  chars", {t: (round(y["chars_v1"]), round(y["chars_v2"]), y["no_hints_v2"], y["same_as_saved"])
                              for t, y in e["by_tier"].items()}, "kept by tier",
                  {t: round(y["kept_share"], 3) for t, y in e["by_tier"].items()})
            print("  bins", {k: (b["n"], None if b["rate"] is None else round(b["rate"], 3),
                                 None if b["mirror_free"] is None else round(b["mirror_free"], 3))
                             for k, b in x["relation_bins"].items()})
        return 0
    if a.part5:
        sub = json.loads((ROOT / "data/r7_bench/DEV_SUBSETS.json").read_text())
        res = {"requests_probe30": requests_report(man, pairs, "dev_probe30", check_saved=True),
               "requests_dev90": requests_report(man, sub["dev_confirm90"], "dev_confirm90")}
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(res, indent=1, default=str))
        for key, e in res.items():
            print(key, "rebuilt v1 = saved:", e["rebuilt_v1_equal_saved"], "transfer", e["transfer"])
            for t, x in e["by_tier"].items():
                print(" ", t, {k: round(v) if isinstance(v, float) else v for k, v in x.items()})
        return 0
    if a.knobs_only:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(res, indent=1, default=str))
        _print_knobs(res)
        return 0
    res["lengths_v1"] = brief_lengths(main_runs, man, pairs)
    arms = ["draft_only"] + [x for x in KNOB_ARMS if (root / f"dev/{x}.jsonl").exists()]
    cl = drafts_claims(main_runs, root, man, pairs, arms)
    res["claims_on_drafts"] = {arm: rate_of(cl["rows"], arm) for arm in ["official"] + arms}
    res["implicated"] = implicated(cl["rows"], res["knobs"]["arms"]["draft_only-nobrief"]["per_pair_v2"])
    res["levels_vs_rows"] = levels_vs_rows(cl["rows"], root)
    if a.part3:
        res["brief_v2"] = brief_v2_report(main_runs, man, pairs, res["implicated"]["pairs"])
    from n2s.studio.brief import conventions
    res["devwide_rates"] = devwide_rates(conventions())
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res, indent=1, default=str))
    _print_knobs(res)
    print("brief rebuilt = saved:", res["lengths_v1"]["rebuilt_equal_saved"], "/", res["lengths_v1"]["n"])
    for t, e in res["lengths_v1"]["by_tier"].items():
        print(t, {kk: round(vv, 3) if isinstance(vv, float) else vv for kk, vv in e.items() if kk != "brief_parts"})
    print("claims on drafts (rate):")
    for kind in sorted(res["claims_on_drafts"]["official"]):
        print(f"  {kind:22s}", " ".join(f"{arm[-8:]}={res['claims_on_drafts'][arm].get(kind, {}).get('rate') or 0:.2f}"
                                         for arm in ["official"] + arms))
    print("implicated by kind:", json.dumps(res["implicated"]["by_kind"])[:1500])
    if "brief_v2" in res:
        for t, e in res["brief_v2"]["by_tier"].items():
            print("brief v2", t, {k: round(v, 3) if isinstance(v, float) else v for k, v in e.items()})
    lv = res["levels_vs_rows"]
    print(f"levels pull vs row_ari: n={lv['n']} rho={lv['spearman_row_ari'][0]:.2f} p={lv['spearman_row_ari'][1]:.3f}; "
          f"vs DF-X rho={lv['spearman_dfx'][0]:.2f} p={lv['spearman_dfx'][1]:.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
