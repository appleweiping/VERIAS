"""Development data splits of METHOD_V3 §4.4 (pre-registered, never re-drawn) -> data/splits/dev_splits_r3.json.
Port target: the WP-K split writer (`data/dev_splits_r3.json`).

Rules (verbatim from METHOD_V3 §4.4 rev 2):
  T          AG-dev S-L 90 (+ XL 17, descriptive); ALIGN 33 (+ 4 VCOs, descriptive); LTspice 54; AG anon_raw 45;
             P0-T = P0 cells with int(sha256("m3-split|" + id)[:8], 16) % 3 == 0
  AG-fresh   stratified(P, 40, seed=2) over tiers S-L, P = analoggenie() minus the ag_main and ag_test ids, minus every
             circuit whose WL hash equals one of theirs, within-pool WL duplicates collapsed to the lowest id (120)
  AG-fresh-H the 10 circuits per tier of AG-fresh with the lowest sha256("m3-holdout|" + id) (30; sealed, E3 only)
  C          AG-fresh-C (the other 90) + NSX-dev-C = P0-C (the other two thirds of P0) U NSX-dev-B (after G1)
  MP exc.    ALIGN and LTspice circuits whose m3-split hash is not 0: decision part of the MP panel only
  transfer   the 40 G-panel M/L circuits of C with the lowest sha256("m3-transfer|" + id) (fixed 10-15)
WL hash: the production `canon` WL (WP-K) did not exist when this file was written (src/n2s/canon.py is a WP0 stub),
so the dry-run WL of r3/m3v3rev/fresh.py is used verbatim; WP-K re-derives the list with the production hash and any
difference is logged (the production list wins), as §4.4 states.
"""
from __future__ import annotations

import collections
import hashlib
import json

RAILS = {"0", "gnd", "vss", "vdd", "vcc", "vee", "avdd", "avss", "dvdd", "dvss", "gnd!", "vdd!"}
TIERS = ("S(<=10)", "M(11-25)", "L(26-45)")


def h8(tag: str, cid: str) -> int:
    return int(hashlib.sha256((tag + cid).encode()).hexdigest()[:8], 16)


def hfull(tag: str, cid: str) -> str:
    return hashlib.sha256((tag + cid).encode()).hexdigest()


def in_p0_t(cid: str) -> bool:
    return h8("m3-split|", cid) % 3 == 0


def wl_dryrun(c, it=3):
    """r3/m3v3rev/fresh.py::wl, verbatim (simple WL over devices/nets; rails by name)."""
    lab = {}
    adj = collections.defaultdict(list)
    for d in c.devices:
        k = ("D", d.kind, (d.model or "").lower()[:4])
        lab[("d", d.name)] = str(k)
        for role, n in d.pins.items():
            nl = n.lower()
            lab.setdefault(("n", n), "R:" + nl if nl in RAILS else "N")
            adj[("d", d.name)].append((role, ("n", n)))
            adj[("n", n)].append((role, ("d", d.name)))
    for _ in range(it):
        new = {}
        for v, l in lab.items():
            nb = sorted(r + "|" + lab[u] for r, u in adj[v])
            new[v] = hashlib.sha1((l + "#" + ",".join(nb)).encode()).hexdigest()[:16]
        lab = new
    return hashlib.sha1(",".join(sorted(lab.values())).encode()).hexdigest()


