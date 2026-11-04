"""Round 7 (NSX generality test): one table of the dev-cell pipeline results, from the files every step wrote.

Reads <nsx>/tree/MIRROR.json (mirror + tcl scan), <nsx>/netlists/COMPARE.json (stage-2 hash check),
<nsx>/inputs/<id>.rename.json (ingest, C-raw round trip, diagnostic workaround), <run>/*/row.json (search),
<del>/MANIFEST.json (certified / re-verified / native name-bound), <ng>/ngspice.jsonl (ngspice equivalence), the DF
json of scripts/r7_nsx/layout_fidelity.py (DF and, outside DF, gate-side agreement), <nsx>/annotations/<id>.json
(reference acceptance) and <nsx>/CRAW_CHECK.json (scripts/r7_nsx/check_craw.py: the C-raw input equals the
designer's netlist; the drawing maps back to it).

usage: python scripts/r7_nsx/summarize.py --ids c_x,c_y --run RUN --deliverables DEL --ngspice NG --df DF.json
       [--nsx /tmp/claude-0/r7/nsx] [--md OUT.md]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r7common as R  # noqa: E402


def _j(p):
    p = Path(p)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def _yn(v) -> str:
    return "-" if v is None else ("yes" if v else "NO")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ids", required=True)
    ap.add_argument("--nsx", default=str(R.NSX))
    ap.add_argument("--run", required=True)
    ap.add_argument("--deliverables", required=True)
    ap.add_argument("--ngspice", required=True)
    ap.add_argument("--df", required=True)
    ap.add_argument("--ngspice-diag", default="", help="ngspice.jsonl folder of a diagnostic re-run (extra column)")
    ap.add_argument("--craw", default="", help="CRAW_CHECK.json of scripts/r7_nsx/check_craw.py (default <nsx>/)")
    ap.add_argument("--md", default="")
    a = ap.parse_args()
    ids = R.parse_ids(a.ids)
    cells = R.require_p0(ids)
    nsx = Path(a.nsx)
    mirror = (_j(nsx / "tree" / "MIRROR.json") or {}).get("cells", {})
    cmp_ = _j(nsx / "netlists" / "COMPARE.json") or {}
    man = {r["circuit"]: r for r in (_j(Path(a.deliverables) / "MANIFEST.json") or [])}
    ng = {}
    p = Path(a.ngspice) / "ngspice.jsonl"
    if p.exists():
        for ln in p.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                r = json.loads(ln)
                ng[r["id"]] = r
    df = (_j(a.df) or {}).get("current", {})
    craw = _j(a.craw or (nsx / "CRAW_CHECK.json")) or {}
    ngd = {}
    if a.ngspice_diag and (Path(a.ngspice_diag) / "ngspice.jsonl").exists():
        for ln in (Path(a.ngspice_diag) / "ngspice.jsonl").read_text(encoding="utf-8").splitlines():
            if ln.strip():
                r = json.loads(ln)
                ngd[r["id"]] = r
    rcs = {}                     # run_sample.sh: per-cell runner exit codes (124 / 137 = the 1800 s timeout)
    if (nsx / "logs" / "run_rc.txt").exists():
        for ln in (nsx / "logs" / "run_rc.txt").read_text(encoding="utf-8").split("\n"):
            if " rc=" in ln:
                k, v = ln.split(" rc=", 1)
                rcs[k.strip()] = int(v)
    rows, out = [], {}
    hdr = ("| cell | source / file | pdk, tier | devices | stage-2 netlist (sim) | ingest (frozen loader) | "
           "reference accepted | search verified (wall s) | certified + re-verified | native name-bound / Netgen | "
           "ngspice (r6 as is) | mutants | ngspice (diag.) | C-raw = designer / drawing maps back | DF | "
           "gate side (not in DF) |")
    rows += [hdr, "|" + "---|" * 16]
    for cid in ids:
        c = cells[cid]
        m = mirror.get(cid, {})
        cm = cmp_.get(cid, {})
        ren = _j(nsx / "inputs" / f"{cid}.rename.json")
        ann = _j(nsx / "annotations" / f"{cid}.json")
        row = None
        for f in Path(a.run).glob(f"al_{cid}__*__s0/row.json"):
            row = _j(f)
        err = list(Path(a.run).glob(f"al_{cid}__*__s0/error.txt"))
        d = man.get(cid, {})
        g = ng.get(cid, {})
        s = df.get(cid) or {}
        if m.get("tcl_hook"):
            net = "not run (tcl_hook)"
        else:
            sim = (cm.get("modes") or {}).get("sim") or {}
            net = "identical" if sim.get("match") else ("identical up to the header path" if
                                                         sim.get("match_after_path_normalization") else "DIFFERENT")
        if ren is None:
            ing = "-" if m.get("tcl_hook") else "REJECTED"
        elif ren.get("diagnostic_workaround"):
            ing = "REJECTED (diagnostic input with passive .model cards)"
        else:
            rt = ren.get("roundtrip_issues") or []
            gnd = any("('gnd'" in x and "('0', None)" in x for x in rt)
            ing = "ok" + ("" if not rt else (" (declared port gnd re-read as node 0, direction lost)" if gnd
                                            else f" (round trip: {len(rt)} issue(s))"))
        acc = (ann or {}).get("reference_acceptance") or {}
        rec = {"id": cid, "repo": c["repo"], "path": c["path"], "pdk": c["pdk"], "tier": c["tier"],
               "n_devices": (ren or {}).get("n_devices"), "netlist": net, "ingest": ing,
               "diagnostic": bool((ren or {}).get("diagnostic_workaround")),
               "reference_accepted": acc.get("accepted"), "wired_pin_share": acc.get("wired_pin_share"),
               "search_verified": (row or {}).get("verified"), "search_error": bool(err),
               "runner_rc": rcs.get(cid), "timeout": rcs.get(cid) in (124, 137),
               "certified": d.get("presentation_ok") and d.get("verified"), "reverified": d.get("reverify_verified"),
               "name_bound": d.get("native_name_bound"), "netgen": d.get("native_netgen"),
               "deliverable_error": d.get("error"), "ngspice": g.get("verdict"),
               "ngspice_first_issue": (g.get("issues") or g.get("value_issues") or [g.get("error")])[:1],
               "mutants": f"{g.get('mutations_as_expected')}/{g.get('mutations_total')}" if g.get("mutations_total")
               else None, "ngspice_diag": (ngd.get(cid) or {}).get("verdict"),
               "mutants_diag": (f"{ngd[cid].get('mutations_as_expected')}/{ngd[cid].get('mutations_total')}"
                                if ngd.get(cid, {}).get("mutations_total") else None),
               "wall": (row or {}).get("wall_job"), "rung": (row or {}).get("rung"),
               "budget_status": (row or {}).get("budget_status"),
               "craw_ok": ((craw.get(cid) or {}).get("input") or {}).get("ok"),
               "drawing_maps_back": ((craw.get(cid) or {}).get("drawing") or {}).get("connectivity_ok"),
               "drawing_ports_map_back": (not ((craw.get(cid) or {}).get("drawing") or {}).get("port_issues"))
               if (craw.get(cid) or {}).get("drawing") else None,
               "gate_side_agree": s.get("gate_side_agree"),
               "DF": s.get("DF"), "df_terms": {k: s.get(k) for k in ("tau_x_inv", "tau_y", "ari_row",
                                                                                  "ari_col", "pair_recall",
                                                                                  "port_side", "label_f1")}}
        out[cid] = rec
        name = c["repo"].split("/")[1] + "/" + Path(c["path"]).name
        rows.append(f"| {cid}{' (diag.)' if rec['diagnostic'] else ''} | {name} | {c['pdk']}, {c['tier']} | "
                    f"{rec['n_devices'] or '-'} | {net} | {ing} | "
                    f"{'-' if acc.get('accepted') is None else ('yes' if acc['accepted'] else 'no')} | "
                    f"{'TIMEOUT' if rec['timeout'] else '-' if row is None else ('yes' if row.get('verified') else 'no')}"
                    f"{' (error)' if err else ''}"
                    f"{'' if row is None else ' (%.0f%s)' % (row.get('wall_job') or 0, ', rung %s' % row.get('rung') if row.get('rung') else '')} | "
                    f"{'-' if not d else ('yes' if rec['certified'] and rec['reverified'] else 'NO')} | "
                    f"{'-' if not d else ('yes' if rec['name_bound'] else 'NO')} / {rec['netgen'] or '-'} | "
                    f"{rec['ngspice'] or '-'} | {rec['mutants'] or '-'} | "
                    f"{(rec['ngspice_diag'] or '-') + (' ' + rec['mutants_diag'] if rec['mutants_diag'] else '')} | "
                    f"{_yn(rec['craw_ok'])} / {_yn(rec['drawing_maps_back'])}"
                    f"{'' if rec['drawing_ports_map_back'] in (None, True) else ' (ports: NO)'} | "
                    f"{'-' if rec['DF'] is None else format(rec['DF'], '.2f')} | "
                    f"{'-' if rec['gate_side_agree'] is None else format(rec['gate_side_agree'], '.2f')} |")
    text = "\n".join(rows)
    print(text)
    if a.md:
        Path(a.md).write_text(text + "\n", encoding="utf-8")
    (nsx / "SUMMARY.json").write_text(json.dumps(out, indent=1, default=str) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
