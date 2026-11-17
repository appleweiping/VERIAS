"""Convert every harvested analog-canvas Gallery entry to the Drawing IR and check it against its dataset netlist.

For each entry on disk (data/external/gallery/<source>/entries/<id>.json.gz, see harvest_gallery.py):
  * read it with n2s.io.gallery.read_gallery_project -> Drawing (validation in meta['check'])
  * write data/external/gallery_ir/<source>/<id>.json (Drawing.to_json)
  * parse the dataset's own netlist (source_netlists/<id>.json) with netlist.parse_netlist
  * record whether graph.equivalent(dataset, drawing) holds in modes
        nobulk      : drawing.to_circuit(), MOS bulk ignored
        strict      : drawing.to_circuit() (pins as drawn; a hidden MOS bulk pin is absent)
        nobulk_full : gallery.full_circuit(drawing) (hidden bulk / control pins restored), bulk ignored
        strict_full : gallery.full_circuit(drawing)
        loose       : full_circuit, bulk ignored, ground-named nets merged into one, independent-source polarity
                      ignored (the notation differences the Gallery verdicts call 'match'/'notation')
    with a per-check time limit; exceptions and timeouts are recorded, never dropped.

Reader cross-check: each entry is also read as a bare project (canvas wiring and name claims only, without the
extracted netlist); `canvas_agrees` records whether both readings give the same partition of drawn pins into nets.

Outputs
  data/external/gallery_ir/<source>/<id>.json   the IR (gitignored with data/external/)
  data/external/gallery_ir/table.jsonl          one row per entry
  data/gallery_ir_summary.json                  counts by source x verdict x parse status x equivalence (small;
                                                committed)

Usage: python3 scripts/r7/build_gallery_ir.py [--sources analoggenie,circuitthink] [--workers 8] [--limit N]
"""
from __future__ import annotations

import argparse
import json
import os
import signal
import sys
import time
import traceback
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

import networkx as nx  # noqa: E402
from networkx.algorithms import isomorphism as iso  # noqa: E402

from n2s.graph import _role_label, equivalent, net_class  # noqa: E402
from n2s.io.gallery import SNAP_GRID, full_circuit, load_entry, read_gallery_project  # noqa: E402
from n2s.netlist import Circuit, flatten_circuit, is_ground_by_name, parse_netlist  # noqa: E402

GALLERY = ROOT / "data" / "external" / "gallery"
OUT = ROOT / "data" / "external" / "gallery_ir"
SUMMARY = ROOT / "data" / "gallery_ir_summary.json"
MODES = (("nobulk", "nobulk", False), ("strict", "strict", False),
         ("nobulk_full", "nobulk", True), ("strict_full", "strict", True), ("loose", "loose", True))


POLARITY_FREE = {"isrc", "vsrc"}


def loose_graph(c: Circuit) -> nx.Graph:
    """graph.circuit_graph(c, 'nobulk') with every ground-named net merged into one node and the two pins of
    independent sources unlabelled (polarity-free)."""
    g = nx.Graph()
    for d in c.devices:
        dn = ("D", d.name)
        g.add_node(dn, label=d.kind if d.kind != "subckt" else f"sub:{d.model.lower()}")
        for role, net in d.pins.items():
            if d.kind in ("nmos", "pmos") and role == "b":
                continue
            nn = ("N", "0" if is_ground_by_name(net) else net)
            if nn not in g:
                g.add_node(nn, label=net_class(nn[1]))
            lab = "t" if d.kind in POLARITY_FREE else _role_label(d.kind, role)
            if g.has_edge(dn, nn):
                g[dn][nn]["roles"] = tuple(sorted(g[dn][nn]["roles"] + (lab,)))
            else:
                g.add_edge(dn, nn, roles=(lab,))
    g.remove_nodes_from([n for n in list(g.nodes) if n[0] == "N" and g.degree(n) == 0])
    return g