def ag_fresh_ids(allag, main_ids, test_ids, stratified, size_tier, wl=wl_dryrun):
    used_h = {wl(it["circuit"]) for it in allag if it["id"] in main_ids | test_ids}
    pool = [it for it in allag if it["id"] not in main_ids | test_ids]
    pool2 = [it for it in pool if wl(it["circuit"]) not in used_h]
    seen, pool3 = set(), []
    for it in sorted(pool2, key=lambda x: x["id"]):
        hh = wl(it["circuit"])
        if hh in seen:
            continue
        seen.add(hh)
        pool3.append(it)
    fresh = [it for it in stratified(pool3, 40, 2) if size_tier(len(it["circuit"].devices)) != "XL(>45)"]
    tiers = {it["id"]: size_tier(len(it["circuit"].devices)) for it in fresh}
    counts = {"pool_after_id_exclusion": dict(collections.Counter(size_tier(len(i["circuit"].devices)) for i in pool)),
              "pool_after_wl_exclusion": dict(collections.Counter(size_tier(len(i["circuit"].devices)) for i in pool2)),
              "pool_after_within_dedup": dict(collections.Counter(size_tier(len(i["circuit"].devices)) for i in pool3))}
    return sorted(tiers), tiers, counts


def holdout(ids, tiers, per_tier=10):
    H = []
    for t in TIERS:
        ts = sorted((i for i in ids if tiers[i] == t), key=lambda i: hfull("m3-holdout|", i))
        H += ts[:per_tier]
    return sorted(H)


def transfer_set(cands, n=40):
    return sorted(cands, key=lambda i: hfull("m3-transfer|", i))[:n]


