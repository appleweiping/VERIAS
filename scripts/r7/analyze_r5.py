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
    a = ap.parse_args(argv)
    man, pairs = manifest(), probe()
    root, main_runs = Path(a.root), Path(a.main) / "runs/r7/dev"
    res: dict = {"knobs": knobs(root, man, pairs)}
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
    lv = res["levels_vs_rows"]
    print(f"levels pull vs row_ari: n={lv['n']} rho={lv['spearman_row_ari'][0]:.2f} p={lv['spearman_row_ari'][1]:.3f}; "
          f"vs DF-X rho={lv['spearman_dfx'][0]:.2f} p={lv['spearman_dfx'][1]:.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
