"""Candidate C (LLM_SPEC R1), offline numbers: claude_pin vs the gated copy on dev_confirm90, llm_draft vs llm_draft + C
on the probe30 pilot drafts under both C policies with o2 regret, the gate's threshold sensitivity, the exemplar_copy
arm, C's readability, and the effect of the matcher's coherence step. No model calls: every run read here replayed
the saved model replies (run_studio.py --cache-mode read) or is LLM-free.

Inputs (--root, default runs/r1; DEV only):
  dev/llm_draft-noprior-nobrief-noex(.jsonl, /<pair>/)  LLM-direct's drafts replayed through the draft arm without
        context (the request is byte-identical to LLM-direct's: A = Claude's LLM-direct draft, B = claude_pin, its
        pinned re-realisation, C = the gated copy)
  dev/llm_draft(.jsonl, /<pair>/)                       the probe30 pilot's draft requests replayed (brief, house
        rules, prior hints, 3 exemplars): A, B as in the pilot, C, both C policies
  dev/exemplar_copy.jsonl                               the LLM-free arm (C, else the rules engine)
  c_offline/c_offline.jsonl                             C at every similarity (scripts/r7/exemplar_c_offline.py)
Every candidate is scored here from its version's read-back drawing (v<k>/drawing.json) against the official
drawing: n2s.fidelity.score with the identity device map (DF-X version 2, version 1 alongside), crossings and bends
from that score, util from n2s.fidelity.compactness. A candidate that is not deliverable counts as missing (a rule
falls back as stated). Paired bootstrap 95% CI (2000 resamples, seed 0), wins / ties / losses at |d| > 1e-9.

The pilot's own A and B (/home/user/Netlist2Schematic/runs/r7/dev/llm_draft_loop, read only) are compared by sha
with the replayed ones; LLM-direct's delivered drafts (runs/r7/dev/llm_direct) likewise.

Usage: python scripts/r7/analyze_c.py [--root runs/r1] [--out results/r7/r1_exemplar_c.json] > tables.md
"""
from __future__ import annotations

import argparse
import json
import random
import statistics as S
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
BENCH = ROOT / "data/external/r7_bench"
LIVE = Path("/home/user/Netlist2Schematic/runs/r7/dev")
NOCTX = "llm_draft-noprior-nobrief-noex"
THETAS = (0.5, 0.55, 0.6, 0.65, 0.7)
EPS = 1e-9


def load(path: Path) -> dict:
    rows = {}
    if path.exists():
        for line in path.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                rows[r["pair"]] = r
    return rows


def manifest() -> dict:
    return {r["id"]: r for r in json.loads((ROOT / "data/r7_bench/manifest.json").read_text())["pairs"]}


_REF: dict = {}


def ref_of(pid):
    from n2s.drawing import Drawing

    if pid not in _REF:
        _REF[pid] = Drawing.from_json((BENCH / pid / "reference.json").read_text())
    return _REF[pid]


def score_dir(vdir: Path, pid: str) -> dict | None:
    """DF-X v2 / v1, crossings, bends, util of the drawing in a version directory."""
    from n2s import fidelity as F
    from n2s.drawing import Drawing

    p = vdir / "drawing.json"
    if not p.exists():
        return None
    dr = Drawing.from_json(p.read_text())
    ref = ref_of(pid)
    ident = {n: n for n in dr.devices if n in ref.devices}
    if not ident:
        return None
    s = F.score(dr, ref, ident)
    return {"v2": s["DF_X"], "v1": s.get("DF_X_v1"), "crossings": s.get("crossings_cand"),
            "bends": s.get("bends_cand"), "util": F.compactness(dr).get("util")}


def versions(job: Path) -> dict:
    out = {}
    p = job / "versions.jsonl"
    if p.exists():
        for line in p.read_text().splitlines():
            if line.strip():
                v = json.loads(line)
                out[v["idx"]] = v
    return out