def loose_equivalent(a: Circuit, b: Circuit, _mode: str = "") -> bool:
    ga, gb = loose_graph(a), loose_graph(b)
    if ga.number_of_nodes() != gb.number_of_nodes() or ga.number_of_edges() != gb.number_of_edges():
        return False
    return iso.GraphMatcher(ga, gb, node_match=lambda x, y: x["label"] == y["label"],
                            edge_match=lambda x, y: x["roles"] == y["roles"]).is_isomorphic()


class _Timeout(Exception):
    pass


def _alarm(_signum, _frame):
    raise _Timeout()


def dataset_circuit(text: str, name: str) -> Circuit:
    """The dataset netlist as a Circuit. A netlist whose devices all sit inside .subckt blocks is read as its
    top-most block (one no other block instantiates), flattened through the other blocks."""
    c = parse_netlist(text, name=name)
    if c.devices or not c.subckts:
        return c
    used = {d.model for s in c.subckts.values() for d in s.devices if d.kind == "subckt"}
    tops = [n for n in c.subckts if n not in used] or list(c.subckts)
    top = c.subckts[tops[-1]]
    holder = Circuit(name=name, devices=list(top.devices), ports=list(top.ports), subckts=dict(c.subckts))
    return flatten_circuit(holder) if any(d.kind == "subckt" and d.model in c.subckts for d in top.devices) else holder


def _equiv(a, b, mode: str, timeout: float):
    signal.signal(signal.SIGALRM, _alarm)
    signal.setitimer(signal.ITIMER_REAL, timeout)
    try:
        return bool(loose_equivalent(a, b) if mode == "loose" else equivalent(a, b, mode))
    except _Timeout:
        return "timeout"
    except Exception as e:  # recorded, never dropped
        return f"error: {type(e).__name__}"
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def pin_partition(dr) -> set:
    """Drawn pins grouped by net (a pin without a net is its own group)."""
    groups: dict = {}
    for d in dr.devices.values():
        for r, p in d.pins.items():
            groups.setdefault(p.net or ("", d.name, r), set()).add((d.name, r))
    return {frozenset(v) for v in groups.values()}


def convert(job: dict) -> dict:
    src, eid = job["source"], job["id"]
    row = {"source": src, "id": eid, **job["meta"]}
    try:
        entry = load_entry(job["entry"])
        dr = read_gallery_project(entry)
    except Exception as e:
        row.update(read="error", read_error=f"{type(e).__name__}: {e}"[:300],
                   trace=traceback.format_exc()[-800:])
        return row
    try:
        bare = read_gallery_project(json.loads(entry["projectText"]), check=False)
        row["canvas_agrees"] = pin_partition(bare) == pin_partition(dr)
    except Exception as e:  # recorded, never dropped
        row["canvas_agrees"] = f"error: {type(e).__name__}"
    c, p = dr.meta["check"], dr.meta["parse"]
    if job["out"]:
        out = Path(job["out"])
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_suffix(".json.tmp")
        tmp.write_text(dr.to_json(), encoding="utf-8")
        os.replace(tmp, out)
    row.update(
        read="ok", devices=c["devices"], instances=c["instances"], cards=c["cards"], wires=c["wires"],
        junctions=len(dr.junctions), labels=dict(c["labels"]), segments=c["segments"],
        axis_share=c["axis_aligned_share"], check_ok=c["ok"], failed=c["failed"],
        instance_types=p["instance_types"], unmapped_types=p["unmapped_types"],
        unreachable=sorted(c["unreachable_nets"]), unreachable_explained=c["unreachable_explained"],
        shorts=len(c["shorts"]), label_shorts=len(c["label_shorts"]), pins_without_net=len(c["pins_without_net"]),
        floating_labels=len(c["floating_labels"]), labels_snapped=c["labels_snapped"],
        unrouted=len(p.get("unrouted", [])), unmapped_cards=len(p["unmapped_cards"]),
        devices_without_card=len(p["devices_without_card"]), card_order_fixed=len(p["card_order_fixed"]),
        canvas_group_conflicts=len(p["canvas_group_conflicts"]), hierarchical=bool(dr.meta["subdocuments"]),
        label_nets=len(c["net_components_gt1"]),
    )
    # ------------------------------------------------------------ dataset netlist
    sn = Path(job["srcnet"]) if job["srcnet"] else None
    if sn is None or not sn.exists():
        row["ds_parse"] = "missing"
        return row
    try:
        text = load_entry(sn).get("sourceNetlist") or ""
    except Exception as e:
        row.update(ds_parse="error", ds_error=f"read: {type(e).__name__}")
        return row
    if not text.strip():
        row["ds_parse"] = "empty"
        return row
    try:
        ds = dataset_circuit(text, eid)
    except Exception as e:
        row.update(ds_parse="error", ds_error=f"{type(e).__name__}: {e}"[:200])
        return row
    if not ds.devices:
        row["ds_parse"] = "empty"
        return row
    row["ds_parse"] = "ok"
    row["ds_devices"] = len(ds.devices)
    drawn, full = dr.to_circuit(), full_circuit(dr)
    row["eq"] = {key: _equiv(ds, full if use_full else drawn, mode, job["timeout"])
                 for key, mode, use_full in MODES}
    return row


