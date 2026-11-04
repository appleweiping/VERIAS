"""Round 7 (NSX generality test), step 3: xschem netlists of mirrored P0 cells exactly as stage 2 made them.

This wraps the locked stage-2 tool `scripts/nsx_tools/netlist.py` without changing it: a private list directory
<nsx>/lists/ is written that holds ONLY the requested P0 cells (`nsx_dev_pool.json` filtered to them, empty
`candidates_stage1.json` and `ceiling_pool_stage1.json`), so the locked tool never even sees a frame record, and the
tool is run with path arguments (`--lists --tree --out --pdk-root --xschem --xschem-share --jobs 1 --only`). Its
logic (library path rule, private HOME / XSCHEM_TMP_DIR, sim + LVS mode, failure rules) is therefore unchanged.
Cells marked `tcl_hook` by mirror_cells.py are not netlisted (recorded as `tcl_hook`).

Then every netlist's sha256 is compared with the locked stage-2 hash (data/locked/nsx_v1/netlist_stage2.json, pool
'dev'). A mismatch is analysed without a reference text (none is stored): the netlist is hashed again after
replacing this machine's tree / PDK paths by the stage-2 server paths; if that hash matches, the only difference is
the absolute path in the netlist's header comment.

usage: python -I scripts/r7_nsx/netlist_cells.py --ids c_x,c_y [--nsx /tmp/claude-0/r7/nsx]
Writes <nsx>/netlists/{sim,lvs,logs,rc}/ (netlist.py) and <nsx>/netlists/COMPARE.json; prints the match rates.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r7common as R  # noqa: E402

NETLIST_PY = R.ROOT / "scripts" / "nsx_tools" / "netlist.py"
SERVER = "/media/lenovo/data2/netlist2schematic"
SERVER_TREE = f"{SERVER}/data/nsx/stage1"
SERVER_PDK = f"{SERVER}/pdk"


def locked_records(records, ids):
    """Select actual stage-2 records for the authorized IDs, including drawn candidates.

    Sample runs use pool='candidate'; a dev-only filter falsely reports every
    locked hash as missing even though the original candidate receipt exists.
    """
    wanted, selected = set(ids), {}
    for record in records:
        cid = record["id"]
        if cid not in wanted:
            continue
        if cid in selected and selected[cid] != record:
            raise ValueError(f"conflicting locked stage-2 records for {cid}")
        selected[cid] = record
    return selected


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ids", required=True)
    ap.add_argument("--nsx", default=str(R.NSX))
    ap.add_argument("--xschem", default=os.environ.get("N2S_XSCHEM_BIN", "/root/eda/envs/eda/bin/xschem"))
    ap.add_argument("--xschem-share", default=os.environ.get("XSCHEM_SHAREDIR_PARENT", "/root/eda/envs/eda/share/xschem"))
    ap.add_argument("--timeout", type=int, default=180)
    a = ap.parse_args()
    ids = R.parse_ids(a.ids)
    cells = R.require_p0(ids)
    nsx = Path(a.nsx)
    tree, out, lists = nsx / "tree", nsx / "netlists", nsx / "lists"
    mirror = R.load_json(tree / "MIRROR.json")["cells"]
    run, skipped = [], {}
    for i in ids:
        m = mirror.get(i)
        if m is None or not m.get("verified"):
            skipped[i] = "not_mirrored"
        elif m.get("tcl_hook"):
            skipped[i] = "tcl_hook"
        else:
            run.append(i)
    lists.mkdir(parents=True, exist_ok=True)
    pool = R.load_json(R.P0_LIST)
    sub = {k: v for k, v in pool.items() if k != "cells"}
    sub.update(cells=[cells[i] for i in run], n=len(run), note="round-7 private list: requested P0 cells only")
    (lists / "nsx_dev_pool.json").write_text(json.dumps(sub, indent=1) + "\n", encoding="utf-8")
    (lists / "candidates_stage1.json").write_text(json.dumps({"candidates": [], "note": "empty on purpose"}) + "\n",
                                                  encoding="utf-8")
    (lists / "ceiling_pool_stage1.json").write_text(json.dumps({"pairs": [], "note": "empty on purpose"}) + "\n",
                                                    encoding="utf-8")
    if run:
        cmd = [sys.executable, "-I", str(NETLIST_PY), "--lists", str(lists), "--tree", str(tree), "--out", str(out),
               "--pdk-root", str(nsx / "pdk"), "--xschem", a.xschem, "--xschem-share", a.xschem_share,
               "--jobs", "1", "--timeout", str(a.timeout), "--only", *run]
        print("$", " ".join(cmd), flush=True)
        p = subprocess.run(cmd, cwd=str(nsx), capture_output=True, text=True)
        print(p.stdout[-3000:], p.stderr[-3000:], flush=True)
        if p.returncode != 0:
            raise SystemExit(f"netlist.py failed rc={p.returncode}")
    res = {r["id"]: r for r in R.load_json(out / "netlist_results.json")["cells"]} if run else {}
    locked = locked_records(R.load_json(R.LOCK / "netlist_stage2.json")["cells"], ids)
    rows = {}
    for i in ids:
        if i in skipped:
            rows[i] = {"id": i, "status": skipped[i]}
            continue
        r, lk = res.get(i, {}), locked.get(i, {})
        row = {"id": i, "status": r.get("status"), "reason": r.get("reason"), "pdk_alias": r.get("pdk_alias"),
               "lib_dirs": r.get("lib_dirs"), "locked_lib_dirs": lk.get("lib_dirs"), "modes": {}}
        for mode in ("sim", "lvs"):
            mine = (r.get("modes") or {}).get(mode) or {}
            theirs = (lk.get("modes") or {}).get(mode) or {}
            path = out / mode / f"{i}.spice"
            rec = {"sha256": mine.get("sha256"), "locked_sha256": theirs.get("sha256"),
                   "bytes": mine.get("bytes"), "locked_bytes": theirs.get("bytes"),
                   "match": bool(mine.get("sha256")) and mine.get("sha256") == theirs.get("sha256")}
            if path.exists() and not rec["match"]:
                text = path.read_text(encoding="utf-8")
                norm = text.replace(str(tree), SERVER_TREE).replace(str(nsx / "pdk"), SERVER_PDK)
                rec["path_normalized_sha256"] = R.sha256_bytes(norm.encode("utf-8"))
                rec["path_normalized_bytes"] = len(norm.encode("utf-8"))
                rec["match_after_path_normalization"] = rec["path_normalized_sha256"] == theirs.get("sha256")
                rec["lines_with_local_paths"] = [k for k, ln in enumerate(text.splitlines(), 1)
                                                 if str(tree) in ln or str(nsx / "pdk") in ln]
            row["modes"][mode] = rec
        rows[i] = row
    (out / "COMPARE.json").write_text(json.dumps(rows, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    done = [r for r in rows.values() if r.get("modes")]
    for mode in ("sim", "lvs"):
        exact = sum(r["modes"][mode]["match"] for r in done)
        normed = sum(r["modes"][mode]["match"] or bool(r["modes"][mode].get("match_after_path_normalization"))
                     for r in done)
        print(f"{mode}: byte-identical to the locked stage-2 netlist {exact}/{len(done)}; "
              f"identical after replacing the local tree/PDK paths by the stage-2 server paths {normed}/{len(done)}")
    for i, r in rows.items():
        if not r.get("modes"):
            print(f"  {i}: {r['status']}")
            continue
        s = r["modes"]["sim"]
        print(f"  {i}: {r['status']} sim {'MATCH' if s['match'] else ('PATH-ONLY' if s.get('match_after_path_normalization') else 'DIFF')}"
              f" (bytes {s['bytes']} vs locked {s['locked_bytes']}; local-path lines {s.get('lines_with_local_paths', [])})"
              f" lvs {'MATCH' if r['modes']['lvs']['match'] else ('PATH-ONLY' if r['modes']['lvs'].get('match_after_path_normalization') else 'DIFF')}")


if __name__ == "__main__":
    main()
