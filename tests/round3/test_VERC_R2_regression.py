"""Regression gate R-2 (ROUND3_PLAN.md §3.1; I2 MVV item 8): the production `binding.verify_file` reproduces the I2 v3
prototype (`r3/I2/fin2/I2_verify_v3.py`, output `r3/I2/fin2/rescore_v3.jsonl`) on every saved drawing of the 19
published runs, field by field: `sound`, `cause`, `complete` under the three prototype policies, and `orbit_size`.

Policies (as in `r3/I2/fin2/I2_rescore_v3.py`):
  sg  round-2 single-ground convention (comparison only): VerifyPolicy(ground_glyph='single_ground',
      enforce_hidden='never') -- the prototype applied neither the text-less-supply nor the hidden-data rule there;
  st  the strict contract with the legacy hidden data enforced (the prototype's R4): enforce_hidden='always';
  dc  st plus a visible typed legend 'ground = G' and Interface.ground_alias = G when the circuit has no node 0 and
      exactly one ground-class net G (decision D1(b));
  dch dc under the production default enforce_hidden='header' (decision D3: legacy hidden wire nets reported,
      not enforced) -- reported, not compared (the prototype has no such column).

Server only (reads `runs/` read-only). As a test: N2S_R2=1 runs it on a small sample. As a script:
  PYTHONPATH=src python tests/round3/test_VERC_R2_regression.py OUT.jsonl [--workers 6] [--runs A3_dev ...]
  PYTHONPATH=src python tests/round3/test_VERC_R2_regression.py --compare OUT.jsonl
"""
from __future__ import annotations

import copy
import dataclasses
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SERVER = Path("/media/lenovo/data2/netlist2schematic")
RUNS_DIR = SERVER / "runs"
PROTO = SERVER / "r3" / "I2" / "fin2" / "rescore_v3.jsonl"
RUNS = ("A3_dev", "A3_devxl_final", "A3_test", "A3_align", "D3_lt", "E3_anon", "E3_anon_decl", "E3_anon_test",
        "E3_anon_test_decl", "B3_backbones", "T3_time", "F_eesch", "C3_abl_nocap", "C3_abl_noflip", "C3_abl_nohint",
        "C3_abl_noislands", "C3_abl_norrr", "C3_abl_nosym")
METHODS = ("agent_labels", "agent_plan", "agent_roles", "agent_seeds", "agent_vis", "rules_bonl", "rules_bon", "rules",
           "elk", "weave", "human", "direct", "eeschematic")
STEM_RE = re.compile(r"^(?P<id>.+?)__(?P<method>" + "|".join(METHODS) + r")__(?P<tag>[^_].*)$")
LEGEND = ('<mxCell id="n2s_alias_legend" value="ground = {g}" style="text;html=0;n2s=alias;fontSize=10;" vertex="1" '
          'parent="1"><mxGeometry x="-2000" y="-2000" width="120" height="16" as="geometry"/></mxCell>')
FIELDS = ("sound", "cause", "complete")
ITEMS = None


def parse_stem(stem):
    m = STEM_RE.match(stem)
    return (m.group("id"), m.group("method"), m.group("tag")) if m else (None, None, None)