def candidates(root: Path, label: str, recs: dict) -> dict:
    """{pair: {A, B, C: {idx, sha, deliverable, score...} or None, rec}} of a draft-arm run."""
    out = {}
    for pid, r in recs.items():
        job = root / "dev" / label / pid
        vs = versions(job)
        d = r.get("draft") or {}
        ent = {"rec": r}
        for k in ("A", "B", "C"):
            i = d.get(k)
            if i is None or i not in vs:
                ent[k] = None
                continue
            sc = score_dir(job / f"v{i}", pid) if vs[i].get("deliverable") else None
            ent[k] = {"idx": i, "sha": vs[i].get("sha"), "deliverable": bool(vs[i].get("deliverable")),
                      **(sc or {})}
        out[pid] = ent
    return out


def boot(d, n=2000, seed=0):
    if len(d) < 3:
        return (None, None)
    rng = random.Random(seed)
    ms = sorted(S.mean(rng.choice(d) for _ in d) for _ in range(n))
    return (ms[int(0.025 * n)], ms[int(0.975 * n) - 1])


def paired(a, b) -> dict:
    """b - a over the pairs where both are numbers."""
    d = [y - x for x, y in zip(a, b) if x is not None and y is not None]
    if not d:
        return {"n": 0}
    lo, hi = boot(d)
    return {"n": len(d), "a": S.mean(x for x, y in zip(a, b) if x is not None and y is not None),
            "b": S.mean(y for x, y in zip(a, b) if x is not None and y is not None), "diff": S.mean(d),
            "ci": [lo, hi], "wins": sum(x > EPS for x in d), "ties": sum(abs(x) <= EPS for x in d),
            "losses": sum(x < -EPS for x in d)}


def f(v, k=3):
    return "–" if v is None else f"{v:+.{k}f}" if isinstance(v, float) and v < 0 else (f"{v:.{k}f}" if
                                                                                         isinstance(v, float) else str(v))


def fd(p: dict) -> str:
    if not p.get("n"):
        return "n=0"
    lo, hi = p["ci"]
    ci = f"[{lo:+.3f}, {hi:+.3f}]" if lo is not None else "[–]"
    return f"{p['diff']:+.3f} {ci} {p['wins']}/{p['ties']}/{p['losses']}"


def groups(pids, man):
    g = defaultdict(list)
    for p in pids:
        m = man[p]
        g[("tier", m["complexity"])].append(p)
        g[("type", m["type"])].append(p)
        g[("source", m["source"])].append(p)
    return g


def gkey(k):
    """tier (simple, medium, complex), then type, then source."""
    tiers = ("simple", "medium", "complex")
    return ({"tier": 0, "type": 1, "source": 2}[k[0]], tiers.index(k[1]) if k[1] in tiers else 0, k[1])


def val(c, key="v2"):
    return None if c is None or not c.get("deliverable") else c.get(key)


