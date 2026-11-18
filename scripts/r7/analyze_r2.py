"""R2 / R4 offline numbers (LLM_SPEC; no model call): B vs B' vs B + R4 vs B' + R4, the selection policies for B', the
rule against the official drawing, and R4's effect on candidate C.

Inputs: <root>/noctx/mirror_offline.jsonl and <root>/pilot/mirror_offline.jsonl (scripts/r7/mirror_offline.py on
LLM-direct's 90 drafts and on the probe30 pilot drafts). A candidate that is missing or not deliverable falls back as
the pipeline would: B' -> B -> the draft A; B + R4 -> A; B' + R4 -> B + R4 -> A.
Paired bootstrap 95% CI (2000 resamples, seed 0); W/T/L at |d| > 1e-9. Selection: the reference-free selection score
(drivers.score_version as the run used it) over the candidates named, ties to the earlier version.

Usage: python scripts/r7/analyze_r2.py [--root runs/r2] [--out results/r7/r2_mirror_r4.json] > tables.md
"""
from __future__ import annotations

import argparse
import json
import random
import statistics as S
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EPS = 1e-9
TERMS = ("orient_inv", "pair_recall", "label_f1", "port_side", "row_ari", "col_ari", "tau_x_abs", "tau_y_pos")
FALLBACK = {"A": (), "B": ("A",), "Bm": ("B", "A"), "B4": ("A",), "Bm4": ("B4", "A"), "C4": ()}
NAMES = {"A": "A (draft)", "B": "B (claude_pin)", "Bm": "B'", "B4": "B + R4", "Bm4": "B' + R4"}


def load(p: Path) -> dict:
    out = {}
    if p.exists():
        for line in p.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                out[r["pair"]] = r
    return out


def boot(d, n=2000, seed=0):
    if len(d) < 3:
        return (None, None)
    rng = random.Random(seed)
    ms = sorted(sum(d[rng.randrange(len(d))] for _ in d) / len(d) for _ in range(n))
    return (round(ms[int(0.025 * n)], 4), round(ms[int(0.975 * n)], 4))


def wtl(d):
    return sum(x > EPS for x in d), sum(abs(x) <= EPS for x in d), sum(x < -EPS for x in d)


def ok(v):
    return bool(v) and v.get("deliverable") and v.get("v2") is not None


def eff(r, tag):
    """The candidate the pipeline would deliver as `tag` (fallbacks as the module doc)."""
    V = r.get("variants") or {}
    for t in (tag,) + FALLBACK[tag]:
        if ok(V.get(t)):
            return V[t]
    return None


def paired(rows, fa, fb, key="v2"):
    d, a_, b_ = [], [], []
    for r in rows:
        x, y = fa(r), fb(r)
        if x is None or y is None or x.get(key) is None or y.get(key) is None:
            continue
        a_.append(x[key])
        b_.append(y[key])
        d.append(y[key] - x[key])
    if not d:
        return {"n": 0}
    lo, hi = boot(d)
    w, t, l_ = wtl(d)
    return {"n": len(d), "a": round(S.mean(a_), 4), "b": round(S.mean(b_), 4), "d": round(S.mean(d), 4),
            "ci": [lo, hi], "wtl": [w, t, l_]}


def fmt(p):
    if not p.get("n"):
        return "n=0"
    return (f"n={p['n']} {p['a']:.3f} -> {p['b']:.3f}: {p['d']:+.4f} [{p['ci'][0]:+.4f}, {p['ci'][1]:+.4f}] "
            f"{p['wtl'][0]}/{p['wtl'][1]}/{p['wtl'][2]}")


def select(r, tags):
    """The candidate the selection score picks among `tags` (deliverable, score not None; ties to the earlier
    version); None without one."""
    V = r.get("variants") or {}
    pool = {}
    for t in tags:
        v = V.get(t)
        if ok(v) and v.get("sel") is not None:
            pool.setdefault(v["idx"], v)
    if not pool:
        return None
    return max(pool.values(), key=lambda v: (v["sel"], -v["idx"]))


def prefer_c(r, tags):
    V = r.get("variants") or {}
    c = V.get("C4")
    if (r.get("C") or {}).get("gated") and ok(c):
        return c
    return select(r, tags)