def load_items():
    """The reference circuits, loaded exactly as the prototype's harness did (scripts/run_bench.load_set)."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import run_bench as RB
    out = {}
    for name, pt, sd in (("ag_main", 30, 0), ("ag_test", 30, 1), ("align", 0, 0), ("ltspice", 0, 0),
                         ("anon", 15, 0), ("anon_test", 30, 1)):
        try:
            for it in RB.load_set(name, pt, sd):
                out.setdefault(it["id"], it)
        except Exception as e:  # noqa: BLE001
            print("load_set failed", name, repr(e)[:200], file=sys.stderr)
    return out


def declared_ground(c):
    from n2s.netlist import is_ground_by_name
    nets = c.nets()
    g = [n for n in nets if is_ground_by_name(n)]
    return g[0] if ("0" not in nets and len(g) == 1) else None


def verify_row(run, path, items):
    from n2s.binding import VerifyPolicy, verify_file
    stem = Path(path).stem
    cid, method, tag = parse_stem(stem)
    if cid is None or re.fullmatch(r"s\d+", tag.split("__")[-1] or ""):
        return None
    row = {"run": run, "id": cid, "method": method}
    it = items.get(cid)
    if it is None:
        row["error"] = "no item"
        return row
    c = it["circuit"]
    text = Path(path).read_text(encoding="utf-8")
    try:
        g = declared_ground(c)
        text_dc = text.replace("</root>", LEGEND.format(g=g) + "</root>") if g else text
        c_dc = copy.copy(c)
        c_dc.interface = dataclasses.replace(c.interface, ground_alias=g) if g else copy.copy(c.interface)
        for pre, ref, t, pol in (("sg", c, text, VerifyPolicy(ground_glyph="single_ground", enforce_hidden="never")),
                                 ("st", c, text, VerifyPolicy(enforce_hidden="always")),
                                 ("dc", c_dc, text_dc, VerifyPolicy(enforce_hidden="always")),
                                 ("dch", c_dc, text_dc, VerifyPolicy())):
            t0 = time.perf_counter()
            v = verify_file(ref, t, pol)
            row[f"{pre}_sound"], row[f"{pre}_cause"], row[f"{pre}_complete"] = v.sound, v.stats["cause"], v.complete
            row[f"{pre}_complete_native"], row[f"{pre}_verified"] = v.complete_native, v.verified
            row[f"{pre}_undecided"], row[f"{pre}_path"] = v.undecided, v.stats["path"]
            row[f"{pre}_t"] = round(time.perf_counter() - t0, 3)
            if pre == "dc":
                row["orbit_n"], row["orbit_capped"] = v.orbit_size, v.orbit_capped
                row["dc_ports_total"], row["dc_ports_shown"] = v.ports["total"], v.ports["shown"]
                row["dc_ports_native"], row["dc_issues"] = v.ports["native"], ";".join(sorted(v.codes()))[:300]
    except Exception as e:  # noqa: BLE001
        import traceback
        row["error"] = repr(e)[:200]
        row["trace"] = traceback.format_exc()[-800:]
    return row


def _job(args):
    return verify_row(args[0], args[1], ITEMS)


def jobs_for(runs):
    out = []
    for run in runs:
        for p in sorted((RUNS_DIR / run / "artifacts").glob("*.drawio")):
            out.append((run, str(p)))
    return out


def compare(rows, proto_path=PROTO):
    """Field-by-field comparison with the prototype rows. Returns (n_compared, mismatches {field: [keys]}, missing)."""
    proto = {}
    with open(proto_path) as f:
        for line in f:
            r = json.loads(line)
            proto[(r["run"], r["id"], r["method"])] = r
    mism, n, missing = defaultdict(list), 0, []
    for r in rows:
        k = (r["run"], r["id"], r["method"])
        p = proto.get(k)
        if p is None or "error" in r or "error" in p:
            missing.append((k, r.get("error"), p is None))
            continue
        n += 1
        for pre in ("sg", "st", "dc"):
            for f in FIELDS:
                if r.get(f"{pre}_{f}") != p.get(f"{pre}_{f}"):
                    mism[f"{pre}_{f}"].append((k, p.get(f"{pre}_{f}"), r.get(f"{pre}_{f}")))
        if r.get("orbit_n") != p.get("orbit_n"):
            mism["orbit_size"].append((k, p.get("orbit_n"), r.get("orbit_n")))
    keys = {(r["run"], r["id"], r["method"]) for r in rows}
    not_rerun = [k for k in proto if k not in keys]
    return n, dict(mism), missing, not_rerun


def report(rows):
    n, mism, missing, not_rerun = compare(rows)
    print(f"R-2: compared {n} drawings (rows {len(rows)}, prototype rows not re-run {len(not_rerun)}, "
          f"missing/errored {len(missing)})")
    for f in [f"{p}_{x}" for p in ("sg", "st", "dc") for x in FIELDS] + ["orbit_size"]:
        lst = mism.get(f, [])
        print(f"  {f:14s} mismatches {len(lst)}" + ("" if not lst else f"  e.g. {lst[:4]}"))
    for k, err, nop in missing[:10]:
        print("  missing", k, err, "no prototype row" if nop else "")
    d3 = [(r["run"], r["id"], r["method"]) for r in rows if r.get("dc_sound") != r.get("dch_sound")]
    print(f"  D3 (enforce_hidden='header' vs 'always', dc policy): {len(d3)} drawings differ: {d3[:10]}")
    agg = defaultdict(Counter)
    for r in rows:
        a = agg[(r["run"], r["method"])]
        a["n"] += 1
        a["dc_sound"] += r.get("dc_sound") is True
        a["dch_sound"] += r.get("dch_sound") is True
        a["dc_verified"] += r.get("dc_verified") is True
        a["undec"] += bool(r.get("dc_undecided"))
    print("run\tmethod\tn\tdc_sound\tdch_sound\tdc_verified\tundecided")
    for (run, m), a in sorted(agg.items()):
        print(f"{run}\t{m}\t{a['n']}\t{a['dc_sound']}\t{a['dch_sound']}\t{a['dc_verified']}\t{a['undec']}")
    ts = sorted(r["dc_t"] for r in rows if r.get("dc_t") is not None)
    if ts:
        print("dc verify time: median", ts[len(ts) // 2], "p95", ts[int(0.95 * len(ts))], "max", ts[-1], "n", len(ts))
    paths = Counter(r.get("dc_path") for r in rows if r.get("dc_path"))
    print("dc correspondence path:", dict(paths))
    return n, mism, missing


def main(argv):
    global ITEMS
    if argv[0] == "--compare":
        rows = [json.loads(line) for line in open(argv[1])]
        report(rows)
        return
    out = Path(argv[0])
    workers = 6
    runs = list(RUNS)
    if "--workers" in argv:
        workers = int(argv[argv.index("--workers") + 1])
    if "--runs" in argv:
        runs = [a for a in argv[argv.index("--runs") + 1:] if not a.startswith("--")]
    ITEMS = load_items()
    jobs = jobs_for(runs)
    print("jobs", len(jobs), "items", len(ITEMS), file=sys.stderr)
    from multiprocessing import get_context
    rows = []
    with get_context("fork").Pool(workers) as pool:
        for r in pool.imap_unordered(_job, jobs, chunksize=2):
            if r is not None:
                rows.append(r)
    rows.sort(key=lambda r: (r["run"], r["id"], r["method"]))
    with out.open("w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    report(rows)


@pytest.mark.skipif(os.environ.get("N2S_R2") != "1" or not PROTO.exists(), reason="R-2 runs on the server (N2S_R2=1)")
def test_R2_sample_matches_the_prototype():
    """A small R-2 sample (first 40 drawings of A3_dev and A3_align, F_eesch): every compared field equal."""
    items = load_items()
    rows = []
    for run in ("A3_dev", "A3_align", "F_eesch"):
        for run_, p in jobs_for([run])[:40]:
            r = verify_row(run_, p, items)
            if r is not None:
                rows.append(r)
    n, mism, missing = report(rows)
    assert n > 0 and not mism, {k: v[:3] for k, v in mism.items()}


if __name__ == "__main__":
    main(sys.argv[1:])
