"""Build the final NSX-v1 candidate list (stage 2; imports nothing from n2s).

Inputs (all in --lists, i.e. data/locked/nsx_v1/):
- stage-1 lists: candidates_stage1.json, nsx_dev_pool.json, ceiling_pool_stage1.json, projects_stage1.json;
- stage-2 results copied from pw-server: netlist_stage2.json (netlist.py), counts_stage2.json (count.py),
  dedup_stage2.json (dedup.py).
Outputs (same directory):
- candidates.json   the sampling frame: every stage-1 candidate (and every re-admitted stage-1 ceiling cell) whose
                    xschem netlists exist and that survived the isomorphism rules, with stratum labels, netlist hashes
                    and counts; plus the projects table, the ceiling pool, the out-of-frame cells, the exclusions with
                    reasons, and the rules (stage 1, stage 2, sampling) verbatim;
- candidates.sha256 sha256 of candidates.json (sha256sum format); this is the hash to commit and push before the
                    method freeze (T1);
- projects.json     the projects table alone (a copy of candidates.json['projects'], for convenience);
- ceiling_pool.json the stage-2 ceiling pairs (a copy of candidates.json['ceiling_pool']);
- summary_stage2.json aggregate counts; SHA256SUMS_stage2.
candidates.json is canonical JSON (sorted keys, indent 1, ASCII, trailing newline) with no timestamp, so the same
inputs reproduce it byte for byte.

Stage-2 frame rules:
- netlisted: both xschem netlists (simulation and LVS mode) exist under the pinned PDK, without unresolved symbols;
- eligibility re-checked on the netlist count (count.py): 4-150 devices and >= 2 MOS;
- the stratum uses the netlist count: tier S 4-10, M 11-25, L 26-45, XL 46-150; `flat`/`hier` from the netlist;
  `mvp_stratum` = '<pdk>/<tier>' for flat cells of tier S/M/L, '<pdk>/H' for hierarchical cells with <= 80 devices,
  for pdk in {sky130, sg13g2}; else null;
- isomorphism rules of dedup.py (iso_dup_of_dev, ceiling, iso_dup);
- gf180mcu cells are out of frame (the PDK is not installed, so they cannot be netlisted).

usage: python -I finalize.py --lists data/locked/nsx_v1
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nsx_common as C  # noqa: E402
import draw  # noqa: E402

SCHEMA = "nsx-v1-candidates/2"
MVP_PDKS = ("sky130", "sg13g2")
HIER_MAX = 80
TIERS = {"S": (4, 10), "M": (11, 25), "L": (26, 45), "XL": (46, 150)}
STAGE1_KEEP = ["id", "repo", "sha", "path", "source", "project", "author", "pdk", "license", "license_files",
               "sha256_sch", "git_blob_sha1", "closure_sha256", "closure", "n_ports", "n_ideal", "n_meter",
               "n_probe_annot", "is_top", "has_own_sym", "xschem_version", "repo_first_commit", "repo_pinned_date",
               "prim_multiset"]


def canon_json(obj):
    return json.dumps(obj, sort_keys=True, indent=1, ensure_ascii=True) + "\n"


def write(path, obj):
    data = canon_json(obj).encode("ascii")
    with open(path, "wb") as f:
        f.write(data)
    return hashlib.sha256(data).hexdigest()


def tier_of(n):
    for t, (lo, hi) in TIERS.items():
        if lo <= n <= hi:
            return t
    return "under" if n < 4 else "over"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lists", required=True)
    a = ap.parse_args()
    L = a.lists

    def rd(fn):
        with open(os.path.join(L, fn), encoding="utf-8") as f:
            return json.load(f)
    s1 = rd("candidates_stage1.json")
    ceil1 = rd("ceiling_pool_stage1.json")
    nres_doc = rd("netlist_stage2.json")
    cnt_doc = rd("counts_stage2.json")
    ded_doc = rd("dedup_stage2.json")
    nres = {r["id"]: r for r in nres_doc["cells"]}
    cnt = {r["id"]: r for r in cnt_doc["cells"]}
    dec = ded_doc["decisions"]

    repos1 = {r["repo"]: r for r in rd("repos_stage1.json")["repos"]}
    pool = []  # (cell, origin)
    for c in s1["candidates"]:
        pool.append((c, "stage1_candidate"))
    for pr in ceil1["pairs"]:
        for c in pr["cells"]:
            # stage-1 ceiling records carry a subset of the fields: complete what the stage-1 lists determine
            c = dict(c)
            rr = repos1.get(c["repo"], {})
            c.setdefault("source", rr.get("source"))
            c.setdefault("repo_first_commit", rr.get("first_commit_date"))
            c.setdefault("repo_pinned_date", rr.get("pinned_commit_date"))
            c.setdefault("git_blob_sha1", next((f["git_blob_sha1"] for f in c["closure"] if f["path"] == c["path"]),
                                               None))
            c["stage1_fields"] = "ceiling_subset"
            pool.append((c, "stage1_ceiling"))
    cands, excluded, out_of_frame = [], [], []
    for c, origin in pool:
        cid = c["id"]
        r = nres.get(cid)
        k = cnt.get(cid)
        d = dec.get(cid, {})
        base = dict(id=cid, repo=c["repo"], path=c["path"], project=c["project"], author=c["author"], pdk=c["pdk"],
                    origin=origin)
        if r is None:
            raise SystemExit(f"no netlist record for {cid}")
        if r["status"] == "not_attempted":
            out_of_frame.append(dict(base, reason=r["reason"], detail=r.get("detail"),
                                     stage1_tier=c.get("tier"), stage1_hier=c.get("hier"),
                                     stage1_n_prim_flat=c.get("n_prim_flat"),
                                     ceiling_status=d.get("status") if origin == "stage1_ceiling" else None))
            continue
        if r["status"] != "ok":
            excluded.append(dict(base, reasons=["netlist_failed:" + str(r["reason"])],
                                 detail=sorted({x for m in r["modes"].values() for x in m.get("detail", [])})[:6]))
            continue
        reasons = []
        if not (4 <= k["n_dev_flat"] <= 150):
            reasons.append(f"netlist_count_out_of_range:{k['n_dev_flat']}")
        if k["n_mos_flat"] < 2:
            reasons.append("netlist_mos<2")
        st = d.get("status", "candidate")
        if st == "iso_dup_of_dev":
            reasons.append("iso_dup_of_dev")
        elif st == "iso_dup":
            reasons.append("iso_dup:" + d["dup_scope"])
        elif st == "ceiling":
            reasons.append("ceiling")
        if reasons:
            excluded.append(dict(base, reasons=reasons, dup_of=d.get("dup_of"), pair=d.get("pair"),
                                 iso_class=d.get("iso_class")))
            continue
        tier = tier_of(k["n_dev_flat"])
        fh = "hier" if k["hier"] else "flat"
        mvp = None
        if c["pdk"] in MVP_PDKS:
            if fh == "flat" and tier in ("S", "M", "L"):
                mvp = f"{c['pdk']}/{tier}"
            elif fh == "hier" and k["n_dev_flat"] <= HIER_MAX:
                mvp = f"{c['pdk']}/H"
        rec = {f: c.get(f) for f in STAGE1_KEEP}
        rec.update(
            origin=origin, stage1_fields=c.get("stage1_fields", "full"),
            stage1=dict(n_prim_flat=c.get("n_prim_flat"), tier=c.get("tier"), hier=c.get("hier"),
                        mvp_stratum=c.get("mvp_stratum")),
            n_dev_flat=k["n_dev_flat"], n_mos_flat=k["n_mos_flat"], by_kind=k["by_kind"], hier=k["hier"],
            hier_depth=k["hier_depth"], n_sub_inst_flat=k["n_sub_inst_flat"], n_top_ports=k["n_top_ports"],
            tier=tier, flat_hier=fh, stratum=f"{c['pdk']}/{tier}/{fh}", mvp_stratum=mvp,
            netlist=dict(pdk_dir=r["pdk_dir"], pdk_alias=r.get("pdk_alias"),
                         sim_sha256=r["modes"]["sim"]["sha256"], sim_bytes=r["modes"]["sim"]["bytes"],
                         lvs_sha256=r["modes"]["lvs"]["sha256"], lvs_bytes=r["modes"]["lvs"]["bytes"],
                         n_lines_physical=k["n_lines_physical"], n_device_lines=k["n_device_lines"],
                         n_subckt_defs=k["n_subckt_defs"], n_meter=k["n_meter"]),
            flags=k["flags"], iso_class=d.get("iso_class"), iso_class_size=d.get("class_size"),
            iso_P0=bool(d.get("iso_P0")),
        )
        cands.append(rec)
    cands.sort(key=lambda x: (x["repo"].lower(), x["path"]))
    excluded.sort(key=lambda x: (x["repo"].lower(), x["path"]))
    out_of_frame.sort(key=lambda x: (x["repo"].lower(), x["path"]))
    # projects of the frame
    projs = collections.OrderedDict()
    for c in sorted(cands, key=lambda x: x["project"].lower()):
        p = projs.setdefault(c["project"], dict(project=c["project"], repo=c["repo"], sha=c["sha"],
                                                source=c["source"], author=c["author"], pdks=collections.Counter(),
                                                licenses=set(), n_cells=0, strata=collections.Counter(),
                                                mvp_strata=collections.Counter(),
                                                repo_first_commit=c["repo_first_commit"]))
        p["pdks"][c["pdk"]] += 1
        p["licenses"].update(c["license"])
        p["n_cells"] += 1
        p["strata"][c["stratum"]] += 1
        if c["mvp_stratum"]:
            p["mvp_strata"][c["mvp_stratum"]] += 1
    plist = [dict(p, pdks=dict(p["pdks"]), licenses=sorted(p["licenses"]), strata=dict(p["strata"]),
                  mvp_strata=dict(p["mvp_strata"])) for p in projs.values()]
    tool_dir = os.path.dirname(os.path.abspath(__file__))
    tools = ("nsx_common.py", "mirror.py", "enumerate.py", "pack.py", "repos_stage1.tsv", "nsx_spice.py",
             "netlist.py", "count.py", "dedup.py", "draw.py", "finalize.py")
    inputs = ("candidates_stage1.json", "nsx_dev_pool.json", "ceiling_pool_stage1.json", "projects_stage1.json",
              "repos_stage1.json", "netlist_stage2.json", "counts_stage2.json", "dedup_stage2.json")
    tally = lambda xs, f: dict(sorted(collections.Counter(f(x) for x in xs).items()))  # noqa: E731
    counts = dict(
        n=len(cands), projects=len(plist), authors=len({c["author"] for c in cands}),
        by_stratum=tally(cands, lambda c: c["stratum"]),
        by_mvp_stratum=tally([c for c in cands if c["mvp_stratum"]], lambda c: c["mvp_stratum"]),
        by_pdk=tally(cands, lambda c: c["pdk"]), by_flat_hier=tally(cands, lambda c: c["flat_hier"]),
        flags=dict(sorted(collections.Counter(f for c in cands for f in c["flags"]).items())),
        excluded=tally(excluded, lambda x: x["reasons"][0].split(":")[0] if not x["reasons"][0].startswith(
            ("netlist_failed", "iso_dup:")) else x["reasons"][0]),
        out_of_frame=tally(out_of_frame, lambda x: f"{x['origin']}:{x['pdk']}:{x['reason']}"),
        readmitted_stage1_ceiling=sum(1 for c in cands if c["origin"] == "stage1_ceiling"),
        iso_P0=sum(1 for c in cands if c["iso_P0"]),
        ceiling_pairs=len(ded_doc["ceiling_pairs"]))
    doc = dict(
        schema=SCHEMA, pool="NSX-v1 candidates (sampling frame)", cutoff=s1["cutoff"],
        rules=dict(stage1=s1["rules"], stage1_project_rules_auto=s1["project_rules_auto"],
                   stage1_fork_pairs=s1["fork_pairs"],
                   netlist=nres_doc["library_path_rule"], netlist_modes=nres_doc["modes"],
                   count=cnt_doc["rule"], dedup=ded_doc["rule"], dedup_params=ded_doc["params"],
                   frame=__doc__.split("Stage-2 frame rules:")[1].split("usage:")[0].strip(),
                   sampling=draw.RULES),
        toolchain=dict(xschem=nres_doc["xschem_version"], xschem_package=nres_doc["xschem_package"],
                       pdks=nres_doc["pdks"], networkx=ded_doc["params"]["networkx"]),
        tool_sha256={fn: C.sha256_file(os.path.join(tool_dir, fn)) for fn in tools},
        input_sha256={fn: C.sha256_file(os.path.join(L, fn)) for fn in inputs},
        counts=counts, n=len(cands), candidates=cands, projects=plist,
        ceiling_pool=ded_doc["ceiling_pairs"], out_of_frame=out_of_frame, excluded=excluded)
    hashes = {}
    hashes["candidates.json"] = write(os.path.join(L, "candidates.json"), doc)
    with open(os.path.join(L, "candidates.sha256"), "w", encoding="ascii", newline="\n") as f:
        f.write(f"{hashes['candidates.json']}  candidates.json\n")
    hashes["projects.json"] = write(os.path.join(L, "projects.json"), dict(schema=SCHEMA, n=len(plist),
                                                                          projects=plist))
    hashes["ceiling_pool.json"] = write(os.path.join(L, "ceiling_pool.json"),
                                        dict(schema=SCHEMA, n_pairs=len(ded_doc["ceiling_pairs"]),
                                             rule=ded_doc["rule"], pairs=ded_doc["ceiling_pairs"]))
    summary = dict(schema=SCHEMA, counts=counts, candidates_sha256=hashes["candidates.json"],
                   capacity=draw.capacity(cands))
    hashes["summary_stage2.json"] = write(os.path.join(L, "summary_stage2.json"), summary)
    for fn in ("netlist_stage2.json", "counts_stage2.json", "dedup_stage2.json"):
        hashes[fn] = C.sha256_file(os.path.join(L, fn))
    with open(os.path.join(L, "SHA256SUMS_stage2"), "w", encoding="ascii", newline="\n") as f:
        for fn in sorted(hashes):
            f.write(f"{hashes[fn]}  {fn}\n")
    print(json.dumps(counts, indent=1))
    print("candidates.json sha256:", hashes["candidates.json"])


if __name__ == "__main__":
    main()