# ===================================================================================================== (a)
def part_a(root: Path, man: dict, out: dict) -> list:
    L = []
    recs = load(root / "dev" / f"{NOCTX}.jsonl")
    cand = candidates(root, NOCTX, recs)
    pids = sorted(cand)
    direct = load(LIVE / "llm_direct.jsonl")
    # A is LLM-direct's delivered draft: its DF-X v1 equals the record's (as delivered)
    a_match = sum(1 for p in pids if cand[p]["A"] and direct.get(p) and abs(
        (cand[p]["A"].get("v1") or -9) - ((direct[p].get("df_named") or {}).get("DF_X") or -8)) < 1e-9)
    infra = [p for p in pids if recs[p].get("infra_error") or recs[p].get("error")]
    rows = {}
    for p in pids:
        c = cand[p]
        ec = c["rec"].get("exemplar_c") or {}
        a, b, cc = val(c["A"]), val(c["B"]), val(c["C"])
        cp = b if b is not None else a                      # claude_pin; the draft itself when B is missing
        rows[p] = {"A": a, "B": b, "C": cc, "claude_pin": cp, "gated": cc if cc is not None else cp,
                   "A_v1": val(c["A"], "v1"), "cp_v1": val(c["B"], "v1") if b is not None else val(c["A"], "v1"),
                   "C_v1": val(c["C"], "v1"), "sim": ec.get("sim"), "cov": ec.get("coverage"),
                   "has_C": c["C"] is not None, "C_ok": cc is not None, "ex": ec.get("exemplar_id"),
                   "ex_source": (ec.get("exemplar") or {}).get("source"), "ex_type": (ec.get("exemplar") or {}).get("type"),
                   "C_sha": (c["C"] or {}).get("sha"), "B_missing": b is None,
                   "read": {k: c[k] for k in ("A", "B", "C")}}
        rows[p]["gated_v1"] = rows[p]["C_v1"] if cc is not None else rows[p]["cp_v1"]
    n = len(pids)
    L.append(f"### (a) claude_pin vs the gated copy C, dev_confirm90 (n={n}; A = LLM-direct's draft replayed, "
             f"its DF-X v1 equal to the LLM-direct record on {a_match}/{n}; run errors {len(infra)})")
    L.append("")
    nc = sum(r["has_C"] for r in rows.values())
    nok = sum(r["C_ok"] for r in rows.values())
    nb = sum(r["B_missing"] for r in rows.values())
    L.append(f"C drawn (gate passed) on {nc}/{n} pairs, deliverable {nok}; claude_pin missing (draft itself used) on "
             f"{nb}.")
    L.append("")
    L.append("| comparison | n | mean a | mean b | b - a [95% CI] W/T/L |")
    L.append("|---|---|---|---|---|")
    allp = pids
    comps = [("gated C rule - claude_pin (v2)", "claude_pin", "gated", allp),
             ("gated C rule - claude_pin (v1)", "cp_v1", "gated_v1", allp),
             ("claude_pin - LLM-direct draft A (v2)", "A", "claude_pin", allp),
             ("gated C rule - LLM-direct draft A (v2)", "A", "gated", allp)]
    hc = [p for p in pids if rows[p]["C_ok"]]
    comps.append(("C - claude_pin, pairs with C (v2)", "claude_pin", "C", hc))
    comps.append(("C - claude_pin, pairs with C (v1)", "cp_v1", "C_v1", hc))
    res = {}
    for name, ka, kb, ps in comps:
        pr = paired([rows[p][ka] for p in ps], [rows[p][kb] for p in ps])
        res[name] = pr
        L.append(f"| {name} | {pr['n']} | {f(pr.get('a'))} | {f(pr.get('b'))} | {fd(pr)} |")
    L.append("")
    L.append("By tier, type and source (v2; all pairs of the group; `with C` = gated and deliverable):")
    L.append("")
    L.append("| group | n | with C | claude_pin | gated | diff [95% CI] W/T/L | C vs claude_pin on the C pairs |")
    L.append("|---|---|---|---|---|---|---|")
    grp = groups(pids, man)
    gres = {}
    for key in sorted(grp, key=gkey):
        ps = grp[key]
        pr = paired([rows[p]["claude_pin"] for p in ps], [rows[p]["gated"] for p in ps])
        hc_ = [p for p in ps if rows[p]["C_ok"]]
        pc = paired([rows[p]["claude_pin"] for p in hc_], [rows[p]["C"] for p in hc_])
        gres[f"{key[0]}:{key[1]}"] = {"all": pr, "with_C": pc}
        L.append(f"| {key[0]} {key[1]} | {len(ps)} | {len(hc_)} | {f(pr.get('a'))} | {f(pr.get('b'))} | {fd(pr)} | "
                 f"{(f(pc.get('a')) + ' -> ' + f(pc.get('b'))) if pc.get('n') else '–'} |")
    L.append("")
    # query source x exemplar source on the C pairs
    L.append("C pairs by query source and exemplar source (v2, C vs claude_pin):")
    L.append("")
    L.append("| query source -> exemplar source | n | claude_pin | C | diff W/L |")
    L.append("|---|---|---|---|---|")
    ss = defaultdict(list)
    for p in hc:
        ss[(man[p]["source"], rows[p]["ex_source"])].append(p)
    for k in sorted(ss):
        ps = ss[k]
        pr = paired([rows[p]["claude_pin"] for p in ps], [rows[p]["C"] for p in ps])
        L.append(f"| {k[0]} -> {k[1]} | {pr['n']} | {f(pr['a'])} | {f(pr['b'])} | {pr['diff']:+.3f} "
                 f"{pr['wins']}/{pr['losses']} |")
    L.append("")
    out["a"] = {"n": n, "with_C": nc, "C_deliverable": nok, "A_matches_llm_direct": a_match, "errors": infra,
                "comparisons": res, "groups": gres,
                "pairs": {p: {k: v for k, v in r.items() if k != "read"} for p, r in rows.items()}}
    return L, rows, cand