def section(name, rows, out):
    print(f"\n## {name} (n={len(rows)})\n")
    res = out.setdefault(name, {})
    sha = Counter((r.get("A_sha_ok"), r.get("B_sha_ok")) for r in rows)
    print(f"- re-staging: draft sha equal to the run's / B sha equal to the run's: {dict(sha)}")
    errs = [r["pair"] for r in rows if r.get("error")]
    if errs:
        print(f"- errors: {errs}")
    nd = {t: sum(1 for r in rows if ok((r.get("variants") or {}).get(t))) for t in NAMES}
    print(f"- deliverable: {nd}")
    fl = [r for r in rows if (r.get("findings") or {}).get("B", {}).get("applied")]
    nfl = [len(r["findings"]["B"]["applied"]) for r in rows if r.get("findings", {}).get("B")]
    nfind = [len(r["findings"]["B"]["findings"]) for r in rows if r.get("findings", {}).get("B")]
    ncf = [len(r["findings"]["B"]["conflicts"]) for r in rows if r.get("findings", {}).get("B")]
    il = [len(r.get("internal_labels") or []) for r in rows]
    print(f"- B' changes {len(fl)} pairs; findings {sum(nfind)} (conflicts not flipped {sum(ncf)}), devices flipped "
          f"{sum(nfl)} (mean {S.mean(nfl) if nfl else 0:.2f} per pair)")
    print(f"- R4 changes {sum(1 for x in il if x)} pairs; internal label nets wired {sum(il)}")
    res["counts"] = {"deliverable": nd, "pairs_B_prime_changes": len(fl), "findings": sum(nfind),
                     "conflicts": sum(ncf), "flipped": sum(nfl), "pairs_R4_changes": sum(1 for x in il if x),
                     "internal_nets": sum(il)}
    print("\n| comparison | DF-X v2 | DF-X v1 |\n|---|---|---|")
    comps = [("B", "Bm"), ("B", "B4"), ("B", "Bm4"), ("Bm", "Bm4"), ("B4", "Bm4"), ("A", "B"), ("A", "Bm4")]
    for a, b in comps:
        p2 = paired(rows, lambda r, a=a: eff(r, a), lambda r, b=b: eff(r, b))
        p1 = paired(rows, lambda r, a=a: eff(r, a), lambda r, b=b: eff(r, b), key="v1")
        res[f"{b}-{a}"] = {"v2": p2, "v1": p1}
        print(f"| {NAMES[b]} - {NAMES[a]} | {fmt(p2)} | {fmt(p1)} |")
    print("\nPer term (pairs where both define the term):\n")
    print("| term | " + " | ".join(f"{NAMES[b]} - {NAMES[a]}" for a, b in (("B", "Bm"), ("B", "B4"), ("B", "Bm4")))
          + " |\n|---|---|---|---|")
    for t in TERMS + ("crossings", "bends", "util"):
        cells = []
        for a, b in (("B", "Bm"), ("B", "B4"), ("B", "Bm4")):
            p = paired(rows, lambda r, a=a: eff(r, a), lambda r, b=b: eff(r, b), key=t)
            res.setdefault("terms", {})[f"{t}:{b}-{a}"] = p
            cells.append(f"{p['a']:.3f} -> {p['b']:.3f} ({p['d']:+.4f}; {p['wtl'][0]}/{p['wtl'][2]})"
                         if p.get("n") else "n=0")
        print(f"| {t} | " + " | ".join(cells) + " |")
    # readability of the candidates themselves (deliverable versions)
    print("\nReadability (mean over the pairs where the candidate is deliverable; complex in brackets):\n")
    print("| candidate | crossings | bends | util |\n|---|---|---|---|")
    for t in ("A", "B", "Bm", "B4", "Bm4", "C4"):
        vs = [(r, (r.get("variants") or {}).get(t)) for r in rows]
        vs = [(r, v) for r, v in vs if ok(v)]
        if not vs:
            continue
        m = lambda k, cx=None: S.mean([v[k] for r, v in vs if v.get(k) is not None and (cx is None or r.get("complexity") == cx)] or [float("nan")])  # noqa: E731
        res.setdefault("readability", {})[t] = {k: round(m(k), 3) for k in ("crossings", "bends", "util")}
        print(f"| {NAMES.get(t, t)} (n={len(vs)}) | {m('crossings'):.2f} ({m('crossings', 'complex'):.2f}) | "
              f"{m('bends'):.1f} ({m('bends', 'complex'):.1f}) | {m('util'):.3f} |")
    # groups
    print("\nBy group, B' + R4 - B and B' - B (DF-X v2):\n")
    print("| group | n | B' - B | B + R4 - B | B' + R4 - B |\n|---|---|---|---|---|")
    for key in ("complexity", "type", "source"):
        g = defaultdict(list)
        for r in rows:
            g[r.get(key)].append(r)
        for k_, rr in sorted(g.items(), key=lambda kv: str(kv[0])):
            cells = []
            for b in ("Bm", "B4", "Bm4"):
                p = paired(rr, lambda r: eff(r, "B"), lambda r, b=b: eff(r, b))
                res.setdefault("groups", {})[f"{key}={k_}:{b}-B"] = p
                cells.append(f"{p['d']:+.4f} [{p['ci'][0]}, {p['ci'][1]}] {p['wtl'][0]}/{p['wtl'][2]}"
                             if p.get("n") and p["ci"][0] is not None else
                             (f"{p['d']:+.4f} {p['wtl'][0]}/{p['wtl'][2]}" if p.get("n") else "-"))
            print(f"| {key}={k_} | {len(rr)} | " + " | ".join(cells) + " |")
    # the rule against the official drawing
    print("\nThe rule against the official drawing (findings on B = the flips of B'; every ruled pair on B):\n")
    print("| set | relation | n | official as the rule asks | official the other facing | official same side | "
          "official not one row pair |\n|---|---|---|---|---|---|---|")
    acc = res.setdefault("rule_vs_official", {})
    for setname, getter in (("flagged", lambda r: r["findings"]["B"]["findings"]),
                            ("all ruled", lambda r: r["findings"]["B"]["ruled_vs_official"])):
        by = defaultdict(Counter)
        for r in rows:
            if not (r.get("findings") or {}).get("B"):
                continue
            for f in getter(r):
                o = f["official"]
                cat = "right" if o == f["want"] else "other_facing" if o in ("inward", "outward") else \
                    "same" if o == "same" else "not_row"
                by[f["relation"]][cat] += 1
                by["all"][cat] += 1
        for rel in ("all", "gate+channel", "gate", "cross_coupled", "channel"):
            c = by.get(rel, Counter())
            n = sum(c.values())
            if not n:
                continue
            acc[f"{setname}:{rel}"] = dict(c)
            row = n - c["not_row"]
            print(f"| {setname} | {rel} | {n} | {c['right']} ({100 * c['right'] / max(1, row):.0f}% of row pairs) | "
                  f"{c['other_facing']} | {c['same']} | {c['not_row']} |")
    # drawn style of the flagged pairs
    ds = Counter(f["drawn"] for r in rows if (r.get("findings") or {}).get("B") for f in r["findings"]["B"]["findings"])
    print(f"\n- flagged pairs as drawn: {dict(ds)}")
    # selection policies
    print("\nSelection (selection score over the candidates; ties to the earlier version):\n")
    print("| policy | candidates | DF-X v2 | vs {A, B} | picks |\n|---|---|---|---|---|")
    pol = [("as R1 (no B')", ("A", "B")), ("B' replaces B", ("A", "Bm")), ("B' as extra candidate", ("A", "B", "Bm")),
           ("R4, no B'", ("A", "B4")), ("R4, B' replaces B", ("A", "Bm4")), ("R4, B' extra", ("A", "B4", "Bm4"))]
    base = lambda r: select(r, ("A", "B"))   # noqa: E731
    for name, tags in pol:
        p = paired(rows, base, lambda r, tags=tags: select(r, tags))
        picks = Counter()
        for r in rows:
            v = select(r, tags)
            if v is None:
                picks["none"] += 1
                continue
            V = r["variants"]
            picks[next(t for t in tags if V.get(t) and V[t]["idx"] == v["idx"])] += 1
        res.setdefault("selection", {})[name] = {**p, "picks": dict(picks)}
        print(f"| {name} | {', '.join(tags)} | {p.get('b', float('nan')):.4f} | {fmt(p)} | {dict(picks)} |")
    # with candidate C (prefer_c, the C arms' policy): R1's C vs C drawn now (R4)
    cs = [r for r in rows if (r.get("C") or {}).get("gated")]
    if cs:
        same = sum(1 for r in cs if (r["C"].get("sha_same_as_run")))
        dd = [r["variants"]["C4"]["v2"] - r["C_run"]["v2"] for r in cs
              if ok((r.get("variants") or {}).get("C4")) and (r.get("C_run") or {}).get("v2") is not None]
        res["C_R4"] = {"gated": len(cs), "same_file": same, "d": round(S.mean(dd), 4) if dd else None,
                       "changed": sum(abs(x) > EPS for x in dd)}
        print(f"\n- candidate C (gated on {len(cs)} pairs): the same file as R1's on {same}; DF-X C(R4) - C(R1) "
              f"{S.mean(dd) if dd else 0:+.4f} (changed on {sum(abs(x) > EPS for x in dd)})")
        print("\n| prefer_c (C, else the A / B choice) | DF-X v2 | vs R1's prefer_c over (A, B) |\n|---|---|---|")
        b0 = lambda r: prefer_c(r, ("A", "B"))   # noqa: E731
        for name, tags in (("A, B (R1)", ("A", "B")), ("A, B' + R4", ("A", "Bm4")), ("A, B + R4, B' + R4", ("A", "B4", "Bm4"))):
            p = paired(rows, b0, lambda r, tags=tags: prefer_c(r, tags))
            res.setdefault("prefer_c", {})[name] = p
            print(f"| {name} | {p.get('b', float('nan')):.4f} | {fmt(p)} |")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", default=str(ROOT / "runs/r2"))
    ap.add_argument("--out", default=str(ROOT / "results/r7/r2_mirror_r4.json"))
    a = ap.parse_args(argv)
    out: dict = {"generated_by": "scripts/r7/analyze_r2.py"}
    for name, sub in (("LLM-direct drafts, dev_confirm90", "noctx"), ("probe30 pilot drafts", "pilot")):
        rows = list(load(Path(a.root) / sub / "mirror_offline.jsonl").values())
        if rows:
            section(name, sorted(rows, key=lambda r: r["pair"]), out)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, indent=1, default=str) + "\n")
    print(f"\n(wrote {a.out})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