def build(write_path=None):
    from n2s import datasets as D

    from . import data as DA
    allag = D.analoggenie()
    main = DA.ag_main()
    main_ids = {it["id"] for it in main}
    test_ids = {it["id"] for it in DA.ag_test()}
    dev_sl = sorted(it["id"] for it in DA.ag_dev_sl())
    dev_xl = sorted(it["id"] for it in DA.ag_dev_xl())
    al = DA.align_main()
    # the 4 ALIGN VCOs contain .subckt instances: the round-2 loader drops them (they need the r3 flatten parser,
    # WP-A); they are descriptive only and listed by file stem
    al_vco = sorted("al_" + p.stem for p in D.ALIGN_DIR.glob("*.sp") if "vco" in p.stem.lower())
    al_core = sorted(it["id"] for it in al if "vco" not in it["id"].lower())
    lt = sorted(it["id"] for it in DA.ltspice())
    anon = sorted(it["id"] for it in DA.anon_raw())
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    p0 = json.load(open(os.path.join(here, "..", "..", "data", "locked", "nsx_v1", "nsx_dev_pool.json"),
                        encoding="utf-8"))["cells"]
    p0_ids = sorted(c["id"] for c in p0)
    p0_t = sorted(i for i in p0_ids if in_p0_t(i))
    p0_c = sorted(i for i in p0_ids if not in_p0_t(i))
    fresh, ftiers, fcounts = ag_fresh_ids(allag, main_ids, test_ids, D.stratified, D.size_tier)
    H = holdout(fresh, ftiers)
    C_ag = sorted(set(fresh) - set(H))
    dry = json.load(open(os.path.join(here, "ag_fresh_dryrun.json"), encoding="utf-8"))["ids"]
    p0_tier = {c["id"]: c["tier"] for c in p0}
    p0_flat = {c["id"]: (not c["hier"]) for c in p0}
    trans_cands = [i for i in C_ag if ftiers[i] in ("M(11-25)", "L(26-45)")] + \
                  [i for i in p0_c if p0_flat[i] and p0_tier[i] in ("M", "L")]
    trans = transfer_set(trans_cands, 40)
    out = {
        "schema": "m3-dev-splits/1",
        "source": "METHOD_V3.md §4.4 (rev 2, 2026-10-15); written by probe/m3/splits.py (WP-M3)",
        "rules": {
            "T": "AG-dev S-L 90 (+ XL 17 descriptive); ALIGN 33 (+ 4 VCOs descriptive); LTspice 54 files = 52 "
                 "circuits (two .asc files occur in two folders each, identical netlists, one id each); AG anon_raw "
                 "45; P0-T = P0 cells with int(sha256('m3-split|' + id)[:8], 16) % 3 == 0",
            "AG-fresh": "stratified(P, 40, seed=2) over tiers S-L; P = analoggenie() minus ag_main and ag_test ids, "
                        "minus every circuit whose WL hash equals one of theirs, within-pool WL duplicates collapsed "
                        "to the lowest id",
            "AG-fresh-H": "the 10 circuits per tier of AG-fresh with the lowest sha256('m3-holdout|' + id); sealed, "
                          "run only under option E3",
            "C": "AG-fresh-C (AG-fresh minus AG-fresh-H) + NSX-dev-C = P0-C U NSX-dev-B (NSX-dev-B after the G1 "
                 "beacon draw); C composition frozen 10-22 18:00 (cells join iff ingest verified on the probe engine "
                 "and, for D/MP, the reference is accepted)",
            "MP_exception": "ALIGN and LTspice circuits whose m3-split hash % 3 != 0 form the decision part of the MP "
                            "panel only; they never decide a J or tau question; W_SYM may be tuned only on T's MP part",
            "transfer": "the 40 lowest sha256('m3-transfer|' + id) among C's G-panel M/L candidates (AG-fresh-C M/L "
                        "and flat P0-C M/L cells); a P0-C cell that has not joined C's G panel by 10-22 18:00 is "
                        "replaced by the next lowest-hash eligible circuit; the final list is frozen with C",
            "wl_hash": "dry-run WL of r3/m3v3rev/fresh.py (production canon WL not available on 10-14; WP-K "
                       "re-derives the list with the production hash and logs any difference; the production list "
                       "wins)",
        },
        "T": {"ag_dev_sl": dev_sl, "ag_dev_xl_descriptive": dev_xl, "align": al_core, "align_vco_descriptive": al_vco,
              "ltspice": lt, "ag_anon_raw": anon, "p0_t": p0_t},
        "ag_fresh": {"all": fresh, "tier": ftiers, "pool_counts": fcounts,
                     "dryrun_ids_equal": sorted(dry) == fresh,
                     "dryrun_sha256": "34934b42...ca86f (r3/m3v3rev/ag_fresh_dryrun.json)"},
        "ag_fresh_H": H,
        "C": {"ag_fresh_c": C_ag, "p0_c": p0_c, "nsx_dev_b": "pending: G1 beacon draw (stage-2 rule dev_order)",
              "composition_frozen": False},
        "mp_exception": {"align": sorted(i for i in al_core + al_vco if not in_p0_t(i)),
                         "ltspice": sorted(i for i in lt if not in_p0_t(i))},
        "mp_t_part": {"align": sorted(i for i in al_core + al_vco if in_p0_t(i)),
                      "ltspice": sorted(i for i in lt if in_p0_t(i))},
        "transfer": {"candidates_ranked": sorted(trans_cands, key=lambda i: hfull("m3-transfer|", i)),
                     "set": trans},
        "counts": {"T_ag_dev_sl": len(dev_sl), "T_ag_dev_xl": len(dev_xl), "T_align": len(al_core),
                   "T_align_vco": len(al_vco), "T_ltspice": len(lt), "T_anon_raw": len(anon), "P0": len(p0_ids),
                   "P0_T": len(p0_t), "P0_C": len(p0_c), "ag_fresh": len(fresh), "ag_fresh_H": len(H),
                   "ag_fresh_C": len(C_ag), "transfer": len(trans),
                   "ag_fresh_by_tier": dict(collections.Counter(ftiers.values()))},
    }
    text = json.dumps(out, indent=1, sort_keys=True) + "\n"
    if write_path:
        with open(write_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    return out, hashlib.sha256(text.encode()).hexdigest()


if __name__ == "__main__":
    import sys
    o, sha = build(sys.argv[1] if len(sys.argv) > 1 else None)
    print(json.dumps(o["counts"], indent=1))
    print("dryrun_ids_equal", o["ag_fresh"]["dryrun_ids_equal"])
    print("sha256", sha)