# ===================================================================================================== sensitivity
def part_sens(root: Path, man: dict, rows: dict, out: dict) -> list:
    L = []
    off = load(root / "c_offline" / "c_offline.jsonl")
    if not off:
        return ["(no c_offline records)", ""]
    pids = sorted(rows)
    cs = {}
    same_sha = diff_sha = 0
    for p in pids:
        c = (off.get(p) or {}).get("C") or {}
        cs[p] = {"sim": c.get("sim"), "cov": c.get("coverage"), "gated": c.get("gated"),
                 "v2": (c.get("df") or {}).get("DF_X") if c.get("deliverable") else None,
                 "v1": (c.get("df") or {}).get("DF_X_v1") if c.get("deliverable") else None,
                 "sha": c.get("sha"), "proto": (off.get(p) or {}).get("C_proto") or {}}
        if rows[p]["C_sha"]:
            if rows[p]["C_sha"] == c.get("sha"):
                same_sha += 1
            else:
                diff_sha += 1
    L.append(f"### Threshold sensitivity (C at every similarity, scripts/r7/exemplar_c_offline.py; coverage >= 0.5; "
             f"the C drawn in (a) is the same file on {same_sha}/{same_sha + diff_sha} gated pairs)")
    L.append("")
    L.append("The threshold stays 0.6 (LLM_SPEC R1, chosen on these 90 pairs by the lens); it is confirmed on val, "
             "not re-tuned here.")
    L.append("")
    L.append("| sim >= | pairs with C | rule DF-X (v2) | claude_pin | rule - claude_pin [95% CI] W/T/L | rule (v1) | "
             "C vs claude_pin on the C pairs (v2) |")
    L.append("|---|---|---|---|---|---|---|")
    sens = {}
    for th in THETAS:
        use = {p: (cs[p]["v2"] is not None and cs[p]["sim"] is not None and cs[p]["sim"] >= th - 1e-12)
               for p in pids}
        rule = [cs[p]["v2"] if use[p] else rows[p]["claude_pin"] for p in pids]
        rule1 = [cs[p]["v1"] if use[p] else rows[p]["cp_v1"] for p in pids]
        pr = paired([rows[p]["claude_pin"] for p in pids], rule)
        hc = [p for p in pids if use[p]]
        pc = paired([rows[p]["claude_pin"] for p in hc], [cs[p]["v2"] for p in hc])
        sens[str(th)] = {"n_C": len(hc), "rule": pr, "rule_v1_mean": S.mean(x for x in rule1 if x is not None),
                         "C_pairs": pc}
        L.append(f"| {th:.2f} | {len(hc)} | {f(pr['b'])} | {f(pr['a'])} | {fd(pr)} | "
                 f"{S.mean(x for x in rule1 if x is not None):.3f} | {f(pc.get('a'))} -> {f(pc.get('b'))} "
                 f"({pc.get('wins')}/{pc.get('losses')}) |")
    L.append("")
    # below the gate: does the copy lose there?
    lo = [p for p in pids if cs[p]["v2"] is not None and cs[p]["sim"] is not None and cs[p]["sim"] < 0.55]
    pl = paired([rows[p]["claude_pin"] for p in lo], [cs[p]["v2"] for p in lo])
    L.append(f"Below sim 0.55 (n={pl['n']}): C {f(pl.get('b'))} vs claude_pin {f(pl.get('a'))}, C wins {pl.get('wins')}"
             f" / loses {pl.get('losses')}.")
    L.append("")
    # coherence step
    pr_ = [p for p in pids if cs[p]["proto"] and not cs[p]["proto"].get("same_as_C")]
    if pr_:
        pv = [((cs[p]["proto"].get("df") or {}).get("DF_X")) for p in pr_]
        pc = paired(pv, [cs[p]["v2"] for p in pr_])
        cr = [((cs[p]["proto"].get("df") or {}).get("crossings_cand")) for p in pr_]
        L.append(f"Coherence step of the matcher (module doc of n2s.transfer): it changes the device map on {len(pr_)} "
                 f"of the 90 transfers, all at sim {min(cs[p]['sim'] for p in pr_):.2f}-"
                 f"{max(cs[p]['sim'] for p in pr_):.2f}; C with it - C with the prototype map: {fd(pc)}. "
                 f"Pairs: {', '.join(pr_)}.")
        L.append("")
        out["coherence"] = {"pairs": pr_, "paired": pc, "proto_crossings": cr}
    out["sensitivity"] = sens
    out["below_055"] = pl
    out["c_offline_same_sha"] = [same_sha, same_sha + diff_sha]
    return L


