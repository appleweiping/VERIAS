"""Analysis of the I5 E1 factorial (WP-F; I5 §8.0, §8.2). Reads run_factorial.py JSONL, writes a text report and a JSON
summary next to it.

Outcome rules (fixed in advance, I5 §8.0):
  * a cell passes iff its gate passed at some rung: the certificate (`cert_ok`) where WP-C's verifier ran, else the
    round-2 gate (`exact_topo`; the report says which gate was used); a failed / timed-out / errored cell is an ITT
    failure;
  * the per-circuit effect of a contrast a vs b is d = log((1 + X_a) / (1 + X_b)) on crossings X; GMR = exp(mean d)
    with a circuit-bootstrap 95% CI (B = 10,000, seed 0), Wilcoxon signed-rank and the Hodges-Lehmann estimate;
  * ITT: a failure ranks worst within its circuit (Wilcoxon on the ITT ranks); bounds impute failures as X = 0 and as
    the circuit's maximum X over all cells; the complete case is reported with its excluded share, never alone.
Primary family (Holm over 3): H1 router anchor vs external (libavoid, else elk_ia) at P=anchor, O=heuristic+local,
stub/terminal; H2 placement anchor vs elk at R=anchor, O=heuristic+local; H3 orientation heuristic+local vs none at
P=anchor, R=anchor. Shapley over F = {P: elk -> anchor, O: none -> heuristic+local, R: external -> anchor} with
v(S) = mean log1p X (ITT bounds), plus the self-ablation variant (R reference = blind0). Noise band from the repeats:
identical-drawing rate and the 95th percentile of |Delta X|; contrasts whose HL estimate lies inside the band are
labelled 'unresolved'.
Usage: python scripts/analyze_factorial.py <factorial.jsonl> [--b 10000]
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

FAIL = None


def load(path):
    rows = []
    for ln in Path(path).read_text().splitlines():
        if ln.strip():
            rows.append(json.loads(ln))
    return rows


def passed(r, gate):
    if r.get("error") or r.get("timeout"):
        return False
    return bool(r.get("cert_ok")) if gate == "cert" else bool(r.get("exact_topo"))


def cell_table(rows, gate, repeat=0):
    """{(P, O, R, rails, ports, L, seed): {circuit: X or FAIL}} for one repeat."""
    tab = defaultdict(dict)
    for r in rows:
        if r.get("repeat", 0) != repeat or "O" not in r:
            continue
        key = (r["P"], r["O"], r["R"], r.get("rep_rails"), r.get("rep_ports"), r.get("L"), r.get("seed", 0))
        tab[key][r["id"]] = r.get("crossings") if passed(r, gate) else FAIL
    return tab


def circuit_max(rows):
    m = defaultdict(int)
    for r in rows:
        if r.get("crossings") is not None:
            m[r["id"]] = max(m[r["id"]], r["crossings"])
    return m


def hodges_lehmann(d):
    d = np.asarray(d, float)
    if len(d) == 0:
        return float("nan")
    w = [(d[i] + d[j]) / 2 for i in range(len(d)) for j in range(i, len(d))]
    return float(np.median(w))


def wilcoxon_p(d):
    try:
        from scipy.stats import wilcoxon
        d = [x for x in d if x != 0]
        if len(d) < 1:
            return 1.0
        return float(wilcoxon(d).pvalue)
    except Exception:  # noqa: BLE001
        return float("nan")


def bootstrap_gmr(d, B=10000, seed=0):
    d = np.asarray(d, float)
    if len(d) == 0:
        return (float("nan"),) * 3
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(d), size=(B, len(d)))
    means = d[idx].mean(axis=1)
    return float(math.exp(d.mean())), float(math.exp(np.percentile(means, 2.5))), float(math.exp(np.percentile(means, 97.5)))


def contrast(tab, ka, kb, cmax, B):
    """ITT contrast of cell ka vs kb over the circuits present in both."""
    A, Bc = tab.get(ka, {}), tab.get(kb, {})
    ids = sorted(set(A) & set(Bc))
    if not ids:
        return None
    out = {"n": len(ids), "fail_a": sum(A[i] is FAIL for i in ids), "fail_b": sum(Bc[i] is FAIL for i in ids)}
    cc = [math.log((1 + A[i]) / (1 + Bc[i])) for i in ids if A[i] is not FAIL and Bc[i] is not FAIL]
    out["complete_n"] = len(cc)
    out["excluded_share"] = round(1 - len(cc) / len(ids), 3)
    gmr = bootstrap_gmr(cc, B)
    out.update(gmr_cc=gmr[0], gmr_cc_lo=gmr[1], gmr_cc_hi=gmr[2], hl_cc=hodges_lehmann(cc))
    # ITT ranks: a failure is worse than every finite outcome (infinite crossings); ties of two failures are 0
    big = max([abs(x) for x in cc] + [1.0]) + 1.0
    itt = []
    for i in ids:
        a, b = A[i], Bc[i]
        if a is FAIL and b is FAIL:
            itt.append(0.0)
        elif a is FAIL:
            itt.append(big)
        elif b is FAIL:
            itt.append(-big)
        else:
            itt.append(math.log((1 + a) / (1 + b)))
    out["p_wilcoxon_itt"] = wilcoxon_p(itt)
    for name, imp in (("lo", lambda i: 0), ("hi", lambda i: cmax.get(i, 0))):
        dd = [math.log((1 + (imp(i) if A[i] is FAIL else A[i])) / (1 + (imp(i) if Bc[i] is FAIL else Bc[i]))) for i in ids]
        g = bootstrap_gmr(dd, B)
        out[f"gmr_itt_{name}"] = g[0]
        out[f"gmr_itt_{name}_ci"] = [g[1], g[2]]
    return out


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, run = [0.0] * len(ps), 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - r) * ps[i]))
        adj[i] = run
    return adj


def shapley(tab, levels, cmax, base_key):
    """levels: {factor: (reference value, anchor value)}; base_key: dict of the other fixed key fields."""
    fac = list(levels)

    def key_of(S):
        k = dict(base_key)
        for f in fac:
            k[f] = levels[f][1] if f in S else levels[f][0]
        return (k["P"], k["O"], k["R"], k["rails"], k["ports"], k["L"], k["seed"])
    keys = {S: key_of(S) for r in range(len(fac) + 1) for S in itertools.combinations(fac, r)}
    ids = set.intersection(*[set(tab.get(k, {})) for k in keys.values()]) if keys else set()
    if not ids:
        return None
    out = {"n": len(ids)}
    for bound in ("lo", "hi"):
        def v(S):
            vals = []
            for i in ids:
                x = tab[keys[tuple(sorted(S, key=fac.index))]][i]
                if x is FAIL:
                    x = 0 if bound == "lo" else cmax.get(i, 0)
                vals.append(math.log1p(x))
            return float(np.mean(vals))
        n = len(fac)
        phi = {}
        for f in fac:
            others = [g for g in fac if g != f]
            s = 0.0
            for r in range(n):
                for S in itertools.combinations(others, r):
                    w = math.factorial(r) * math.factorial(n - r - 1) / math.factorial(n)
                    s += w * (v(S + (f,)) - v(S))
            phi[f] = s
        gap = v(()) - v(tuple(fac))
        out[bound] = {"v_ref": v(()), "v_anchor": v(tuple(fac)), "phi": phi,
                      "share": {f: (-phi[f] / gap if gap else float("nan")) for f in fac}}
    return out


def noise_band(rows):
    by = defaultdict(dict)
    for r in rows:
        if "O" not in r or r.get("error"):
            continue
        key = (r["id"], r["P"], r["O"], r["R"], r.get("rep_rails"), r.get("rep_ports"), r.get("L"), r.get("seed", 0))
        by[key][r.get("repeat", 0)] = r
    same = tot = 0
    dx = []
    for reps in by.values():
        if 0 in reps and 1 in reps:
            tot += 1
            same += reps[0].get("draw_hash") == reps[1].get("draw_hash")
            if reps[0].get("crossings") is not None and reps[1].get("crossings") is not None:
                dx.append(abs(reps[0]["crossings"] - reps[1]["crossings"]))
    return {"pairs": tot, "identical": same, "dx_p95": float(np.percentile(dx, 95)) if dx else None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("jsonl")
    ap.add_argument("--b", type=int, default=10000)
    a = ap.parse_args()
    rows = load(a.jsonl)
    gate = "cert" if any(r.get("cert_ok") is not None for r in rows) else "r2"
    tab = cell_table(rows, gate)
    cmax = circuit_max(rows)
    ext = "libavoid" if any(k[2] == "libavoid" for k in tab) else "elk_ia"
    ext_rep = ("stub", "terminal") if ext == "libavoid" else ("free", "terminal")
    H = {
        "H1_router": (("anchor", "heuristic+local", "anchor", "stub", "terminal", "none", 0),
                      ("anchor", "heuristic+local", ext, *ext_rep, "none", 0)),
        "H2_placement": (("anchor", "heuristic+local", "anchor", "stub", "terminal", "none", 0),
                         ("elk", "heuristic+local", "anchor", "stub", "terminal", "none", 0)),
        "H3_orientation": (("anchor", "heuristic+local", "anchor", "stub", "terminal", "none", 0),
                           ("anchor", "none", "anchor", "stub", "terminal", "none", 0)),
    }
    res = {"gate": gate, "external_router": ext, "n_rows": len(rows),
           "n_failed_rows": sum(1 for r in rows if "O" in r and not passed(r, gate)),
           "n_timeouts": sum(1 for r in rows if r.get("timeout"))}
    ps = []
    for name, (ka, kb) in H.items():
        c = contrast(tab, ka, kb, cmax, a.b)
        res[name] = c
        ps.append(c["p_wilcoxon_itt"] if c else 1.0)
    for name, p in zip(H, holm(ps)):
        if res[name]:
            res[name]["p_holm"] = p
    nb = noise_band(rows)
    res["noise_band"] = nb
    for name in H:
        c = res[name]
        if c and nb["dx_p95"] is not None:
            c["unresolved"] = abs(c["hl_cc"]) <= math.log1p(nb["dx_p95"]) if not math.isnan(c["hl_cc"]) else True
    fixed = {"rails": "stub", "ports": "terminal", "L": "none", "seed": 0}
    res["shapley"] = shapley(tab, {"P": ("elk", "anchor"), "O": ("none", "heuristic+local"), "R": (ext, "anchor")},
                             cmax, fixed)
    res["shapley_self_ablation"] = shapley(tab, {"P": ("elk", "anchor"), "O": ("none", "heuristic+local"),
                                                 "R": ("blind0", "anchor")}, cmax, fixed)
    # pass rates per cell
    res["cells"] = {"|".join(map(str, k)): {"n": len(v), "pass": sum(x is not FAIL for x in v.values())}
                    for k, v in sorted(tab.items(), key=lambda kv: str(kv[0]))}
    out = Path(a.jsonl).with_suffix(".analysis.json")
    out.write_text(json.dumps(res, indent=1, default=str))
    lines = [f"factorial analysis of {a.jsonl}: gate={gate} external={ext} rows={len(rows)} "
             f"failed={res['n_failed_rows']} timeouts={res['n_timeouts']}"]
    for name in H:
        c = res[name]
        if not c:
            lines.append(f"{name}: no common circuits")
            continue
        lines.append(f"{name}: n={c['n']} fail a/b={c['fail_a']}/{c['fail_b']} complete={c['complete_n']} "
                     f"(excluded {c['excluded_share']}) GMR_cc={c['gmr_cc']:.3f} [{c['gmr_cc_lo']:.3f}, {c['gmr_cc_hi']:.3f}] "
                     f"ITT bounds GMR {c['gmr_itt_lo']:.3f}..{c['gmr_itt_hi']:.3f} p_ITT={c['p_wilcoxon_itt']:.4g} "
                     f"p_Holm={c.get('p_holm', float('nan')):.4g}" + (" UNRESOLVED (noise band)" if c.get("unresolved") else ""))
    lines.append(f"noise band: {nb}")
    for tag in ("shapley", "shapley_self_ablation"):
        s = res[tag]
        if s:
            lines.append(f"{tag}: n={s['n']} shares lo={json.dumps(s['lo']['share'])} hi={json.dumps(s['hi']['share'])}")
    rep = Path(a.jsonl).with_suffix(".analysis.txt")
    rep.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
