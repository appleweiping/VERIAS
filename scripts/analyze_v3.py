"""Round-3 analysis for WP-I (I8 §4.13 "X1-X8 tables"; plan §4.5 statistics policy; prereg/NSX_v1.md §6, §8).

Subcommands
  nsx-dev    ingest the NSX-dev pools (P0, and NSX-dev-B once drawn) through the PDK-to-primitive converter, apply the
             automatic reference-acceptance rule (METHOD_V3 §4.4) and list designer-mirrored pairs; writes
             nsx_dev.manifest.json / nsx_dev.rejects.json / nsx_dev_report.json. Never opens NSX-v1 cells.
  gold       MP gold inventory (METHOD_V3 §4.2 MP panel): ALIGN .const.json pairs mapped to benchmark items, LTspice and
             NSX-dev designer-mirrored pairs, with the P0 / m3-split T-C assignment; writes mp_gold.json.
  agreement  designer-agreement metrics of saved drawings (.drawio) against the reference drawings of a set: tau_x,
             tau_y, tau (Kendall tau-b, own-slot chance 0) with its own-slot permutation p-value, row/column ARI,
             mirrored-pair F1 (pin geometry vs gold), terminal-order agreement, legacy ref_agree + kappa, and the
             content-free baselines; one JSON row per (circuit, method).
  table      per-method summary of result rows: means with (author-)clustered percentile bootstrap CIs (10,000),
             sign-flip permutation tests of paired differences against a control (one-sided or two-sided), Holm over
             the family, TOST equivalence at a margin; prints Markdown.

Statistics (plan §4.5): unit = circuit (cell; clustered by author/project on NSX); estimands are means; percentile
bootstrap by cluster; paired sign-flip permutation on the mean (clusters flipped together); Holm within a family;
TOST = two one-sided tests at alpha each. Failures are handled by the caller's ITT rule (rows carry them).

Usage (server):
  PYTHONPATH=src:scripts python scripts/analyze_v3.py nsx-dev --out r3/wp/DATA/out
  PYTHONPATH=src:scripts python scripts/analyze_v3.py agreement --set ltspice --artifacts runs/D3_lt/artifacts \
      --methods elk__elk,agent_labels__claude-sonnet-5 --out agreement_lt.jsonl
  PYTHONPATH=src:scripts python scripts/analyze_v3.py table rows.jsonl --metric tau --control rules --tost 0.10
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


# ----------------------------------------------------------------------------------------------- statistics
def _clusters(values, clusters):
    if clusters is None:
        return [[v] for v in values]
    groups: dict = {}
    for v, c in zip(values, clusters):
        groups.setdefault(c, []).append(v)
    return [groups[k] for k in sorted(groups, key=str)]


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def bootstrap_ci(values, clusters=None, n=10000, seed=0, level=0.95):
    """Percentile bootstrap CI of the mean, resampling clusters (circuits, or authors on NSX) with replacement."""
    vals = [v for v in values if v is not None]
    cl = None if clusters is None else [c for v, c in zip(values, clusters) if v is not None]
    groups = _clusters(vals, cl)
    if not groups:
        return (None, None)
    rng = random.Random(seed)
    stats = []
    k = len(groups)
    for _ in range(n):
        s = c = 0
        for _ in range(k):
            g = groups[rng.randrange(k)]
            s += sum(g)
            c += len(g)
        stats.append(s / c)
    stats.sort()
    lo = stats[int(math.floor((1 - level) / 2 * n))]
    hi = stats[min(n - 1, int(math.ceil((1 + level) / 2 * n)) - 1)]
    return (lo, hi)


def signflip_test(diffs, clusters=None, n=10000, seed=0, alternative="greater"):
    """Sign-flip permutation test of mean(diffs) = 0; clusters flip together. alternative: greater | less |
    two-sided. Returns (observed mean, p)."""
    vals = [d for d in diffs if d is not None]
    cl = None if clusters is None else [c for d, c in zip(diffs, clusters) if d is not None]
    groups = [sum(g) for g in _clusters(vals, cl)]
    N = len(vals)
    if not N:
        return (None, None)
    obs = sum(groups) / N
    rng = random.Random(seed)
    ge = 0
    for _ in range(n):
        s = sum(g if rng.random() < 0.5 else -g for g in groups) / N
        if alternative == "greater":
            ge += s >= obs - 1e-12
        elif alternative == "less":
            ge += s <= obs + 1e-12
        else:
            ge += abs(s) >= abs(obs) - 1e-12
    return (obs, (ge + 1) / (n + 1))


def holm(pvals: dict) -> dict:
    """Holm-adjusted p-values of a family {name: p}."""
    items = sorted((p, k) for k, p in pvals.items() if p is not None)
    m = len(items)
    out, run = {}, 0.0
    for i, (p, k) in enumerate(items):
        run = max(run, min(1.0, (m - i) * p))
        out[k] = run
    return out


def tost(diffs, margin, clusters=None, n=10000, seed=0, alpha=0.05):
    """Equivalence of mean(diffs) to 0 within +-margin: two one-sided sign-flip tests on diffs + margin (> 0) and
    diffs - margin (< 0). Returns {'p_lower', 'p_upper', 'p', 'equivalent'}."""
    lo = [None if d is None else d + margin for d in diffs]
    hi = [None if d is None else d - margin for d in diffs]
    _, p1 = signflip_test(lo, clusters, n, seed, "greater")
    _, p2 = signflip_test(hi, clusters, n, seed + 1, "less")
    p = max(p1, p2) if (p1 is not None and p2 is not None) else None
    return {"p_lower": p1, "p_upper": p2, "p": p, "equivalent": p is not None and p < alpha}


# ----------------------------------------------------------------------------------------------- subcommands
def cmd_nsx_dev(a):
    from n2s import datasets as D
    pools = tuple(p.strip() for p in a.pools.split(","))
    items, rej = D.nsx_dev(pools=pools, with_rejects=True, opaque=True)
    out = Path(a.out)
    D.write_manifest("nsx_dev", items, rej, out)
    rows = []
    for it in items:
        rec = {"id": it["id"], "pool": it["pool"], "split": it["split"], "pdk": it["pdk"], "tier": it["tier"],
               "hier": it["hier"], "n_dev": len(it["circuit"].devices), "ingest_ok": it["ingest_ok"],
               "unconverted": it["convert_report"]["unknown_models"] + it["unresolved_cells"],
               "extra_pins": len(it["convert_report"]["extra_pins"])}
        try:
            acc = D.nsx_reference(it)
            rec.update(accepted=acc["accepted"], two_way=acc["two_way"], pin_match=acc["pin_match"],
                       wired_pin_share=round(acc["wired_pin_share"], 3), ref_issues=acc["issues"][:5],
                       designer_mirror_pairs=acc["mirror_pairs"])
        except Exception as e:  # noqa: BLE001
            rec.update(accepted=False, ref_issues=[f"{type(e).__name__}: {e}"], designer_mirror_pairs=[])
        rows.append(rec)
    summ = {"n": len(rows), "rejects": len(rej),
            "ingest_ok": sum(r["ingest_ok"] for r in rows),
            "accepted_reference": sum(bool(r.get("accepted")) for r in rows),
            "with_mirror_pair": sum(bool(r.get("accepted")) and bool(r.get("designer_mirror_pairs")) for r in rows),
            "by_split": {s: sum(r["split"] == s for r in rows) for s in ("T", "C")},
            "C_ready_D": sum(r["split"] == "C" and r["ingest_ok"] and bool(r.get("accepted")) for r in rows),
            "C_ready_MP": sum(r["split"] == "C" and r["ingest_ok"] and bool(r.get("accepted"))
                              and bool(r.get("designer_mirror_pairs")) for r in rows)}
    (out / "nsx_dev_report.json").write_text(json.dumps({"summary": summ, "cells": rows}, indent=1,
                                                         sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summ, indent=1, sort_keys=True))


def cmd_gold(a):
    from n2s import datasets as D
    gold = D.align_gold()
    al = D.align(opaque=False)
    out = {"align": {}, "ltspice": {}, "nsx_dev": {}}
    for it in al:
        pr = D.align_gold_pairs(it, gold)
        if pr:
            out["align"][it["id"]] = {"pairs": pr, "split": D.p0_split(it["id"])}
    try:
        lt = D.circuits_ltspice(opaque=False, reader=a.lt_reader)
    except Exception as e:  # noqa: BLE001
        lt = []
        out["ltspice_error"] = f"{type(e).__name__}: {e}"
    for it in lt:
        pr = D.designer_pairs(it)
        if pr:
            out["ltspice"][it["id"]] = {"pairs": pr, "split": D.p0_split(it["id"])}
    rep = Path(a.nsx_report) if a.nsx_report else None
    if rep and rep.exists():
        for r in json.loads(rep.read_text())["cells"]:
            if r.get("accepted") and r.get("designer_mirror_pairs"):
                out["nsx_dev"][r["id"]] = {"pairs": r["designer_mirror_pairs"], "split": r["split"],
                                           "pool": r["pool"]}
    out["counts"] = {k: {"circuits": len(v), "pairs": sum(len(x["pairs"]) for x in v.values()),
                         "C_circuits": sum(x["split"] == "C" for x in v.values())}
                     for k, v in out.items() if isinstance(v, dict) and k != "counts"}
    Path(a.out).write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(out["counts"], indent=1, sort_keys=True))


def _set_items(name):
    from n2s import datasets as D
    if name == "ltspice":
        return D.circuits_ltspice(opaque=False, reader="weave_fixed")
    if name == "nsx_dev":
        items = D.nsx_dev(opaque=False)
        for it in items:
            try:
                D.nsx_reference(it)
            except Exception:  # noqa: BLE001
                it["ref_schematic"] = None
        return items
    raise SystemExit(f"no reference drawings for set {name!r}")


def agreement_row(sch, ref, c=None, gold_pairs=None, name_map=None, n_perm=1000, seed=0, tol=5.0):
    """Every designer-agreement number of one drawing against one reference (I8 §4.7)."""
    from n2s import designer_metrics as M
    oa = M.order_agreement(sch, ref, tol, name_map)
    null = M.own_slot_null(sch, ref, n_perm, seed, tol, name_map)
    row = {**{k: oa[k] for k in ("tau_x", "tau_y", "tau", "n_pairs_x", "n_pairs_y", "n_common")},
           "tau_null_mean": null["null_mean"], "tau_p_perm": null["p_perm"],
           "ari_rows": M.grouping_ari(sch, ref, 1, tol, name_map), "ari_cols": M.grouping_ari(sch, ref, 0, tol, name_map)}
    kinds = {d.name: d.kind for d in c.devices} if c is not None else M.device_kinds(ref)
    pg, pr = M.pin_coords(sch, name_map), M.pin_coords(ref)
    row["terminal_order"] = M.terminal_order_agreement(pg, pr, tol, kinds)
    row["terminal_order_default"] = M.terminal_order_agreement(M.default_orientation_pins(pr, kinds), pr, tol, kinds)
    if gold_pairs is None:
        gold_pairs = [tuple(p) for p in M.mirror_pairs_from_pins(pr, {**M.device_kinds(ref), **kinds}, tol)]
    mp = M.mirror_pair_f1(sch, gold_pairs, c, tol, name_map)
    row.update(mp_f1=mp["f1"], mp_tp=mp["tp"], mp_fp=mp["fp"], mp_fn=mp["fn"], n_gold_pairs=len(gold_pairs))
    ka = M.ref_agree_kappa(sch, ref, min(n_perm, 200), seed, tol, name_map)
    row.update(ref_agree=ka["ref_agree"], ref_agree_chance=ka["ref_agree_chance"], ref_agree_kappa=ka["ref_agree_kappa"])
    return row


def content_free_rows(c, ref, tol=5.0, seed=0):
    """Content-free baselines on the reference: random grid, export order, name order (tau and ARI)."""
    from n2s import designer_metrics as M
    names = [d.name for d in c.devices]
    refc = M.centers(ref)
    out = {}
    for base, xy in M.content_free_layouts(names, seed).items():
        oa = M.order_agreement_xy(xy, refc, tol)
        out[base] = {"tau": oa["tau"], "tau_x": oa["tau_x"], "tau_y": oa["tau_y"]}
    return out


def cmd_agreement(a):
    from n2s.drawio import read_drawio
    items = _set_items(a.set)
    methods = [m for m in a.methods.split(",") if m]
    art = Path(a.artifacts)
    n = 0
    with open(a.out, "w", encoding="utf-8") as f:
        for it in items:
            ref = it.get("ref_schematic")
            if ref is None:
                continue
            base = {"id": it["id"], "set": a.set, "split": it.get("split") or None}
            cf = content_free_rows(it["circuit"], ref, a.tol)
            f.write(json.dumps({**base, "method": "_content_free", **{f"{k}_tau": v["tau"] for k, v in cf.items()}})
                    + "\n")
            for m in methods:
                p = art / f"{it['id']}__{m}.drawio"
                if not p.exists():
                    continue
                sch = read_drawio(p.read_text(encoding="utf-8"), name=it["id"])
                row = agreement_row(sch, ref, it["circuit"], None, it.get("dev_name_map"), a.n_perm, 0, a.tol)
                f.write(json.dumps({**base, "method": m, **row}, sort_keys=True) + "\n")
                n += 1
    print(f"{n} drawing rows -> {a.out}")


def cmd_table(a):
    rows = []
    for p in a.rows:
        rows += [json.loads(ln) for ln in Path(p).read_text(encoding="utf-8").splitlines() if ln.strip()]
    key = a.metric
    by: dict = {}
    for r in rows:
        if r.get("method", "").startswith("_"):
            continue
        by.setdefault(r["method"], {})[r["id"]] = r
    cl = (lambda r: r.get(a.cluster)) if a.cluster else (lambda r: r["id"])
    print(f"| method | n | mean {key} | 95% CI |" + (f" diff vs {a.control} | p ({a.alternative}) | Holm p |" if a.control
                                                    else "") + (f" TOST +-{a.tost} p |" if a.tost else ""))
    print("|---|---|---|---|" + ("---|---|---|" if a.control else "") + ("---|" if a.tost else ""))
    pv, lines = {}, {}
    for m in sorted(by):
        rs = list(by[m].values())
        vals = [r.get(key) for r in rs]
        mu = mean(vals)
        lo, hi = bootstrap_ci(vals, [cl(r) for r in rs], a.n_boot)
        line = [m, str(sum(v is not None for v in vals)), _f(mu), f"[{_f(lo)}, {_f(hi)}]"]
        if a.control and m != a.control and a.control in by:
            common = sorted(set(by[m]) & set(by[a.control]))
            d = [None if (by[m][i].get(key) is None or by[a.control][i].get(key) is None)
                 else by[m][i][key] - by[a.control][i][key] for i in common]
            c = [cl(by[m][i]) for i in common]
            obs, p = signflip_test(d, c, a.n_boot, 0, a.alternative)
            pv[m] = p
            line += [_f(obs), _f(p)]
            if a.tost:
                line.append(_f(tost(d, a.tost, c, a.n_boot)["p"]))
        lines[m] = line
    adj = holm(pv)
    for m, line in lines.items():
        if a.control and m in pv:
            line.insert(6, _f(adj.get(m)))
        elif a.control:
            line += ["-", "-", "-"] + (["-"] if a.tost else [])
        print("| " + " | ".join(line) + " |")


def _f(v):
    return "-" if v is None else (f"{v:.3f}" if isinstance(v, float) else str(v))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("nsx-dev")
    s.add_argument("--pools", default="P0,B")
    s.add_argument("--out", required=True)
    s.set_defaults(fn=cmd_nsx_dev)
    s = sub.add_parser("gold")
    s.add_argument("--nsx-report", default=None)
    s.add_argument("--lt-reader", default="weave_fixed", choices=["r2", "weave_fixed", "read_asc"])
    s.add_argument("--out", required=True)
    s.set_defaults(fn=cmd_gold)
    s = sub.add_parser("agreement")
    s.add_argument("--set", required=True, choices=["ltspice", "nsx_dev"])
    s.add_argument("--artifacts", required=True)
    s.add_argument("--methods", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--n-perm", type=int, default=1000)
    s.add_argument("--tol", type=float, default=5.0)
    s.set_defaults(fn=cmd_agreement)
    s = sub.add_parser("table")
    s.add_argument("rows", nargs="+")
    s.add_argument("--metric", default="tau")
    s.add_argument("--control", default=None)
    s.add_argument("--alternative", default="greater", choices=["greater", "less", "two-sided"])
    s.add_argument("--tost", type=float, default=None)
    s.add_argument("--cluster", default=None, help="row key holding the cluster (author / project)")
    s.add_argument("--n-boot", type=int, default=10000)
    s.set_defaults(fn=cmd_table)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