# ===================================================================================================== (b)
def part_b(root: Path, man: dict, out: dict) -> list:
    L = []
    recs = load(root / "dev" / "llm_draft.jsonl")
    if not recs:
        return ["(no llm_draft records)"], {}
    cand = candidates(root, "llm_draft", recs)
    pids = sorted(cand)
    # the pilot's own A / B, by sha
    same_a = same_b = tot_b = 0
    for p in pids:
        pv = versions(LIVE / "llm_draft_loop" / p)
        pr = load(LIVE / "llm_draft_loop.jsonl").get(p) or {}
        pd = pr.get("draft") or {}
        if cand[p]["A"] and pd.get("A") in pv and pv[pd["A"]].get("sha") == cand[p]["A"]["sha"]:
            same_a += 1
        if pd.get("B") is not None or cand[p]["B"]:
            tot_b += 1
            if cand[p]["B"] and pd.get("B") in pv and pv[pd["B"]].get("sha") == cand[p]["B"]["sha"]:
                same_b += 1
    rows = {}
    for p in pids:
        c, r = cand[p], cand[p]["rec"]
        sel = r.get("selection") or {}
        sc = r.get("selection_c") or {}
        picks = sc.get("picks") or {}
        byidx = {c[k]["idx"]: val(c[k]) for k in ("A", "B", "C") if c[k]}
        ab = [val(c[k]) for k in ("A", "B") if val(c[k]) is not None]
        abc = [val(c[k]) for k in ("A", "B", "C") if val(c[k]) is not None]
        rows[p] = {"A": val(c["A"]), "B": val(c["B"]), "C": val(c["C"]),
                   "llm_draft": byidx.get(sel.get("version")),
                   "prefer_c": byidx.get((picks.get("prefer_c") or {}).get("version")),
                   "learned": byidx.get((picks.get("learned") or {}).get("version")),
                   "o2_ab": max(ab) if ab else None, "o2_abc": max(abc) if abc else None,
                   "win_prefer": (picks.get("prefer_c") or {}).get("winner"),
                   "win_learned": (picks.get("learned") or {}).get("winner"),
                   "win_ab": sel.get("winner"), "sim": (r.get("exemplar_c") or {}).get("sim"),
                   "has_C": c["C"] is not None and c["C"]["deliverable"]}
        x = rows[p]
        x["regret_ab"] = None if x["o2_ab"] is None or x["llm_draft"] is None else x["o2_ab"] - x["llm_draft"]
        x["regret_prefer"] = None if x["o2_abc"] is None or x["prefer_c"] is None else x["o2_abc"] - x["prefer_c"]
        x["regret_learned"] = None if x["o2_abc"] is None or x["learned"] is None else x["o2_abc"] - x["learned"]
    n = len(pids)
    nc = sum(r["has_C"] for r in rows.values())
    L.append(f"### (b) the probe30 pilot drafts: llm_draft vs llm_draft + C (n={n}; the pilot's A replayed "
             f"byte-identical on {same_a}/{n}, B on {same_b}/{tot_b}; C on {nc} pairs)")
    L.append("")
    L.append("| arm | DF-X (v2) | o2 best | regret (mean) | pairs with regret > 0.01 | picks C | picks A / B |")
    L.append("|---|---|---|---|---|---|---|")
    for arm, key, reg, best, win in (("llm_draft (A/B, learned)", "llm_draft", "regret_ab", "o2_ab", "win_ab"),
                                     ("llm_draft+C (prefer_c)", "prefer_c", "regret_prefer", "o2_abc", "win_prefer"),
                                     ("llm_draft+C_learned (learned over A, B, C)", "learned", "regret_learned",
                                      "o2_abc", "win_learned")):
        v = [rows[p][key] for p in pids]
        rg = [rows[p][reg] for p in pids if rows[p][reg] is not None]
        ws = [rows[p][win] for p in pids]
        L.append(f"| {arm} | {S.mean(x for x in v if x is not None):.3f} | "
                 f"{S.mean(rows[p][best] for p in pids if rows[p][best] is not None):.3f} | {S.mean(rg):.4f} | "
                 f"{sum(x > 0.01 for x in rg)} | {ws.count('C')} | {ws.count('A')} / {ws.count('B')} |")
    L.append("")
    L.append("| comparison | n | mean a | mean b | b - a [95% CI] W/T/L |")
    L.append("|---|---|---|---|---|")
    res = {}
    for name, ka, kb, ps in (("llm_draft+C (prefer_c) - llm_draft", "llm_draft", "prefer_c", pids),
                             ("llm_draft+C_learned - llm_draft", "llm_draft", "learned", pids),
                             ("prefer_c - learned (both with C)", "learned", "prefer_c", pids),
                             ("o2 over A, B, C - o2 over A, B", "o2_ab", "o2_abc", pids)):
        pr = paired([rows[p][ka] for p in ps], [rows[p][kb] for p in ps])
        res[name] = pr
        L.append(f"| {name} | {pr['n']} | {f(pr.get('a'))} | {f(pr.get('b'))} | {fd(pr)} |")
    L.append("")
    L.append("By tier, type and source (v2): llm_draft -> llm_draft+C (prefer_c) / llm_draft+C_learned:")
    L.append("")
    L.append("| group | n | with C | llm_draft | +C prefer_c | +C learned | prefer_c - llm_draft W/T/L |")
    L.append("|---|---|---|---|---|---|---|")
    gres = {}
    grp = groups(pids, man)
    for key in sorted(grp, key=gkey):
        ps = grp[key]
        pr = paired([rows[p]["llm_draft"] for p in ps], [rows[p]["prefer_c"] for p in ps])
        pl = paired([rows[p]["llm_draft"] for p in ps], [rows[p]["learned"] for p in ps])
        gres[f"{key[0]}:{key[1]}"] = {"prefer_c": pr, "learned": pl}
        L.append(f"| {key[0]} {key[1]} | {len(ps)} | {sum(rows[p]['has_C'] for p in ps)} | {f(pr.get('a'))} | "
                 f"{f(pr.get('b'))} | {f(pl.get('b'))} | {pr['diff']:+.3f} {pr['wins']}/{pr['ties']}/{pr['losses']} |")
    L.append("")
    out["b"] = {"n": n, "with_C": nc, "pilot_A_same": [same_a, n], "pilot_B_same": [same_b, tot_b],
                "comparisons": res, "groups": gres, "pairs": rows}
    return L, cand