def _first(*paths: Path) -> Path | None:
    return next((q for q in paths if q.exists()), None)


def jobs_for(gallery: Path, out: Path | None, sources, limit, timeout):
    """One job per entry on disk (`<source>/entries/<id>.json.gz`); dataset netlists and the comparisons list
    may be plain or gzipped JSON."""
    jobs = []
    for sdir in sorted(p for p in gallery.iterdir() if (p / "entries").is_dir()):
        src = sdir.name
        if sources and src not in sources:
            continue
        rows = {}
        cmp_path = _first(sdir / "comparisons.json", sdir / "comparisons.json.gz")
        if cmp_path is not None:
            for r in load_entry(cmp_path).get("comparisons", []):
                rows[r["id"]] = r
        files = sorted((sdir / "entries").glob("*.json.gz"))
        if limit:
            files = files[:limit]
        for f in files:
            eid = f.name[: -len(".json.gz")]
            r = rows.get(eid) or {}
            meta = {"verdict": r.get("verdict") or "none", "category": r.get("category", ""),
                    "families": r.get("families", []), "components": r.get("components")}
            sn = _first(sdir / "source_netlists" / f"{eid}.json", sdir / "source_netlists" / f"{eid}.json.gz")
            jobs.append({"source": src, "id": eid, "entry": str(f), "srcnet": str(sn) if sn else "",
                         "out": str(out / src / f"{eid}.json") if out else "", "meta": meta,
                         "timeout": timeout})
    return jobs


def _type_key(t: str) -> str:
    return "hierarchical-symbol-*" if t.startswith("hierarchical-symbol") else t


def type_inventory(rows: list[dict]) -> dict:
    """Every instance type of the top documents: instances, entries, sources, kinds it was given, the definition
    signatures [deviceClass, mosBulkClass, len(pinOrder), target kind] (so a test can re-derive the kind with the
    current reader) and whether an explicit rule named it."""
    inv: dict = {}
    for r in rows:
        if r.get("read") != "ok":
            continue
        for t, tt in (r.get("instance_types") or {}).items():
            k = _type_key(t)
            cur = inv.setdefault(k, {"n": 0, "entries": 0, "sources": Counter(), "kinds": Counter(),
                                     "signatures": [], "explicit": True})
            cur["n"] += tt["n"]
            cur["entries"] += 1
            cur["sources"][r["source"]] += 1
            cur["kinds"][tt["kind"]] += tt["n"]
            cur["explicit"] = cur["explicit"] and bool(tt["explicit"])
            sig = tt.get("signature")
            if sig is not None and sig not in cur["signatures"]:
                cur["signatures"].append(sig)
    return {k: {**v, "sources": dict(sorted(v["sources"].items())), "kinds": dict(v["kinds"].most_common())}
            for k, v in sorted(inv.items(), key=lambda kv: (-kv[1]["n"], kv[0]))}


