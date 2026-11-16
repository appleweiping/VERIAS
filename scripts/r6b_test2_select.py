"""Round 6b: select the fresh locked test set (split 'test2') from <ext>/CANDIDATES.json - deterministic.

  python scripts/r6b_test2_select.py [--ext /home/user/ext_data] --out data/r6_bench/TEST2_SELECTION.json

Why: the round-6b frozen run on the original test split showed the framework's dev-derived components (house rules
mined from the dev drawings, the marked review picture) not carrying over; that split was then used to diagnose and
revise the framework, so it is development data from then on. The revised framework is measured once on pairs that
no step of the project has used.

Eligible: AnalogGenie (tier A: netlist exported from the Cadence drawing) and Image2Net (tier B: human-verified
connectivity) candidates that parse, whose family (CANDIDATES family_id: name-free topology hash, identical image,
same book page / paper, AMSbench<->AnalogGenie ids) and topology hash differ from EVERY pair of data/r6_bench (dev
and test) and that were never used in an earlier round (flags USED_IN_REPO / FAMILY_MEMBER_USED_IN_REPO) nor share
a topology with an ALIGN pair. One pair per family. Strata (category x complexity) and their sizes are fixed below,
chosen to cover every circuit kind of the benchmark with a realistic share of medium and complex circuits; within a
stratum candidates are ranked by sha256("n2s-test2:" + pair_id) and the first `n` are the selection, the rest are
replacements in rank order (used only when the drawing review rejects a pair: the reference does not show the
netlist's circuit or is unreadable).
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# (category, complexity) -> number of pairs; 48 in total
STRATA = {
    ("amplifier/OTA", "complex"): 4, ("amplifier/OTA", "medium"): 6, ("amplifier/OTA", "simple"): 2,
    ("comparator", "medium"): 5,
    ("oscillator", "complex"): 2, ("oscillator", "medium"): 3,
    ("RF", "complex"): 1, ("RF", "medium"): 3, ("RF", "simple"): 1,
    ("power_management", "complex"): 1, ("power_management", "medium"): 3, ("power_management", "simple"): 1,
    ("current_mirror", "simple"): 3,
    ("differential_pair", "simple"): 2,
    ("filter", "medium"): 1, ("filter", "simple"): 2,
    ("switched_capacitor", "complex"): 1, ("switched_capacitor", "medium"): 3,
    ("hierarchical", "medium"): 4,
}
# test3 (round 6b v3: the second fresh split): the candidates left after test2 hold almost no complex circuits (3
# complex oscillators) and no filters; the strata follow what is available, 48 pairs
STRATA_TEST3 = {
    ("amplifier/OTA", "medium"): 10, ("amplifier/OTA", "simple"): 4,
    ("comparator", "medium"): 6,
    ("oscillator", "complex"): 3, ("oscillator", "medium"): 5,
    ("RF", "medium"): 5, ("RF", "simple"): 2,
    ("power_management", "medium"): 4, ("power_management", "simple"): 2,
    ("current_mirror", "simple"): 2,
    ("hierarchical", "medium"): 3, ("hierarchical", "simple"): 1,
    ("switched_capacitor", "simple"): 1,
}
# test4 (round 6c: the third fresh split, final test of the compaction revision): what is left after test2 and test3
# is simple and medium amplifiers, oscillators, comparators and RF; no complex circuit; 47 pairs
STRATA_TEST4 = {
    ("amplifier/OTA", "medium"): 12, ("amplifier/OTA", "simple"): 6,
    ("oscillator", "medium"): 6, ("oscillator", "simple"): 3,
    ("comparator", "medium"): 6, ("comparator", "simple"): 1,
    ("RF", "simple"): 4, ("RF", "medium"): 3,
    ("hierarchical", "simple"): 2,
    ("power_management", "simple"): 1, ("current_mirror", "simple"): 1,
    ("switched_capacitor", "simple"): 1, ("differential_pair", "simple"): 1,
}
BAD_FLAGS = ("FAMILY_MEMBER_USED_IN_REPO", "USED_IN_REPO", "SAME_TOPOLOGY_AS_ALIGN", "no_cadence_image")


TAG = "test2"


def rank(pid: str) -> str:
    return hashlib.sha256((f"n2s-{TAG}:" + pid).encode()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ext", default="/home/user/ext_data")
    ap.add_argument("--bench", default=str(ROOT / "data" / "r6_bench"))
    ap.add_argument("--replacements", type=int, default=4, help="replacements kept per stratum")
    ap.add_argument("--out", required=True)
    ap.add_argument("--tag", default="test2", help="split name and ranking seed (test3: a second fresh split)")
    ap.add_argument("--exclude", nargs="*", default=[], help="earlier selection files whose pairs (selected, "
                    "replacements, rejected) are excluded with their families")
    a = ap.parse_args()
    global TAG
    TAG = a.tag
    cand = json.loads((Path(a.ext) / "CANDIDATES.json").read_text())
    byid = {c["pair_id"]: c for c in cand["candidates"]}
    man = json.loads((Path(a.bench) / "manifest.json").read_text())
    pairs = man["pairs"] if isinstance(man, dict) else man
    used = {p["pair_id"] for p in pairs if p.get("split") in ("dev", "test", "dropped", "test2", "test3", "test4")}
    for f in a.exclude:                       # round 6b: a later fresh split also avoids every earlier candidate
        e = json.loads(Path(f).read_text())
        used |= {x["pair_id"] for x in e.get("selected", [])} | set(e.get("final", []))
        used |= {x for v in (e.get("replacements") or {}).values() for x in v} | set(e.get("rejected", {}))
    used_fam = {p.get("family_id") for p in pairs} | {byid[p]["family_id"] for p in used if p in byid}
    used_hash = {byid[p]["topo_hash"] for p in used if p in byid}
    el = [c for c in cand["candidates"]
          if c["pair_id"] not in used and c["family_id"] not in used_fam and c["topo_hash"] not in used_hash
          and c["tier"] in ("A", "B") and not c.get("parse_errors")
          and c["dataset"] in ("analoggenie", "image2net")
          and not any(f.startswith(BAD_FLAGS) for f in c.get("flags", []))
          and Path(c["image_path"]).exists()]
    fam = collections.defaultdict(list)
    for c in el:
        fam[c["family_id"]].append(c)
    reps = [min(v, key=lambda c: rank(c["pair_id"])) for v in fam.values()]
    by_stratum = collections.defaultdict(list)
    for c in reps:
        by_stratum[(c["category"], c["complexity"])].append(c)
    out = {"strata": [], "selected": [], "replacements": {}, "n_eligible_pairs": len(el),
           "n_eligible_families": len(fam)}
    for (cat, cx), n in {"test3": STRATA_TEST3, "test4": STRATA_TEST4}.get(TAG, STRATA).items():
        lst = sorted(by_stratum.get((cat, cx), []), key=lambda c: rank(c["pair_id"]))
        if len(lst) < n:
            raise SystemExit(f"stratum {cat}/{cx}: {len(lst)} < {n}")
        sel, rep = lst[:n], lst[n:n + a.replacements]
        out["strata"].append({"category": cat, "complexity": cx, "n": n, "available": len(lst)})
        for c in sel:
            out["selected"].append({"pair_id": c["pair_id"], "dataset": c["dataset"], "category": cat,
                                    "complexity": cx, "family_id": c["family_id"], "tier": c["tier"],
                                    "device_count": c["device_count"], "source": c.get("source_section")})
        out["replacements"][f"{cat}|{cx}"] = [c["pair_id"] for c in rep]
    Path(a.out).write_text(json.dumps(out, indent=1) + "\n")
    print(f"{len(out['selected'])} selected from {len(fam)} eligible families "
          f"({collections.Counter(s['dataset'] for s in out['selected'])})")


if __name__ == "__main__":
    main()