# ===================================================================================================== readability
def part_read(cand_a: dict, cand_b: dict, out: dict) -> list:
    L = ["### Readability of C (pairs where C is deliverable; means; drawing checker of DF-X and compactness)", "",
         "| run | n | A crossings / bends / util | B crossings / bends / util | C crossings / bends / util |",
         "|---|---|---|---|---|"]
    res = {}
    for name, cand in (("(a) LLM-direct drafts", cand_a), ("(b) probe30 pilot drafts", cand_b)):
        ps = [p for p, c in cand.items() if c["C"] and c["C"]["deliverable"] and c["A"] and c["A"]["deliverable"]]
        cells = []
        r = {"n": len(ps)}
        for k in ("A", "B", "C"):
            vs = [cand[p][k] for p in ps if cand[p][k] and cand[p][k]["deliverable"]]
            m = {q: (S.mean(v[q] for v in vs if v.get(q) is not None) if vs else None)
                 for q in ("crossings", "bends", "util")}
            r[k] = {**m, "n": len(vs)}
            cells.append(" / ".join(f(m[q], 2) for q in ("crossings", "bends", "util")) + f" (n={len(vs)})")
        res[name] = r
        L.append(f"| {name} | {len(ps)} | " + " | ".join(cells) + " |")
    L.append("")
    out["readability"] = res
    return L


