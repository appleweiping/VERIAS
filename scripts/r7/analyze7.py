"""Aggregate round-7 runs into tables by dataset, circuit type and complexity, with paired comparisons.

Inputs: runs/r7/<split>/<arm>.jsonl (scripts/r7/run7.py, scripts/r7/run_direct.py, studio drivers).
Every pair of the evaluated set stays in every denominator: a pair an arm failed on counts as a failure (success 0)
and its fidelity counts as 0 in the "all" columns (DF_X_all), so averages never hide failures; fidelity over
successful pairs only is reported separately (DF_X_ok) with its n.

Refused (exit 2, unless --allow-mixed): an arm whose records (the last one per pair) come from more than one
code_version, mix derived and standalone records or several sources, or mix harnesses - a table never mixes them;
and a pair on which two model arms (LLM-direct, the studio's model arms) were shown different drafting mechanics:
their records' mechanics_sha (llm_direct7.mechanics_sha: system prompt, symbol table, instance attributes, file format
and repair messages) differ, or one has it and the other predates it ("unrecorded"), so the paired comparison would
compare different prompts.
Refused (exit 2, unless --allow-cross-version, which the table then names): arms whose records come from different
code versions, or whose requests carried different house-rule texts (rules_sha; records from before the field count
as 'unrecorded'; the EEschematic arm's prompts carry no house rules and are left out of that check), or that used
different learned priors (prior_sha), side by side. Within one arm (--allow-mixed overrides): records of several
priors, or records run on dev with a prior other than the hold-out prior (prior_leak; run_studio / run7
--i-know-prior-leaks).
Also refused (exit 2, unless --allow-mixed): a matched control (prior_bon~<arm>, random_edits, draft_random_fix)
whose record names a source record (matched_source) that is no longer the source arm's last record of the pair in
this root, or that predates matched_source (control_problems).
The framework's coupling completions (couplings_added: K cards the drawing lacked, written by the gate) are counted
per arm in their own table.
A pair whose record of any arm carries infra_error (the model call failed for infrastructure reasons: timeout, usage
limit, ...) is not a method failure: it leaves every table (all arms, so the comparison stays paired) and is listed
in its own section; re-run it (run_studio.py --resume). The cost table counts per arm the pairs it put in that
section and the re-runs in its file (records beyond the first per pair).
Every table is also split hierarchical vs flat (manifest 'hierarchical'; protocol, Reporting), with the scored share
of the devices per arm (df_named: n_common of the reference's devices and of the drawing's: a flat drawing of a
hierarchical deck, as the EEschematic arm makes, is scored on the top-level devices only), and - when records carry
device_scope (the EEschematic arm) - by whether the deck needs devices beyond the published release.

DF-X version (--dfx, default n2s.fidelity.DFX_VERSION = 2, the endpoint in EXPERIMENT_PROTOCOL.md): a version-2
record carries both scores (DF_X, and DF_X_v1 with the version-1 terms under 'v1'); a record scored before version 2
has DF_X = version 1 only. --dfx 2 refuses (exit 2) an arm with such records: re-score them offline first
(scripts/r7/rescore_dfx.py, then --root runs/r7_dfx2). --dfx 2 also refuses version-2 records of an earlier
version-2 definition: their dfx_control_kinds (the kinds whose control pins orientation ignores) differ from
DFX_CONTROL_KINDS; records without the field were scored when only the switch was in it (before vccs / vcvs). --dfx 1
reads the version-1 score of either kind.

Paired differences against the first arm (protocol, Statistics): mean, 95% bootstrap CI, W/T/L, the exact sign test
and the Wilcoxon signed-rank test (zeros dropped), each Holm-corrected within its family (--family NAME=arm,...,
repeatable: the external baselines, and separately the ablations; arms no family names form one family).

Usage: python scripts/r7/analyze7.py --split dev --arms rules,prior,llm_direct --out results/r7/dev_tables.md
       python scripts/r7/analyze7.py --arms llm_draft_loop,llm_direct,eeschematic,llm_draft_loop-noprior \
           --family externals=llm_direct,eeschematic --family ablations=llm_draft_loop-noprior
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import statistics as S
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:            # n2s.benches / n2s.amschem_metrics when run as a script
    sys.path.insert(0, str(ROOT / "src"))
TERMS = ["tau_x_abs", "tau_y_pos", "row_ari", "col_ari", "orient_inv", "pair_recall", "port_side", "label_f1"]
DFX_DEFAULT = 2                     # n2s.fidelity.DFX_VERSION (not imported: the analyzer runs without the package)
DFX = DFX_DEFAULT                   # the version this run reads (--dfx)
DFX_CONTROL_KINDS = ["switch", "vccs", "vcvs"]      # sorted(n2s.fidelity.CONTROL_PINS): the version-2 definition
DFX_CONTROL_KINDS_UNRECORDED = ["switch"]           # a version-2 record without dfx_control_kinds (before vccs / vcvs)


def load(split, arm, root=None):
    p = Path(root or ROOT / "runs/r7") / split / f"{arm}.jsonl"
    rows = {}
    if p.exists():
        for line in p.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                rows[r["pair"]] = r            # last record of a pair wins (reruns)
    return rows


def mixing_problems(arm, rows) -> list:
    """Why the records of one arm (last per pair) must not share a table: several code versions, derived and
    standalone records (or several sources) together, several harnesses."""
    out = []
    cvs = sorted({str(r.get("code_version") or "unknown") for r in rows.values()})
    if len(cvs) > 1:
        out.append(f"{arm}: records of {len(cvs)} code versions ({', '.join(cvs)[:300]})")
    src = {r.get("derived_from") for r in rows.values()}
    if len(src) > 1:
        out.append(f"{arm}: records of several kinds (derived from {sorted(str(x) for x in src)})")
    hs = sorted({str(r.get("harness") or "unknown") for r in rows.values()})
    if len(hs) > 1:
        out.append(f"{arm}: records of several harnesses ({', '.join(hs)})")
    ps = sorted({str(r["prior_sha"]) for r in rows.values() if r.get("prior_sha")})
    if len(ps) > 1:                      # merge review finding 5: a table never mixes learned priors
        files = sorted({str(r.get("prior_file")) for r in rows.values() if r.get("prior_sha")})
        out.append(f"{arm}: records of {len(ps)} learned priors (prior_sha {', '.join(ps)}; {', '.join(files)[:200]})")
    leaks = sorted({r["pair"] for r in rows.values() if r.get("prior_leak")})
    if leaks:
        out.append(f"{arm}: {len(leaks)} records ran with a prior that is not the dev hold-out prior (prior_leak: "
                   f"{', '.join(leaks[:5])}{' ...' if len(leaks) > 5 else ''})")
    return out


# run_studio.RECORD_KEY_FIELDS / record_key (not imported: the analyzer runs without the package)
RECORD_KEY_FIELDS = ("pair", "arm", "code_version", "sha", "time", "time_total", "calls", "n_candidates",
                     "n_versions", "n_look_ops_applied", "n_look_ops", "n_edits", "infra_error", "error")


def record_key(r: dict) -> str:
    return hashlib.sha256(json.dumps({k: r.get(k) for k in RECORD_KEY_FIELDS}, sort_keys=True, default=str)
                          .encode()).hexdigest()[:16]


def control_problems(data, split, root=None) -> list:
    """Matched controls (records with matched_source, or k_from / n_edits_from from before it) whose count no longer
    comes from the source arm's current record of the pair in this root: the source was re-run after the control
    (merge review finding 4). Re-run the control (run_studio.py --resume)."""
    out = []
    srcs: dict = {}
    for arm, rows in data.items():
        for p, r in sorted(rows.items()):
            if r.get("infra_error") or r.get("error"):
                continue
            ms = r.get("matched_source")
            if not ms:
                if r.get("k_from") or r.get("n_edits_from"):
                    out.append(f"{arm} {p}: matched count recorded before matched_source (cannot be checked)")
                continue
            src = ms.get("arm")
            if src not in srcs:
                srcs[src] = load(split, src, root)
            cur = srcs[src].get(p)
            if cur is None:
                out.append(f"{arm} {p}: its source {src} has no record of the pair here")
            elif record_key(cur) != ms.get("record") or cur.get("code_version") != ms.get("code_version"):
                out.append(f"{arm} {p}: matched to an earlier {src} record (count {ms.get('count')}); {src} was "
                           "re-run since")
    return out


def _model_record(r) -> bool:
    """A record of a model arm (its prompts carry the drafting mechanics): LLM-direct, or a studio model arm."""
    return "mechanics_sha" in r or r.get("harness") == "run_direct" or \
        (r.get("harness") == "run_studio" and bool(r.get("profile")))


def mechanics_problems(data) -> list:
    """Pairs on which the model arms' records carry different drafting mechanics (mechanics_sha; 'unrecorded' for
    records that predate it): one line per pair."""
    out = []
    pairs = sorted({p for rows in data.values() for p in rows})
    for p in pairs:
        seen = {}
        for arm, rows in data.items():
            r = rows.get(p)
            if r is not None and _model_record(r):
                seen.setdefault(str(r.get("mechanics_sha") or "unrecorded"), []).append(arm)
        if len(seen) > 1:
            out.append(f"{p}: model arms shown different drafting mechanics ("
                       + "; ".join(f"{sha}: {', '.join(arms)}" for sha, arms in sorted(seen.items())) + ")")
    return out


def coupling_completions(data, pairs) -> dict:
    """{arm: (pairs whose scored version had couplings completed by the framework, cards completed, pairs whose
    record has no couplings_added field)}."""
    out = {}
    for arm, rows in data.items():
        rs = [rows[p] for p in pairs if p in rows]
        got = [r.get("couplings_added") or [] for r in rs]
        out[arm] = (sum(1 for g in got if g), sum(len(g) for g in got), sum(1 for r in rs if "couplings_added" not in r))
    return out


def amschem_table(data, pairs, man) -> list:
    """AMSchem's metrics (n2s.amschem_metrics; arXiv:2611.12333 Eq. 14-16) per arm and tier: Valid % (our gate and no
    wire through an unrelated body), S_cross / S_bend / S_rel / S_orient with invalid and failed outputs scored 0 (as
    AMSchem reports them), R_overlap over the drawn outputs. Tiers: AMSchem's own on core40 (Easy <= 9, Medium 10-19,
    Hard >= 20 devices), ours elsewhere."""
    from n2s import amschem_metrics as AM

    out = ["## AMSchem metrics (Valid; S_* with invalid outputs scored 0; R_overlap over drawn outputs)", "",
           "| arm | tier | n | Valid % | S_cross | S_bend | S_rel | S_orient | R_overlap | records without the field |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for arm, rows in data.items():
        groups = {}
        for p in pairs:
            if p not in rows:
                continue
            m = man.get(p, {})
            groups.setdefault(m.get("tier_amschem") or m.get("complexity") or "?", []).append(rows[p])
        order = [g for g in ("easy", "medium", "hard", "simple", "complex") if g in groups]
        for g in ["all"] + order:
            rs = [r for x in groups.values() for r in x] if g == "all" else groups[g]
            am = [r.get("amschem") for r in rs]
            if all(x is None for x in am):         # records made before the field (re-score: scripts/r8/add_amschem.py)
                out.append(f"| {arm} | {g} | {len(am)} | – | – | – | – | – | – | {len(am)} |")
                continue
            agg = AM.aggregate(am)
            f = lambda v: "–" if v is None else f"{v:.4f}"                      # noqa: E731
            out.append(f"| {arm} | {g} | {agg['n']} | {f(None if agg['valid'] is None else 100 * agg['valid'])} | "
                       f"{f(agg['S_cross'])} | {f(agg['S_bend'])} | {f(agg['S_rel'])} | {f(agg['S_orient'])} | "
                       f"{f(agg['R_overlap'])} | {sum(1 for x in am if x is None)} |")
    return out + [""]


# model arms whose requests never carry the house rules (the EEschematic arm: its own prompts)
RULE_FREE_HARNESSES = ("run_eesch", "run_amschem")   # EEschematic and AMSchem: their own prompts, no house rules


def _rules_sha(r):
    """The house-rule sha a record's requests carried: 'none' (no rules, -norules), 'unrecorded' (a model record
    from before the field), or the sha; None for a record without a model call, or of a harness whose prompts never
    carry the house rules (RULE_FREE_HARNESSES: the EEschematic arm), where the rules do not apply."""
    if r.get("harness") in RULE_FREE_HARNESSES:
        return None
    for d in (r, r.get("config") or {}):
        if "rules_sha" in d:
            return d["rules_sha"] or "none"
    model = bool(r.get("claude_version")) or (r.get("calls") or 0) > 0 or bool(r.get("n_model_calls"))
    return "unrecorded" if model else None


def cross_arm_problems(data) -> list:
    """Why arms must not share one (paired) table: their records come from different code versions, or their
    requests carried different house-rule texts (rules_sha; 'none' under -norules is a knob, not a mismatch). A
    comparison of LLM-direct against a draft arm is fair only when both ran at one commit (review r7-llm)."""
    out = []
    cv = {arm: sorted({str(r.get("code_version") or "unknown") for r in rows.values()}) for arm, rows in data.items()
          if rows}
    if len({tuple(v) for v in cv.values()}) > 1:
        out.append("code versions differ across arms: " + "; ".join(f"{a} {', '.join(v)[:80]}" for a, v in cv.items()))
    rs = {}
    for arm, rows in data.items():
        shas = {_rules_sha(r) for r in rows.values()} - {None, "none"}
        if shas:
            rs[arm] = sorted(shas)
    if len({x for v in rs.values() for x in v}) > 1:
        out.append("house rules differ across arms (rules_sha): " + "; ".join(f"{a} {', '.join(v)}"
                                                                              for a, v in rs.items()))
    ps = {arm: sorted({str(r["prior_sha"]) for r in rows.values() if r.get("prior_sha")})
          for arm, rows in data.items()}
    ps = {a: v for a, v in ps.items() if v}
    if len({x for v in ps.values() for x in v}) > 1:     # merge review finding 5: arms that used different priors
        out.append("learned priors differ across arms (prior_sha): " + "; ".join(f"{a} {', '.join(v)}"
                                                                                for a, v in ps.items()))
    return out


def infra_failures(data) -> dict:
    """{pair: [(arm, error)]} of every record that carries infra_error."""
    out = defaultdict(list)
    for arm, rows in data.items():
        for p, r in rows.items():
            if r.get("infra_error"):
                out[p].append((arm, str(r["infra_error"])[:160]))
    return dict(out)


def record_counts(split, arm, root=None) -> dict:
    """{pair: number of records in the arm's file} (more than 1: the pair was re-run)."""
    p = Path(root or ROOT / "runs/r7") / split / f"{arm}.jsonl"
    out: dict = defaultdict(int)
    if p.exists():
        for line in p.read_text().splitlines():
            if line.strip():
                out[json.loads(line)["pair"]] += 1
    return dict(out)


def success(r) -> bool:
    if r is None or r.get("error"):
        return False
    if "deliverable" in r:
        return bool(r["deliverable"])
    rt = r.get("xs_roundtrip") or {}
    return bool(r.get("xs_named_ok") and r.get("xs_iso") and (rt.get("identical") or rt.get("semantic", True)))


def dfx_version(d: dict) -> int:
    """DF-X version of a score dict: records scored before version 2 carry no 'dfx_version' (version 1)."""
    return int(d.get("dfx_version") or 1)


def term(d: dict, t: str, version: int | None = None):
    """Term `t` (or 'DF_X') of a score dict under DF-X `version` (default: --dfx); None when the dict was not scored
    under that version."""
    version = DFX if version is None else version
    if not d:
        return None
    have = dfx_version(d)
    if have == version:
        return d.get(t)
    if version == 1 and have >= 2:
        v1 = d.get("v1") or {}
        return v1.get(t) if t in v1 else d.get(t)
    return None


def control_kinds(d: dict) -> list:
    """The kinds whose control pins a version-2 score dict's orientation terms dropped (dfx_control_kinds; a record
    scored before the field holds the switch only)."""
    return list(d.get("dfx_control_kinds") or DFX_CONTROL_KINDS_UNRECORDED)


def version_problems(arm, rows, key="df_named") -> list:
    """Why an arm cannot be tabulated under --dfx: records scored only under an older DF-X version, or (--dfx 2)
    under an earlier version-2 definition (other control-pin kinds than DFX_CONTROL_KINDS)."""
    out = []
    old = sorted(p for p, r in rows.items() if (r.get(key) or {}) and dfx_version(r[key]) < DFX)
    if old:
        out.append(f"{arm}: {len(old)} records scored under DF-X v1 only, --dfx {DFX} needs v{DFX} "
                   f"(re-score with scripts/r7/rescore_dfx.py; e.g. {', '.join(old[:3])})")
    if DFX >= 2:
        stale = defaultdict(list)
        for p, r in sorted(rows.items()):
            d = r.get(key) or {}
            if d and dfx_version(d) >= 2 and control_kinds(d) != DFX_CONTROL_KINDS:
                stale[", ".join(control_kinds(d))].append(p)
        for kinds, ps in stale.items():
            out.append(f"{arm}: {len(ps)} records scored under an earlier DF-X v2 definition (control pins dropped "
                       f"for {kinds}; now {', '.join(DFX_CONTROL_KINDS)}); re-score with scripts/r7/rescore_dfx.py; "
                       f"e.g. {', '.join(ps[:3])}")
    return out


def df(r, key="df_named"):
    d = (r or {}).get(key) or {}
    v = term(d, "DF_X")
    return v if isinstance(v, (int, float)) else None


def fmean(v):
    v = [x for x in v if x is not None]
    return S.mean(v) if v else None


def boot_ci(diffs, n=2000, seed=0):
    if len(diffs) < 3:
        return (None, None)
    rng = random.Random(seed)
    ms = sorted(S.mean(rng.choice(diffs) for _ in diffs) for _ in range(n))
    return (ms[int(0.025 * n)], ms[int(0.975 * n) - 1])


def wilcoxon_p(diffs):
    try:
        from scipy.stats import wilcoxon
        d = [x for x in diffs if abs(x) > 1e-12]
        if len(d) < 6:
            return None
        return float(wilcoxon(d).pvalue)
    except Exception:  # noqa: BLE001
        return None


def sign_p(diffs):
    """Exact two-sided sign test over the pairs that differ (protocol, Statistics); 1.0 when none differ."""
    w, l_ = sum(1 for x in diffs if x > 1e-9), sum(1 for x in diffs if x < -1e-9)
    if w + l_ == 0:
        return 1.0
    try:
        from scipy.stats import binomtest
        return float(binomtest(w, w + l_, 0.5).pvalue)
    except Exception:  # noqa: BLE001 - without scipy: the exact binomial tail by hand
        n, k = w + l_, min(w, l_)
        tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
        return min(1.0, 2 * tail)


def holm(ps: dict) -> dict:
    """Holm-adjusted p values of one family {name: p or None}; None (not tested) stays None and is not counted."""
    got = sorted(((p, k) for k, p in ps.items() if p is not None), key=lambda x: (x[0], x[1]))
    m, out, run = len(got), {k: None for k in ps}, 0.0
    for i, (p, k) in enumerate(got):
        run = max(run, min(1.0, (m - i) * p))
        out[k] = run
    return out


def families(arms: list, specs: list) -> dict:
    """{arm: family} for the paired table: --family NAME=arm,arm,... (repeatable); the compared arms no family names
    form the family 'all' (the protocol corrects over the external baselines and, separately, over the ablations)."""
    fam = {}
    for s in specs or []:
        name, _, members = s.partition("=")
        for a_ in members.split(","):
            if a_.strip():
                fam[a_.strip()] = name.strip()
    return {a_: fam.get(a_, "all") for a_ in arms}


def summarise(arm_rows, pairs):
    n = len(pairs)
    ok = [success(arm_rows.get(p)) for p in pairs]
    dfo = [df(arm_rows.get(p)) for p in pairs]
    df_all = [(v if (s and v is not None) else 0.0) for v, s in zip(dfo, ok)]
    df_ok = [v for v, s in zip(dfo, ok) if s and v is not None]
    out = {"n": n, "success": sum(ok) / n if n else None, "DF_X_all": fmean(df_all), "DF_X_ok": fmean(df_ok),
           "n_ok": len(df_ok)}
    for t in TERMS:
        out[t] = fmean([term((arm_rows.get(p) or {}).get("df_named") or {}, t) for p, s in zip(pairs, ok) if s])
    rd = [((arm_rows.get(p) or {}).get("df_named") or {}) for p, s in zip(pairs, ok) if s]
    out["crossings"] = fmean([x.get("crossings_cand") for x in rd])
    out["bends"] = fmean([x.get("bends_cand") for x in rd])
    cp = [((arm_rows.get(p) or {}).get("compact") or {}) for p, s in zip(pairs, ok) if s]
    out["util"] = fmean([x.get("util") for x in cp])
    out["time_s"] = fmean([(arm_rows.get(p) or {}).get("time") for p in pairs])
    out["calls"] = fmean([(arm_rows.get(p) or {}).get("calls") for p in pairs])
    return out


def fmt(v, k=3):
    return "–" if v is None else (f"{v:.{k}f}" if isinstance(v, float) else str(v))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="dev")
    ap.add_argument("--arms", required=True)
    ap.add_argument("--common", action="store_true", help="restrict to pairs every arm attempted")
    ap.add_argument("--out", default="")
    ap.add_argument("--root", default="", help="runs root (default runs/r7)")
    ap.add_argument("--allow-mixed", action="store_true",
                    help="tabulate arms whose records mix code versions / kinds / harnesses (exploration only)")
    ap.add_argument("--allow-cross-version", action="store_true",
                    help="tabulate arms of different code versions or house-rule texts side by side (named in the "
                         "table; the paired differences are then not a fair comparison)")
    ap.add_argument("--family", action="append", default=[],
                    help="NAME=arm,arm,...: a Holm family of the paired table (repeatable; arms in none form 'all')")
    ap.add_argument("--dfx", type=int, choices=(1, 2), default=DFX_DEFAULT,
                    help="DF-X version to read (2: the endpoint; 1: DF-X as first frozen, for old comparisons)")
    a = ap.parse_args()
    global DFX
    DFX = a.dfx
    arms = a.arms.split(",")
    from n2s.benches import manifest as _manifest
    man = {r["id"]: r for r in _manifest()["pairs"]}
    data = {arm: load(a.split, arm, a.root or None) for arm in arms}
    vprobs = [x for arm, rows in data.items() for x in version_problems(arm, rows)]
    if vprobs:
        print(f"refused (DF-X v{DFX} is not in these records):")
        for x in vprobs:
            print("  " + x)
        return 2
    probs = [x for arm, rows in data.items() for x in mixing_problems(arm, rows)] + mechanics_problems(data) + \
        control_problems(data, a.split, a.root or None)
    if probs and not a.allow_mixed:
        print("refused (a table never mixes code versions, record kinds or harnesses, nor a matched control with a "
              "source it no longer matches; --allow-mixed to override):")
        for x in probs:
            print("  " + x)
        return 2
    cross = cross_arm_problems(data)
    if cross and not a.allow_cross_version:
        print("refused (arms of different code versions or house rules are not compared in one table; run them at one "
              "commit, or --allow-cross-version to override):")
        for x in cross:
            print("  " + x)
        return 2
    infra = infra_failures(data)
    attempted = [set(d) for d in data.values() if d]
    pairs = sorted(set.intersection(*attempted) if (a.common and attempted) else set.union(*attempted)) if attempted else []
    pairs = [p for p in pairs if p not in infra]
    lines = [f"# Round-7 results: split {a.split}, arms {', '.join(arms)} ({len(pairs)} pairs)", "",
             f"DF-X version {DFX}" + (" (the endpoint)" if DFX == DFX_DEFAULT else " (superseded; comparison only)"),
             ""]
    if probs:
        lines += ["**Mixed records (--allow-mixed):** " + "; ".join(probs), ""]
    if cross:
        lines += ["**Arms of different code versions / house rules (--allow-cross-version; the paired differences "
                  "are not a fair comparison):** " + "; ".join(cross), ""]
    if infra:
        lines += [f"## Infrastructure failures ({len(infra)} pairs, left out of every table; re-run them)", ""]
        lines += [f"- {p}: " + "; ".join(f"{arm}: {e}" for arm, e in v) for p, v in sorted(infra.items())] + [""]
    cols = ["n", "success", "DF_X_all", "DF_X_ok", "n_ok"] + TERMS + ["crossings", "bends", "util", "time_s", "calls"]

    def table(title, groups):
        lines.append(f"## {title}")
        lines.append("")
        lines.append("| group | arm | " + " | ".join(cols) + " |")
        lines.append("|" + "---|" * (len(cols) + 2))
        for g, ps in groups:
            for arm in arms:
                s = summarise(data[arm], ps)
                lines.append(f"| {g} | {arm} | " + " | ".join(fmt(s[c]) for c in cols) + " |")
        lines.append("")

    table("Overall", [("all", pairs)])
    for key, title in (("source", "By dataset"), ("type", "By circuit type"), ("complexity", "By complexity")):
        gs = defaultdict(list)
        for p in pairs:
            gs[man[p][key]].append(p)
        table(title, sorted(gs.items()))
    hier = defaultdict(list)
    for p in pairs:
        hier["hierarchical" if man[p].get("hierarchical") else "flat"].append(p)
    table("By hierarchy", sorted(hier.items()))
    scope = {}
    for p in pairs:
        for arm in arms:
            v = (data[arm].get(p) or {}).get("device_scope")
            if v:
                scope[p] = v
                break
    if scope:
        gs = defaultdict(list)
        for p in pairs:
            gs[scope.get(p, "n/a")].append(p)
        table("By EEschematic device scope (release: MOSFETs and V sources only; extension: needs our R/C/L/D/BJT "
              "models; n/a: no device_scope)", sorted(gs.items()))
    lines.append("## Scored devices (successful pairs; df_named: devices the name-bound map scores)")
    lines.append("")
    lines.append("| group | arm | n | share of the reference's devices | share of the drawn devices |")
    lines.append("|---|---|---|---|---|")
    for g, ps in [("all", pairs)] + sorted(hier.items()):
        for arm in arms:
            ds = [(data[arm].get(p) or {}).get("df_named") or {} for p in ps if success(data[arm].get(p))]
            ds = [d for d in ds if d.get("n_cand")]
            lines.append(f"| {g} | {arm} | {len(ds)} | {fmt(fmean([d.get('coverage') for d in ds]))} | "
                         f"{fmt(fmean([d['n_common'] / d['n_cand'] for d in ds]))} |")
    lines.append("")
    lines.append("## Cost (every evaluated pair; infrastructure failures and re-runs per arm)")
    lines.append("")
    lines.append("| arm | n | calls | answered | out_tokens | in_tokens | model_latency_s | budget_hit | "
                 "infra_error pairs (left out) | re-runs in the file |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|")
    for arm in arms:
        rs = [data[arm].get(p) or {} for p in pairs if p in data[arm]]
        reruns = sum(n - 1 for n in record_counts(a.split, arm, a.root or None).values())
        means = [fmean([r.get(k) for r in rs]) for k in ("calls", "calls_answered", "out_tokens", "in_tokens",
                                                          "model_latency_s")]
        lines.append(f"| {arm} | {len(rs)} | " + " | ".join(fmt(None if m is None else float(m), 1) for m in means)
            + f" | {sum(1 for r in rs if r.get('budget_hit'))} | "
            f"{sum(1 for v in infra.values() if any(x == arm for x, _e in v))} | {reruns} |")
    lines.append("")
    lines += amschem_table(data, pairs, man)
    lines.append("## Coupling completions (K cards the drawing lacked, written by the framework's gate)")
    lines.append("")
    lines.append("| arm | pairs with completions | cards completed | records without the field |")
    lines.append("|---|---|---|---|")
    for arm, (np_, nk, nf) in coupling_completions(data, pairs).items():
        lines.append(f"| {arm} | {np_} | {nk} | {nf} |")
    lines.append("")
    # paired comparisons (DF_X_all) against the first arm: exact sign test and Wilcoxon, each Holm-corrected within
    # its family (--family; protocol, Statistics: the external baselines and, separately, the ablations)
    fam = families(arms[1:], a.family)
    lines.append(f"## Paired differences vs {arms[0]} (DF_X_all; failures count 0)")
    lines.append("")
    lines.append("Holm correction within each family (" + "; ".join(
        f"{f}: {', '.join(x for x in arms[1:] if fam[x] == f)}" for f in dict.fromkeys(fam.values())) + "). "
        "Significant only with >= 6 differing pairs and Wilcoxon p < 0.05 (protocol).")
    lines.append("")
    lines.append("| arm | n | mean diff | 95% CI | wins/ties/losses | sign p | Wilcoxon p | family | sign p (Holm) | "
                 "Wilcoxon p (Holm) |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|")
    rows_ = {}
    for arm in arms[1:]:
        ds = []
        for p in pairs:
            ra, rb = data[arms[0]].get(p), data[arm].get(p)
            if ra is None or rb is None:
                continue
            va = df(ra) if success(ra) and df(ra) is not None else 0.0
            vb = df(rb) if success(rb) and df(rb) is not None else 0.0
            ds.append(vb - va)
        rows_[arm] = (ds, boot_ci(ds), sign_p(ds) if ds else None, wilcoxon_p(ds))
    hs, hw = {}, {}
    for f in set(fam.values()):
        hs.update(holm({x: rows_[x][2] for x in rows_ if fam[x] == f}))
        hw.update(holm({x: rows_[x][3] for x in rows_ if fam[x] == f}))
    for arm, (ds, (lo, hi), sp, wp) in rows_.items():
        w = sum(1 for x in ds if x > 1e-9), sum(1 for x in ds if abs(x) <= 1e-9), sum(1 for x in ds if x < -1e-9)
        lines.append(f"| {arm} | {len(ds)} | {fmt(fmean(ds))} | [{fmt(lo)}, {fmt(hi)}] | {w[0]}/{w[1]}/{w[2]} | "
                     f"{fmt(sp, 4)} | {fmt(wp, 4)} | {fam[arm]} | {fmt(hs.get(arm), 4)} | {fmt(hw.get(arm), 4)} |")
    txt = "\n".join(lines) + "\n"
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(txt)
    if len(txt) > 6000 and not a.out:
        print(txt[:6000] + f"\n... truncated ({len(txt)} characters): use --out FILE for the full report")
    else:
        print(txt[:6000] + (f"\n... ({len(txt)} characters; full report in {a.out})" if len(txt) > 6000 else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
