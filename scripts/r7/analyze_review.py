"""Review r7-llm, offline (no model call): the numbers the review of branch r7-llm asked for, from saved results and
saved drawings only. Every paired comparison carries its bootstrap CI (2000 resamples, seed 0), W/T/L and the exact
sign and Wilcoxon signed-rank p (zeros dropped); a difference is called significant only when at least MIN_DIFFERING
pairs differ and the Wilcoxon p is below 0.05, whatever the bootstrap CI (a percentile CI over mostly tied pairs is
anti-conservative: 5 W / 25 T / 0 L gives a CI above 0 with p 0.0625).

  r3    W_ARRANGEMENT: the check outside the calibration set (dev_confirm90 minus probe30, the calibration pairs), the
        probe30 subset, the label-only term apart, the gross pick changes, the pilot's leave-one-out weight; the
        breaking shares of the mirror rule counting its conflicts; paired readability of the picks.
        Input: results/r7/r3_arrangement.json.
  r1    the gated copy (R1): rank tests, leave-top-k, the 2-fold cross-validated and leave-one-out threshold, probe30
        and the other 60, by source pair and by the id distance of query and exemplar (sibling ids); C drawn after the
        review's matcher and label fixes (runs/rfix/c_new) against C before them (runs/r2/noctx C4), both in the
        pipeline's gated rule against claude_pin as it is drawn now (B' + R4).
        Input: results/r7/r1_exemplar_c.json, runs/r1/c_offline, runs/r2/noctx, runs/rfix/c_new.
  r1b   the C policies (llm_draft = the A / B choice, prefer_c, learned) on R3's candidate sets as the pipeline scores
        them now (w = 4, label-only on), with C before and after the review fixes (the changed C re-scored with the
        prior and conventions of the commit before the fixes, so only C differs). Input: results/r7/r3_arrangement.json,
        runs/r2/{pilot,noctx}, runs/rfix/c_new.
  r2    the B variants and C: paired readability tests (crossings, bends, util) beside each DF-X gain, the official
        drawings' own crossings and bends, and the facing-aware columns (n2s.fidelity pair_mirror_nbr / pair_facing)
        of every variant re-scored on its saved drawing; the facing of B''s flips against the official.
        Input: runs/r2/noctx, runs/r2/pilot.
  dfx   the DF-X weight of a mirror decision on the official dev90 drawings (one device of a reference pair flipped
        in place, both devices flipped, a transistor in no pair flipped), and LLM-direct's drafts with their same-side
        mirror findings applied in place with the rule's facing and with the opposite one, under DF-X and pair_facing.
        Input: the official drawings, runs/r7/dev/llm_direct of the live checkout (read only).

Usage: python scripts/r7/analyze_review.py [--parts r3,r1,r1b,r2,dfx] [--jobs 2] [--out results/r7/review_fixes.json]
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
os.environ.setdefault("N2S_CPSAT_WORKERS", "1")

import argparse
import concurrent.futures as cf
import copy
import json
import random
import re
import statistics as st
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts/r7"))
LIVE = Path("/home/user/Netlist2Schematic")
BENCH = ROOT / "data/external/r7_bench"
MANIFEST = ROOT / "data/r7_bench/manifest.json"
SUBSETS = ROOT / "data/r7_bench/DEV_SUBSETS.json"
MIN_DIFFERING = 6
T_GRID = (0.5, 0.55, 0.6, 0.65, 0.7)
EPS = 1e-9


# ============================================================================ statistics
def boot(d: list, n: int = 2000, seed: int = 0) -> list:
    if not d:
        return [None, None]
    rng = random.Random(seed)
    ms = sorted(st.mean(rng.choice(d) for _ in d) for _ in range(n))
    return [round(ms[int(0.025 * n)], 4), round(ms[int(0.975 * n)], 4)]


def sign_p(d: list) -> float:
    from scipy.stats import binomtest
    w, l_ = sum(x > EPS for x in d), sum(x < -EPS for x in d)
    return 1.0 if w + l_ == 0 else float(binomtest(w, w + l_, 0.5).pvalue)


def wilcoxon_p(d: list) -> float:
    from scipy.stats import wilcoxon
    nz = [x for x in d if abs(x) > EPS]
    if not nz:
        return 1.0
    return float(wilcoxon(nz).pvalue)


def stats(d: list) -> dict:
    """Paired differences d (b - a): mean, CI, W/T/L, sign and Wilcoxon p, and the significance call."""
    if not d:
        return {"n": 0}
    w, l_ = sum(x > EPS for x in d), sum(x < -EPS for x in d)
    out = {"n": len(d), "mean": round(st.mean(d), 4), "ci": boot(d), "w": w, "t": len(d) - w - l_, "l": l_,
           "sign_p": round(sign_p(d), 4), "wilcoxon_p": round(wilcoxon_p(d), 4)}
    out["significant"] = bool(w + l_ >= MIN_DIFFERING and out["wilcoxon_p"] < 0.05)
    return out


def paired(a: list, b: list) -> dict:
    return stats([y - x for x, y in zip(a, b) if x is not None and y is not None])


def fmt(s: dict, k: int = 4) -> str:
    if not s or not s.get("n"):
        return "n 0"
    ci = s["ci"]
    return (f"{s['mean']:+.{k}f} [{ci[0]:+.{k}f}, {ci[1]:+.{k}f}] {s['w']}/{s['t']}/{s['l']} sign p {s['sign_p']:.3g}"
            f" Wilcoxon p {s['wilcoxon_p']:.3g}" + (" *" if s["significant"] else ""))


def manifest() -> dict:
    return {r["id"]: r for r in json.loads(MANIFEST.read_text())["pairs"]}


def subsets() -> dict:
    return json.loads(SUBSETS.read_text())


# ============================================================================ r3: the selection weight
def part_r3() -> dict:
    from analyze_r3 import W_GRID, pick
    d = json.loads((ROOT / "results/r7/r3_arrangement.json").read_text())
    sub = subsets()
    probe = set(sub["dev_probe30"])
    rows = {k: [r for r in d["rows"][k] if "error" not in r] for k in ("noctx", "pilot")}
    out: dict = {"calibration_in_check": len(probe & {r["pair"] for r in rows["noctx"]})}

    def evaluate(rs, keys, w, lo, w0=0.0, lo0=0.0, key="v2"):
        a, b, ch = [], [], Counter()
        for r in rs:
            k, k0 = pick(r["cands"], keys, w, lo), pick(r["cands"], keys, w0, lo0)
            if k is None or k0 is None:
                continue
            a.append(r["cands"][k0]["dfx"]["v2"] if key == "v2" else r["cands"][k0]["readability"][key])
            b.append(r["cands"][k]["dfx"]["v2"] if key == "v2" else r["cands"][k]["readability"][key])
            if k != k0:
                ch[f"{k0}->{k}"] += 1
        return a, b, ch

    sets = {"dev90": rows["noctx"], "probe30 (calibration pairs)": [r for r in rows["noctx"] if r["pair"] in probe],
            "non-probe 60 (outside the calibration)": [r for r in rows["noctx"] if r["pair"] not in probe],
            "pilot (calibration set)": rows["pilot"]}
    res = {}
    for name, rs in sets.items():
        for pol, keys in (("AB", ("A", "B")), ("ABC", ("A", "B", "C"))):
            e = {}
            a, b, ch = evaluate(rs, keys, 4.0, 1.0)
            e["w4_vs_preR3"] = paired(a, b)
            e["pick_changes"] = dict(ch)
            a, b, ch = evaluate(rs, keys, 0.0, 1.0)
            e["label_only_alone"] = paired(a, b)
            e["label_only_pairs"] = sorted(r["pair"] for r in rs if pick(r["cands"], keys, 0.0, 1.0) !=
                                           pick(r["cands"], keys, 0.0, 0.0))
            a, b, _ = evaluate(rs, keys, 4.0, 1.0, 0.0, 1.0)
            e["arrangement_over_label_only"] = paired(a, b)
            for rk in ("crossings", "bends"):
                a, b, _ = evaluate(rs, keys, 4.0, 1.0, key=rk)
                e[f"picks_{rk}"] = {"before": round(st.mean(a), 2), "after": round(st.mean(b), 2), **paired(a, b)}
            res[f"{name}|{pol}"] = e
    out["sets"] = res
    # the pilot's leave-one-out choice of w (A / B, label-only on): w chosen on 29 pairs, applied to the 30th
    P = rows["pilot"]
    chosen, held = [], []
    for i, r in enumerate(P):
        rest = P[:i] + P[i + 1:]

        def mean_at(w):
            v = [x["cands"][k]["dfx"]["v2"] for x in rest if (k := pick(x["cands"], ("A", "B"), w, 1.0))]
            return st.mean(v)
        best = max(W_GRID, key=lambda w: (round(mean_at(w), 6), -w))
        chosen.append(best)
        k, k0 = pick(r["cands"], ("A", "B"), best, 1.0), pick(r["cands"], ("A", "B"), 0.0, 0.0)
        held.append((r["cands"][k0]["dfx"]["v2"], r["cands"][k]["dfx"]["v2"]))
    out["pilot_loo"] = {"chosen_w": dict(Counter(chosen)), "held_out": paired([a for a, _ in held],
                                                                              [b for _, b in held])}
    # the mirror rule's breaking shares, counting the conflicts (pairs that break the rule but cannot be flipped)
    tot = defaultdict(Counter)
    for r in d["rows"]["direct"]:
        for who in ("A", "official"):
            s = (r.get(who) or {}).get("summary")
            if s:
                tot[who]["findings"] += s["mirror"]
                tot[who]["conflicts"] += s["conflicts"]
                tot[who]["ruled"] += s["ruled"]
    out["mirror_shares"] = {who: {**c, "findings_share": round(c["findings"] / c["ruled"], 4),
                                  "breaking_share": round((c["findings"] + c["conflicts"]) / c["ruled"], 4)}
                            for who, c in tot.items()}
    return out


def print_r3(o: dict) -> None:
    print(f"\n## r3: W_ARRANGEMENT = 4 (label-only on) against the score before R3 ({o['calibration_in_check']} of the "
          "dev90 check pairs are the probe30 calibration pairs)")
    for k, e in o["sets"].items():
        print(f"- {k}: w=4 {fmt(e['w4_vs_preR3'])}; picks changed {e['pick_changes']}")
        print(f"    label-only alone {fmt(e['label_only_alone'])} {e['label_only_pairs']}; arrangement term over it "
              f"{fmt(e['arrangement_over_label_only'])}")
        for rk in ("crossings", "bends"):
            x = e[f"picks_{rk}"]
            print(f"    picks {rk} {x['before']} -> {x['after']}: {fmt(x, 2)}")
    lo = o["pilot_loo"]
    print(f"- pilot leave-one-out w: chosen {lo['chosen_w']}, held-out {fmt(lo['held_out'])}")
    print(f"- mirror rule shares: {o['mirror_shares']}")


# ============================================================================ r1: the gated copy
def _idnum(pid: str):
    m = re.match(r"([a-z0-9]+?)-(\d+)$", pid)
    return (m.group(1), int(m.group(2))) if m else (pid, None)


def id_distance(q: str, e: str) -> float:
    (pq, nq), (pe, ne) = _idnum(q), _idnum(e)
    return abs(nq - ne) if pq == pe and nq is not None and ne is not None else float("inf")


def _bin(dist: float) -> str:
    return "<=5" if dist <= 5 else "6-100" if dist <= 100 else ">100 or cross-source"


def _jsonl(p: Path) -> dict:
    out = {}
    if p.exists():
        for x in p.read_text().splitlines():
            if x.strip():
                r = json.loads(x)
                out[r["pair"]] = r
    return out


def part_r1() -> dict:
    man, sub = manifest(), subsets()
    probe = set(sub["dev_probe30"])
    R = json.loads((ROOT / "results/r7/r1_exemplar_c.json").read_text())["a"]["pairs"]
    pids = sorted(R)
    cp = {p: R[p]["claude_pin"] for p in pids}
    gated = {p: R[p]["gated"] for p in pids}
    d = {p: gated[p] - cp[p] for p in pids}
    out: dict = {"n": len(pids), "gated_minus_claude_pin": stats([d[p] for p in pids])}
    cpairs = [p for p in pids if R[p].get("has_C") and R[p].get("C_ok")]
    out["C_pairs"] = stats([d[p] for p in cpairs])
    top = sorted(pids, key=lambda p: -d[p])
    tot = sum(d[p] for p in pids)
    out["top"] = [{"pair": p, "ex": R[p]["ex"], "diff": round(d[p], 4), "share_of_total": round(d[p] / tot, 3)}
                  for p in top[:9]]
    out["n_pairs_carrying_all"] = next(k for k in range(1, len(top) + 1) if sum(d[p] for p in top[:k]) >= tot)
    for k in (1, 3, 5):
        out[f"drop_top_{k}"] = stats([d[p] for p in top[k:]])
    out["probe30"] = stats([d[p] for p in pids if p in probe])
    out["other60"] = stats([d[p] for p in pids if p not in probe])
    ag = [p for p in cpairs if man[p]["source"] == "analoggenie" and R[p].get("ex_source") == "analoggenie"]
    out["without_ag_to_ag"] = stats([d[p] for p in pids if p not in ag])
    out["non_analoggenie_queries"] = stats([d[p] for p in pids if man[p]["source"] != "analoggenie"])
    bins = defaultdict(list)
    for p in cpairs:
        bins[_bin(id_distance(p, R[p]["ex"]))].append(p)
    out["by_id_distance"] = {b: {"pairs": sorted(ps), **stats([R[p]["C"] - cp[p] for p in ps])}
                             for b, ps in sorted(bins.items())}
    out["exemplars_that_are_dev90_queries"] = sorted({R[p]["ex"] for p in cpairs} & set(sub["dev_confirm90"]))
    # the threshold, cross-validated: C at every similarity (runs/r1/c_offline, the same C file as (a) inside the gate)
    co = _jsonl(ROOT / "runs/r1/c_offline/c_offline.jsonl")

    def rule(p, t):
        c = co.get(p, {}).get("C") or {}
        ok = c.get("gated") and c.get("deliverable") and (c.get("df") or {}).get("DF_X") is not None
        return c["df"]["DF_X"] if ok and c["sim"] >= t and c["coverage"] >= 0.5 else cp[p]

    def gain(ps, t):
        return st.mean(rule(p, t) - cp[p] for p in ps)
    out["in_sample_by_t"] = {str(t): round(gain(pids, t), 4) for t in T_GRID}
    rng = random.Random(0)
    est, picks = [], Counter()
    for _ in range(1000):
        sh = pids[:]
        rng.shuffle(sh)
        h1, h2 = sh[:45], sh[45:]
        v = 0.0
        for tr, te in ((h1, h2), (h2, h1)):
            t = max(T_GRID, key=lambda t: (round(gain(tr, t), 9), -abs(t - 0.6)))
            picks[t] += 1
            v += gain(te, t) * len(te)
        est.append(v / len(pids))
    est.sort()
    out["cv2"] = {"mean": round(st.mean(est), 4), "p5": round(est[50], 4), "p95": round(est[949], 4),
                  "t_chosen": {str(k): v for k, v in sorted(picks.items())}}
    loo_t, loo_v = Counter(), []
    for p in pids:
        rest = [x for x in pids if x != p]
        t = max(T_GRID, key=lambda t: (round(gain(rest, t), 9), -abs(t - 0.6)))
        loo_t[t] += 1
        loo_v.append(rule(p, t) - cp[p])
    out["loo"] = {"t_chosen": {str(k): v for k, v in sorted(loo_t.items())}, **stats(loo_v)}
    # C after the review fixes (matcher name-free choice, query internal nets wired) against C before them, both in
    # the pipeline's gated rule against claude_pin as drawn now (B' + R4; fallback B + R4, then the draft A)
    nc = _jsonl(ROOT / "runs/r2/noctx/mirror_offline.jsonl")
    cn = _jsonl(ROOT / "runs/rfix/c_new/c_offline.jsonl")
    if nc and cn:
        def base(r):
            v = r["variants"]
            for k in ("Bm4", "B4", "A"):
                if v.get(k, {}).get("deliverable"):
                    return v[k]
            return None
        rows, same_sha, changed = [], 0, []
        for p in pids:
            r, c = nc.get(p), (cn.get(p) or {}).get("C") or {}
            b = base(r) if r else None
            if b is None:
                continue
            c4 = r["variants"].get("C4") or {}
            g_old = bool(r["C"].get("gated")) and c4.get("deliverable")
            g_new = bool(c.get("gated") and c.get("deliverable") and c.get("sim", 0) >= 0.6 and
                         c.get("coverage", 0) >= 0.5)
            old = c4["v2"] if g_old else b["v2"]
            new = c["df"]["DF_X"] if g_new else b["v2"]
            if g_old and g_new:
                if c.get("sha") == c4.get("sha"):
                    same_sha += 1
                else:
                    changed.append({"pair": p, "C_before": round(c4["v2"], 4), "C_after": round(new, 4),
                                    "crossings": [c4.get("crossings"), (c.get("df") or {}).get("crossings_cand")],
                                    "bends": [c4.get("bends"), (c.get("df") or {}).get("bends_cand")]})
            rows.append((p, b["v2"], old, new, g_old, g_new))
        out["fixes"] = {
            "n": len(rows), "gated_before": sum(r[4] for r in rows), "gated_after": sum(r[5] for r in rows),
            "same_C_file": same_sha, "changed": changed,
            "rule_before_minus_pin": paired([r[1] for r in rows], [r[2] for r in rows]),
            "rule_after_minus_pin": paired([r[1] for r in rows], [r[3] for r in rows]),
            "after_minus_before": paired([r[2] for r in rows], [r[3] for r in rows]),
            "means": {"pin": round(st.mean(r[1] for r in rows), 4), "before": round(st.mean(r[2] for r in rows), 4),
                      "after": round(st.mean(r[3] for r in rows), 4)}}
        bins = defaultdict(list)
        for p, b, _o, nw, _g, gn in rows:
            if gn:
                bins[_bin(id_distance(p, (cn[p]["C"] or {}).get("exemplar_id") or ""))].append(nw - b)
        out["fixes"]["by_id_distance_after"] = {k: stats(v) for k, v in sorted(bins.items())}
    return out


def print_r1(o: dict) -> None:
    print(f"\n## r1: the gated copy (n={o['n']})")
    for k in ("gated_minus_claude_pin", "C_pairs", "drop_top_1", "drop_top_3", "drop_top_5", "probe30", "other60",
              "without_ag_to_ag", "non_analoggenie_queries"):
        print(f"- {k}: {fmt(o[k])}")
    print(f"- top pairs: {o['top'][:5]}; pairs carrying all of the gain: {o['n_pairs_carrying_all']}")
    for b, e in o["by_id_distance"].items():
        print(f"- id distance {b} (n={e['n']}): {fmt(e)}")
    print(f"- in-sample by t {o['in_sample_by_t']}; 2-fold CV {o['cv2']}; LOO {o['loo']['t_chosen']} {fmt(o['loo'])}")
    print(f"- exemplars that are themselves dev90 queries: {o['exemplars_that_are_dev90_queries']}")
    f = o.get("fixes")
    if f:
        print(f"- after the review fixes: gated {f['gated_before']} -> {f['gated_after']}, same C file "
              f"{f['same_C_file']}, changed {f['changed']}")
        print(f"    rule (before) - claude_pin (B' + R4) {fmt(f['rule_before_minus_pin'])}")
        print(f"    rule (after)  - claude_pin (B' + R4) {fmt(f['rule_after_minus_pin'])}")
        print(f"    after - before {fmt(f['after_minus_before'])}; means {f['means']}")
        for b, e in f["by_id_distance_after"].items():
            print(f"    id distance {b}: {fmt(e)}")


# ============================================================================ r1b: the C policies, as scored now
BEFORE_REV = "37e9a12a"          # the branch before the review fixes: its hold-out prior and conventions score the sets


def _at_rev(rev: str, path: str) -> Path:
    """A file as it was at commit `rev` (git show), in a temporary file."""
    import subprocess
    import tempfile
    data = subprocess.run(["git", "-C", str(ROOT), "show", f"{rev}:{path}"], check=True, capture_output=True).stdout
    f = tempfile.NamedTemporaryFile(prefix="n2s_rev_", suffix=Path(path).suffix, delete=False)
    f.write(data)
    f.close()
    return Path(f.name)


def _new_c(job) -> dict | None:
    """Candidate C as drawn after the fixes (runs/rfix/c_new), scored by the selection score of the R3 sets (the prior
    and conventions of BEFORE_REV, so only C differs)."""
    from analyze_r3 import Saved
    from n2s.studio import drivers as D
    from n2s.studio.tools import load_prior
    pid, rec, prior_path, conv_path = job
    c = rec.get("C") or {}
    if not (c.get("gated") and c.get("deliverable") and c.get("sim", 0) >= 0.6 and c.get("coverage", 0) >= 0.5):
        return None
    s = Saved(ROOT / "runs/rfix/c_new" / pid, pid, (BENCH / pid / "input.sp").read_text())
    v = s.versions[c["version"]]
    pr = load_prior(prior_path) if prior_path else None
    sv = D.score_version(s, v, prior=pr, conventions=json.loads(Path(conv_path).read_text()))
    df = c.get("df") or {}
    return {"pair": pid, "sha": c.get("sha"), "idx": 99, "deliverable": True, "parts": sv["parts"],
            "dfx": {"v2": df.get("DF_X")}, "readability": {"crossings": df.get("crossings_cand"),
                                                         "bends": df.get("bends_cand")}}


def part_r1b(jobs: int) -> dict:
    from analyze_r3 import pick
    d = json.loads((ROOT / "results/r7/r3_arrangement.json").read_text())
    cn = _jsonl(ROOT / "runs/rfix/c_new/c_offline.jsonl")
    prior_old = _at_rev(BEFORE_REV, "models/r7/layout_prior_devholdout.pkl")
    conv_old = _at_rev(BEFORE_REV, "src/n2s/studio/knowledge/learned_conventions.json")
    out: dict = {"scored_with": f"prior and conventions of {BEFORE_REV}, weights as now (w = 4, label-only on)"}
    for name, root, use_prior in (("pilot", "runs/r2/pilot", True), ("noctx", "runs/r2/noctx", False)):
        rows = [r for r in d["rows"][name] if "error" not in r]
        r2 = _jsonl(ROOT / root / "mirror_offline.jsonl")
        todo = []
        for r in rows:
            c4 = ((r2.get(r["pair"]) or {}).get("variants") or {}).get("C4") or {}
            c = (cn.get(r["pair"]) or {}).get("C") or {}
            gated_now = bool(c.get("gated") and c.get("sim", 0) >= 0.6 and c.get("coverage", 0) >= 0.5)
            if (c4 or gated_now) and c.get("sha") != c4.get("sha"):
                todo.append((r["pair"], cn[r["pair"]], str(prior_old) if use_prior else "", str(conv_old)))
        with cf.ProcessPoolExecutor(max(1, min(2, jobs))) as ex:
            new = {j[0]: x for j, x in zip(todo, ex.map(_new_c, todo))}
        res = {"changed_C": sorted(new)}
        for when in ("before", "after"):
            vals = defaultdict(list)
            for r in rows:
                cands = dict(r["cands"])
                if when == "after" and r["pair"] in new:
                    if new[r["pair"]] is None:
                        cands.pop("C", None)
                    else:
                        cands["C"] = new[r["pair"]]
                ab = pick(cands, ("A", "B"), 4.0, 1.0)
                if ab is None:
                    continue
                c_ok = "C" in cands and cands["C"].get("deliverable") and cands["C"].get("parts")
                picks = {"llm_draft": ab, "prefer_c": "C" if c_ok else ab,
                         "learned": pick(cands, ("A", "B", "C"), 4.0, 1.0)}
                for k, x in picks.items():
                    vals[k].append(cands[x]["dfx"]["v2"])
                    for rk in ("crossings", "bends"):
                        vals[f"{k}|{rk}"].append(cands[x]["readability"][rk])
                vals["picks_learned_C"].append(picks["learned"] == "C")
            res[when] = {"n": len(vals["llm_draft"]), "means": {k: round(st.mean(vals[k]), 4)
                                                                for k in ("llm_draft", "prefer_c", "learned")},
                         "learned_picks_C": sum(vals["picks_learned_C"]),
                         "prefer_c_minus_llm_draft": paired(vals["llm_draft"], vals["prefer_c"]),
                         "learned_minus_llm_draft": paired(vals["llm_draft"], vals["learned"]),
                         "prefer_c_minus_learned": paired(vals["learned"], vals["prefer_c"]),
                         "readability": {k: {rk: round(st.mean(vals[f"{k}|{rk}"]), 2) for rk in ("crossings", "bends")}
                                         for k in ("llm_draft", "prefer_c", "learned")}}
        out[name] = res
    for f in (prior_old, conv_old):
        f.unlink(missing_ok=True)
    return out


def print_r1b(o: dict) -> None:
    print(f"\n## r1b: the C policies on the R3 candidate sets ({o['scored_with']})")
    for name in ("pilot", "noctx"):
        e = o[name]
        print(f"- {name}: C changed by the fixes on {e['changed_C']}")
        for when in ("before", "after"):
            x = e[when]
            print(f"    {when}: n {x['n']} means {x['means']} learned picks C {x['learned_picks_C']}; readability "
                  f"{x['readability']}")
            for k in ("prefer_c_minus_llm_draft", "learned_minus_llm_draft", "prefer_c_minus_learned"):
                print(f"      {k}: {fmt(x[k])}")


# ============================================================================ r2: readability and facing of B'
def _rescore(job) -> dict:
    """The facing-aware columns of every saved variant drawing of one pair (identity map, as the runs scored)."""
    from n2s import fidelity as F
    from n2s.drawing import Drawing
    root, r = job
    pid = r["pair"]
    ref = Drawing.from_json((BENCH / pid / "reference.json").read_text())
    out, done = {"pair": pid}, {}
    for k, v in (r.get("variants") or {}).items():
        if not v or not v.get("deliverable"):
            continue
        idx = v["idx"]
        if idx not in done:
            p = Path(root) / pid / f"v{idx}" / "drawing.json"
            if not p.exists():
                continue
            dr = Drawing.from_json(p.read_text())
            s = F.score(dr, ref, {n: n for n in dr.devices if n in ref.devices})
            done[idx] = {x: s.get(x) for x in ("DF_X", "pair_recall", "pair_mirror_nbr", "pair_facing",
                                               "n_pairs_nbr_ref", "orient_inv", "crossings_ref", "bends_ref")}
        out[k] = done[idx]
    return out


def part_r2(jobs: int) -> dict:
    man = manifest()
    out: dict = {}
    for name in ("noctx", "pilot"):
        root = ROOT / "runs/r2" / name
        rows = list(_jsonl(root / "mirror_offline.jsonl").values())
        with cf.ProcessPoolExecutor(max(1, min(2, jobs))) as ex:
            fac = {r["pair"]: r for r in ex.map(_rescore, [(str(root), r) for r in rows])}
        res: dict = {}

        def get(r, k, m):
            v = (r.get("variants") or {}).get(k) or {}
            if not v.get("deliverable"):
                return None
            return v.get(m) if m in v else (fac[r["pair"]].get(k) or {}).get(m)
        for a, b in (("B", "Bm"), ("B", "B4"), ("B", "Bm4"), ("A", "Bm4"), ("Bm4", "C4")):
            e = {}
            for m in ("v2", "crossings", "bends", "util", "pair_recall", "pair_mirror_nbr", "pair_facing"):
                pr_ = [(get(r, a, m), get(r, b, m)) for r in rows]
                pr_ = [(x, y) for x, y in pr_ if x is not None and y is not None]
                e[m] = {"a": round(st.mean(x for x, _ in pr_), 4) if pr_ else None,
                        "b": round(st.mean(y for _, y in pr_), 4) if pr_ else None,
                        **paired([x for x, _ in pr_], [y for _, y in pr_])}
            cx = [r for r in rows if man[r["pair"]]["complexity"] == "complex"]
            for m in ("crossings", "bends"):
                pr_ = [(get(r, a, m), get(r, b, m)) for r in cx]
                pr_ = [(x, y) for x, y in pr_ if x is not None and y is not None]
                e[f"complex_{m}"] = {"a": round(st.mean(x for x, _ in pr_), 2) if pr_ else None,
                                     "b": round(st.mean(y for _, y in pr_), 2) if pr_ else None,
                                     **paired([x for x, _ in pr_], [y for _, y in pr_])}
            res[f"{a}->{b}"] = e
        off = [(fac[r["pair"]].get("A") or {}) for r in rows]
        res["official"] = {"crossings": round(st.mean(x["crossings_ref"] for x in off if x), 2),
                           "bends": round(st.mean(x["bends_ref"] for x in off if x), 2),
                           "complex_bends": round(st.mean(x["bends_ref"] for r, x in zip(rows, off) if x and
                                                          man[r["pair"]]["complexity"] == "complex"), 2)}
        # B''s flips against the official facing (R2's findings on B, judged by mirror_offline)
        fc = Counter()
        for r in rows:
            for f in ((r.get("findings") or {}).get("B") or {}).get("findings") or []:
                o = f.get("official")
                fc["flagged"] += 1
                if o in ("inward", "outward"):
                    fc["row_pairs_mirrored"] += 1
                    fc["as_rule"] += o == f["want"]
                elif o == "same":
                    fc["same_side"] += 1
                fc[f"{f['relation']}|{o}"] += 1
        res["flips_vs_official"] = dict(fc)
        out[name] = res
    return out


def print_r2(o: dict) -> None:
    for name, res in o.items():
        print(f"\n## r2 ({name}): DF-X, readability and facing, paired")
        for k, e in res.items():
            if "->" not in k:
                continue
            print(f"- {k}:")
            for m, x in e.items():
                k = 4 if m in ("v2", "util") or "pair" in m else 2
                print(f"    {m}: {x.get('a')} -> {x.get('b')}  {fmt(x, k)}")
        print(f"- official: {res['official']}; B' flips vs official: {res['flips_vs_official']}")


# ============================================================================ dfx: weight of a mirror decision
def _flip(dr, names):
    from analyze_r3 import mirror_dev
    d2 = copy.deepcopy(dr)
    for n in names:
        mirror_dev(d2.devices[n])
    return d2


def _official_weights(pid: str) -> dict | None:
    """One device of a reference neighbour pair flipped, both flipped (still mirror images, the other facing), a
    transistor in no reference pair flipped: DF-X and its terms against the untouched official drawing."""
    from n2s import fidelity as F
    from n2s.drawing import Drawing
    ref = Drawing.from_json((BENCH / pid / "reference.json").read_text())
    pr = F._Prep(ref)
    if not pr.pairs:
        return None
    ident = {n: n for n in ref.devices}
    s0 = F.score(ref, ref, ident)
    inpair = {x for p in pr.pairs for x in p}
    lone = sorted(n for n, dev in ref.devices.items() if dev.kind in F.TRANSISTORS and n not in inpair and
                  pr.desc.get(n, {}).get("gate"))[:5]
    nbr = sorted(pr.nbr_pairs)[:5]
    res = defaultdict(list)
    for a, b in nbr:
        for tag, names in (("one_of_pair", [a]), ("both_of_pair", [a, b])):
            s = F.score(_flip(ref, names), ref, ident)
            res[tag].append({k: (s[k] - s0[k]) if s.get(k) is not None and s0.get(k) is not None else None
                             for k in ("DF_X", "orient_inv", "pair_recall", "pair_facing")})
    for n in lone:
        s = F.score(_flip(ref, [n]), ref, ident)
        res["lone"].append({k: (s[k] - s0[k]) if s.get(k) is not None and s0.get(k) is not None else None
                            for k in ("DF_X", "orient_inv", "pair_recall", "pair_facing")})
    return {"pair": pid, "n_orient": s0["n_orient"], "n_pairs": s0["n_pairs_ref"],
            **{k: {m: st.mean(x[m] for x in v if x[m] is not None) if any(x[m] is not None for x in v) else None
                   for m in ("DF_X", "orient_inv", "pair_recall", "pair_facing")} for k, v in res.items() if v}}


def _draft_facing(pid: str) -> dict | None:
    """LLM-direct's scored draft with its same-side mirror findings applied in place (devices mirrored about their own
    centre, positions unchanged; label_f1 and port_side kept, as analyze_r3's counterfactual): the rule's facing and
    the opposite one, DF-X and pair_facing."""
    from analyze_r3 import mirror_cf
    from n2s import fidelity as F
    from n2s.bench7 import load_design
    from n2s.drawing import Drawing
    from n2s.studio.arrangecheck import sym_report
    rec = next((json.loads(x) for x in (LIVE / "runs/r7/dev/llm_direct.jsonl").read_text().splitlines()
                if x.strip() and json.loads(x)["pair"] == pid), None)
    if not rec or rec.get("scored_version") is None:
        return None
    p = LIVE / "runs/r7/dev/llm_direct" / pid / f"v{rec['scored_version']}" / "drawing.json"
    if not p.exists():
        return None
    dr = Drawing.from_json(p.read_text())
    ref = Drawing.from_json((BENCH / pid / "reference.json").read_text())
    c = load_design((BENCH / pid / "input.sp").read_text(), pid, flatten=False)
    fs = [f for f in sym_report(dr, c)["findings"] if f["drawn"] == "same"]
    if not fs:
        return None
    rule = [n for f in fs for n in f["flip"]]
    opp = [n for f in fs for n in (f["a"], f["b"]) if n not in f["flip"]]
    ident = {n: n for n in dr.devices if n in ref.devices}
    s0 = F.score(dr, ref, ident)
    base = {"v2": s0["DF_X"], "label_f1": s0.get("label_f1"), "port_side": s0.get("port_side")}
    out = {"pair": pid, "n_findings": len(fs), "base": {"v2": s0["DF_X"], "pair_facing": s0.get("pair_facing"),
                                                       "orient_inv": s0.get("orient_inv")}}
    for tag, names in (("rule", rule), ("opposite", opp)):
        cfv = mirror_cf(dr, ref, names, base)
        s = F.score(_flip(dr, names), ref, ident)
        out[tag] = {"v2": cfv["v2"], "pair_facing": s.get("pair_facing"), "orient_inv": s.get("orient_inv")}
    return out


def part_dfx(jobs: int) -> dict:
    sub = subsets()
    pids = sub["dev_confirm90"]
    with cf.ProcessPoolExecutor(max(1, min(2, jobs))) as ex:
        ow = [x for x in ex.map(_official_weights, pids) if x]
        df = [x for x in ex.map(_draft_facing, pids) if x]
    out: dict = {"official": {"n_drawings": len(ow), "mean_n_orient": round(st.mean(x["n_orient"] for x in ow), 1),
                              "mean_n_pairs": round(st.mean(x["n_pairs"] for x in ow), 1)}}
    for tag in ("one_of_pair", "both_of_pair", "lone"):
        xs = [x[tag] for x in ow if tag in x]
        out["official"][tag] = {"n": len(xs), **{m: round(st.mean(v[m] for v in xs if v[m] is not None), 4)
                                                 for m in ("DF_X", "orient_inv", "pair_recall", "pair_facing")
                                                 if any(v[m] is not None for v in xs)}}
    o = out["official"]
    if o.get("lone", {}).get("DF_X"):
        o["one_of_pair_over_lone"] = round(o["one_of_pair"]["DF_X"] / o["lone"]["DF_X"], 2)
    out["drafts"] = {"n_pairs": len(df), "n_findings": sum(x["n_findings"] for x in df)}
    for m in ("v2", "pair_facing", "orient_inv"):
        b = [x["base"][m] for x in df]
        r = [x["rule"][m] for x in df]
        q = [x["opposite"][m] for x in df]
        ok = [i for i in range(len(df)) if None not in (b[i], r[i], q[i])]
        out["drafts"][m] = {"base": round(st.mean(b[i] for i in ok), 4), "rule": round(st.mean(r[i] for i in ok), 4),
                            "opposite": round(st.mean(q[i] for i in ok), 4),
                            "rule_minus_base": paired([b[i] for i in ok], [r[i] for i in ok]),
                            "opposite_minus_base": paired([b[i] for i in ok], [q[i] for i in ok]),
                            "rule_minus_opposite": paired([q[i] for i in ok], [r[i] for i in ok])}
    return out


def print_dfx(o: dict) -> None:
    print("\n## dfx: the weight of a mirror decision (official dev90 drawings)")
    print(f"- {o['official']}")
    print(f"## the drafts' same-side mirror findings applied in place (n pairs {o['drafts']['n_pairs']}, findings "
          f"{o['drafts']['n_findings']})")
    for m in ("v2", "pair_facing", "orient_inv"):
        e = o["drafts"][m]
        print(f"- {m}: base {e['base']} rule {e['rule']} opposite {e['opposite']}")
        for k in ("rule_minus_base", "opposite_minus_base", "rule_minus_opposite"):
            print(f"    {k}: {fmt(e[k])}")


# ============================================================================ main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--parts", default="r3,r1,r1b,r2,dfx")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--out", default=str(ROOT / "results/r7/review_fixes.json"))
    a = ap.parse_args(argv)
    p = Path(a.out)
    res = json.loads(p.read_text()) if p.exists() else {}
    parts = [x for x in a.parts.split(",") if x]
    if "r3" in parts:
        res["r3"] = part_r3()
        print_r3(res["r3"])
    if "r1" in parts:
        res["r1"] = part_r1()
        print_r1(res["r1"])
    if "r1b" in parts:
        res["r1b"] = part_r1b(a.jobs)
        print_r1b(res["r1b"])
    if "r2" in parts:
        res["r2"] = part_r2(a.jobs)
        print_r2(res["r2"])
    if "dfx" in parts:
        res["dfx"] = part_dfx(a.jobs)
        print_dfx(res["dfx"])
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(res, indent=1, default=str) + "\n")
    print(f"\nwrote {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