def part_copy(root: Path, man: dict, rows_a: dict, out: dict) -> list:
    recs = load(root / "dev" / "exemplar_copy.jsonl")
    if not recs:
        return ["(no exemplar_copy records)"]
    pids = sorted(rows_a)
    v = {p: (((recs.get(p) or {}).get("df_named") or {}).get("DF_X") if (recs.get(p) or {}).get("deliverable")
             else 0.0) for p in pids}
    how = defaultdict(int)
    for p in pids:
        how[(recs.get(p) or {}).get("delivered_from")] += 1
    L = [f"### exemplar_copy (LLM-free: C when gated and deliverable, else the rules engine; n={len(pids)}; "
         f"delivered from {dict(how)})", "",
         "| comparison | n | mean a | mean b | b - a [95% CI] W/T/L |", "|---|---|---|---|---|"]
    res = {}
    for name, ka in (("exemplar_copy - claude_pin", "claude_pin"), ("exemplar_copy - LLM-direct draft A", "A"),
                     ("exemplar_copy - gated C rule", "gated")):
        pr = paired([rows_a[p][ka] for p in pids], [v[p] for p in pids])
        res[name] = pr
        L.append(f"| {name} | {pr['n']} | {f(pr.get('a'))} | {f(pr.get('b'))} | {fd(pr)} |")
    L.append("")
    out["exemplar_copy"] = {"delivered_from": dict(how), "comparisons": res,
                            "mean": S.mean(v.values()), "pairs": v}
    return L


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", default=str(ROOT / "runs/r1"))
    ap.add_argument("--out", default="")
    a = ap.parse_args(argv)
    root = Path(a.root)
    man = manifest()
    out: dict = {}
    L, rows_a, cand_a = part_a(root, man, out)
    L += part_sens(root, man, rows_a, out)
    Lb, cand_b = part_b(root, man, out)
    L += Lb
    L += part_read(cand_a, cand_b, out)
    L += part_copy(root, man, rows_a, out)
    print("\n".join(L))
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(out, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