def summarize(rows: list[dict], args) -> dict:
    keys = [k for k, _m, _f in MODES]
    by: dict = defaultdict(lambda: defaultdict(lambda: defaultdict(Counter)))
    per_source: dict = defaultdict(Counter)
    failures: dict = defaultdict(list)
    unmapped: dict = defaultdict(list)
    for r in rows:
        src = r["source"]
        ps = per_source[src]
        ps["entries"] += 1
        if r["read"] != "ok":
            ps["read_error"] += 1
            failures["read_error"].append(f"{r['id']}: {r.get('read_error', '')}")
            continue
        ps["read_ok"] += 1
        ps["check_ok"] += bool(r["check_ok"])
        for k in r.get("failed", []):
            ps[f"check_failed_{k}"] += 1
        ps["entries_with_unmapped_types"] += bool(r.get("unmapped_types"))
        for t in r.get("unmapped_types", []):
            if len(unmapped[_type_key(t)]) < 20:
                unmapped[_type_key(t)].append(f"{src}/{r['id']}")
        for k in ("shorts", "label_shorts", "pins_without_net", "unmapped_cards", "devices_without_card",
                  "canvas_group_conflicts", "card_order_fixed", "floating_labels", "unrouted"):
            ps[f"entries_with_{k}"] += bool(r[k])
        ps["entries_with_unreachable"] += bool(r["unreachable"])
        ps["entries_unreachable_explained_by_canvas_unrouted"] += bool(r["unreachable"]) and \
            set(r["unreachable"]) <= set(r["unreachable_explained"])
        ps["entries_with_label_nets"] += bool(r["label_nets"])
        ps["canvas_partition_agrees"] += r.get("canvas_agrees") is True
        if r.get("canvas_agrees") is not True and len(failures["canvas_partition_differs"]) < 100:
            failures["canvas_partition_differs"].append(f"{src}/{r['id']}")
        ps["hierarchical"] += bool(r["hierarchical"])
        ps["devices"] += r["devices"]
        ps["segments"] += r["segments"]
        ps["axis_aligned_segments"] += round(r["axis_share"] * r["segments"])
        if not r["check_ok"]:
            why = []
            if r["unreachable"]:
                why.append("unreachable " + ",".join(r["unreachable"])
                           + (" (canvas unrouted)" if set(r["unreachable"]) <= set(r["unreachable_explained"]) else ""))
            for k in ("shorts", "label_shorts", "pins_without_net", "unmapped_cards", "devices_without_card"):
                if r[k]:
                    why.append(f"{k}={r[k]}")
            if "devices_ne_cards" in r.get("failed", []):
                why.append(f"devices={r['devices']} cards={r['cards']}")
            if "devices_lost" in r.get("failed", []):
                why.append(f"devices={r['devices']} instances={r['instances']}")
            if "route_endpoints_unresolved" in r.get("failed", []):
                why.append("route endpoints unresolved")
            failures["check_failed"].append(f"{src}/{r['id']}: " + "; ".join(why))
        cell = by[src][r["verdict"]][r["ds_parse"]]
        cell["n"] += 1
        cell["check_ok"] += bool(r["check_ok"])
        for k in keys:
            v = (r.get("eq") or {}).get(k)
            if v is True:
                cell[k] += 1
            elif isinstance(v, str):
                cell[f"{k}_{v.split(':')[0]}"] += 1
                if len(failures[f"eq_{v.split(':')[0]}"]) < 50:
                    failures[f"eq_{v.split(':')[0]}"].append(f"{src}/{r['id']} {k}")
        if r["ds_parse"] == "error":
            failures["ds_parse_error"].append(f"{src}/{r['id']}: {r.get('ds_error', '')}")
    for ps in per_source.values():
        ps["axis_aligned_share"] = round(ps["axis_aligned_segments"] / ps["segments"], 4) if ps["segments"] else 1.0
    totals = Counter()
    for src in by:
        for verdict in by[src]:
            for parse in by[src][verdict]:
                for k, v in by[src][verdict][parse].items():
                    totals[f"{verdict}|{parse}|{k}"] += v
    return {
        "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "reader": "src/n2s/io/gallery.py (read_gallery_project)",
        "script": "scripts/r7/build_gallery_ir.py",
        "modes": {k: (f"graph.equivalent(dataset, {'full_circuit' if f else 'to_circuit'}(drawing), '{m}')"
                      if m != "loose" else "loose_equivalent(dataset, full_circuit(drawing)): nobulk, ground nets "
                      "merged, source polarity free")
                  for k, m, f in MODES},
        "settings": {"equivalence_timeout_s": args.timeout, "geometric_tolerance": "0.25 * grid",
                     "free_label_snap_grid_steps": SNAP_GRID},
        "notes": [
            "verdict 'none' = harvested entry without a comparison row (AnalogGenie extras); no dataset netlist.",
            "ds_parse: ok | empty (no devices, e.g. image2net figure-only) | missing | error.",
            "strict on to_circuit() cannot hold for 3-terminal MOS drawings: the bulk pin is hidden; see *_full.",
            ("check_ok = no unreachable net, no geometric or label short, no pin without net, every endpoint "
             "resolved, every card mapped and every device carded, devices == cards == device instances "
             "(per_source check_failed_<condition> counts each failed condition)."),
            ("instance_types = every instance type of the top documents (hierarchical-symbol-* collapsed) with the "
             "kinds it was given and its definition signatures; unmapped_types = types named only by a fallback "
             "(card letter / type name), which tests/round7/test_gallery.py rejects."),
            ("canvas_partition_agrees = the bare-project reading (canvas wiring + name claims, no extracted "
             "netlist) partitions the drawn pins into the same nets as the netlist-backed reading."),
        ],
        "per_source": {s: dict(v) for s, v in sorted(per_source.items())},
        "by_source_verdict_parse": {s: {v: {p: dict(c) for p, c in sorted(pp.items())}
                                        for v, pp in sorted(vv.items())} for s, vv in sorted(by.items())},
        "totals_by_verdict_parse": dict(sorted(totals.items())),
        "instance_types": type_inventory(rows),
        "unmapped_types": {k: v for k, v in sorted(unmapped.items())},
        "failures": {k: sorted(v) for k, v in sorted(failures.items())},
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--gallery", default=str(GALLERY), help="harvest root (<source>/entries/<id>.json.gz)")
    ap.add_argument("--out", default=str(OUT), help="IR output root (<source>/<id>.json)")
    ap.add_argument("--sources", default="", help="comma-separated subset (default: all on disk)")
    ap.add_argument("--limit", type=int, default=0, help="first N entries per source (0 = all)")
    ap.add_argument("--workers", type=int, default=min(8, os.cpu_count() or 1))
    ap.add_argument("--timeout", type=float, default=20.0, help="seconds per equivalence check")
    ap.add_argument("--no-ir", action="store_true", help="do not write the per-entry IR files")
    ap.add_argument("--summary", default=str(SUMMARY))
    ap.add_argument("--table", default="", help="per-entry table (default: <out>/table.jsonl)")
    args = ap.parse_args(argv)
    sources = {s for s in args.sources.split(",") if s}
    out = Path(args.out)
    args.table = args.table or str(out / "table.jsonl")
    jobs = jobs_for(Path(args.gallery), None if args.no_ir else out, sources, args.limit, args.timeout)
    t0 = time.time()
    if args.workers > 1:
        with ProcessPoolExecutor(args.workers) as ex:
            rows = list(ex.map(convert, jobs, chunksize=4))
    else:
        rows = [convert(j) for j in jobs]
    Path(args.table).parent.mkdir(parents=True, exist_ok=True)
    with open(args.table, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    summary = summarize(rows, args)
    summary["elapsed_s"] = round(time.time() - t0, 1)
    summary["entries"] = len(rows)
    Path(args.summary).write_text(json.dumps(summary, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(rows)} entries in {summary['elapsed_s']} s -> {args.summary}")
    for s, v in summary["per_source"].items():
        print(f"  {s:16s} entries={v['entries']} read_ok={v.get('read_ok', 0)} check_ok={v.get('check_ok', 0)}")
    if summary["unmapped_types"]:
        print("  WARNING: instance types without an explicit kind rule: " + ", ".join(summary["unmapped_types"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
