"""VER-G (WP-B part 2) -- server harness: WL-pruned topology verdicts against round 2 on the saved drawings, and the
verification time of the 156-device `al_test_vga` (ROUND3_PLAN.md §3.5 row WP-B: "WL-pruned verdicts identical on all
saved drawings; al_test_vga verification < 10 s").

Two entry points:
  * pytest (server only; skipped where the round-2 runs are absent): `al_test_vga` (every saved drawing of it) is
    verified -- exact_topo + exact_topo_nobulk by the WL-pruned VF2 and the name-pinned `graph.verify` -- in < 10 s
    each, with the round-2 verdict where it is known; plus a fixed sample of saved drawings checked against the
    round-2 anonymous VF2.
  * `python tests/round3/test_VERG_saved_drawings.py OUT.jsonl [RUN ...]` (default: the 19 runs, 3,693 drawings, of
    I2's E2 re-verification): per drawing the WL-pruned verdicts (strict / nobulk), the round-2 verdicts (anonymous
    VF2, alarm-limited; where round 2 hits the limit, the recorded verdict of `r3/I2/rescore_all.jsonl`, else of the
    run's own results.jsonl), times, and the name-pinned `verify` outcome (informational: without WP-C's binding the
    drawings' text-less ground glyphs read as node 0, so most AnalogGenie drawings are not bound here); then a
    summary (`--summ OUT.jsonl` reprints it). Workers: VERG_WORKERS (default 6).
"""
from __future__ import annotations

import json
import os
import re
import signal
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
for p in (ROOT / "src", ROOT / "scripts"):
    if p.exists() and str(p) not in sys.path:
        sys.path.insert(0, str(p))

RUNS = Path(os.environ.get("N2S_RUNS", "/media/lenovo/data2/netlist2schematic/runs"))
I2_REF = Path("/media/lenovo/data2/netlist2schematic/r3/I2/rescore_all.jsonl")
RUNSET = ("A3_dev", "A3_devxl_final", "A3_test", "A3_align", "D3_lt", "E3_anon", "E3_anon_decl", "E3_anon_test",
          "E3_anon_test_decl", "B3_backbones", "T3_time", "F_eesch", "C3_abl_nosym", "C3_abl_norrr",
          "C3_abl_noislands", "C3_abl_noflip", "C3_abl_nohint", "C3_abl_nocap")
R2_LIMIT = int(os.environ.get("VERG_R2_LIMIT", "120"))
ITEMS: dict = {}
REF: dict = {}


class _Alarm(Exception):
    pass


def _alarm(signum, frame):
    raise _Alarm()


def load_items() -> dict:
    """Reference circuits of the saved drawings, as I2's re-verification loads them (first set wins per id)."""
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


def load_ref() -> dict:
    """Recorded round-2 verdicts per (run, id, method): I2's re-verification (`anon_strict/nobulk`), else the run's own
    results.jsonl (`exact_strict/nobulk`, recorded by the round-2 evaluate when the drawing was made; used only when
    every row of that key agrees)."""
    out = {}
    if I2_REF.exists():
        for line in I2_REF.open():
            r = json.loads(line)
            if "error" not in r and r.get("anon_strict") is not None:
                out[(r["run"], r["id"], r["method"].lstrip("_"))] = (r.get("anon_strict"), r.get("anon_nobulk"))
    rec = defaultdict(set)
    for run in RUNSET:
        f = RUNS / run / "results.jsonl"
        if not f.exists():
            continue
        for line in f.open():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if "exact_strict" in r and "id" in r and "method" in r:
                rec[(run, r["id"], r["method"])].add((r.get("exact_strict"), r.get("exact_nobulk")))
    for k, vals in rec.items():
        if len(vals) == 1 and k not in out:
            out[k] = next(iter(vals))
    return out


def _stem(path):
    parts = Path(path).stem.rsplit("__", 2)
    if len(parts) < 3 or (parts[2].startswith("s") and parts[2][1:].isdigit()):
        return None, None
    return parts[0], parts[1].lstrip("_")


def _r2(c, ext, mode):
    from n2s.graph import _r2_equivalent
    signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(R2_LIMIT)
    t0 = time.perf_counter()
    try:
        return _r2_equivalent(c, ext, mode), time.perf_counter() - t0
    except _Alarm:
        return None, time.perf_counter() - t0
    finally:
        signal.alarm(0)


def check_drawing(run, path, with_r2=True, with_verify=True) -> dict | None:
    from n2s import graph as G
    from n2s.drawio import read_drawio
    from n2s.extract import extract
    cid, method = _stem(path)
    if cid is None:
        return None
    row = {"run": run, "id": cid, "method": method}
    it = ITEMS.get(cid)
    if it is None:
        row["error"] = "no item"
        return row
    c = it["circuit"]
    try:
        ext, _ = extract(read_drawio(Path(path).read_text(encoding="utf-8"), name=c.name))
        row["n_dev"] = len(c.devices)
        for mode in ("strict", "nobulk"):
            tm = G.topo_match(c, ext, mode, timeout_s=60.0)
            row[f"wl_{mode}"], row[f"t_wl_{mode}"], row[f"wl_path_{mode}"] = tm.equivalent, round(tm.t_ms / 1e3, 3), tm.path
        if with_r2:
            for mode in ("strict", "nobulk"):
                v, t = _r2(c, ext, mode)
                row[f"r2_{mode}"], row[f"t_r2_{mode}"] = v, round(t, 3)
        ref = REF.get((run, cid, method))
        if ref is not None:
            row["ref_strict"], row["ref_nobulk"] = ref
        if with_verify:
            t0 = time.perf_counter()
            v = G.verify(c, ext)
            row["t_verify"] = round(time.perf_counter() - t0, 3)
            row["v_sound"], row["v_path"], row["v_undecided"] = v.sound, v.stats.get("path"), v.undecided
            row["v_exact_attr"], row["v_orbit"] = v.exact_attr, v.orbit_size
    except Exception as e:  # noqa: BLE001
        row["error"] = repr(e)[:300]
    return row


def _init():
    global ITEMS, REF
    ITEMS = load_items()
    REF = load_ref()


def _job(args):
    return check_drawing(*args)


def jobs_for(runs):
    out = []
    for run in runs:
        for p in sorted((RUNS / run / "artifacts").glob("*.drawio")):
            if _stem(p)[0] is not None:
                out.append((run, str(p)))
    return out


def summarize(rows) -> dict:
    s = Counter()
    bad, slow = [], []
    for r in rows:
        s["rows"] += 1
        if "error" in r:
            s["error"] += 1
            continue
        for mode in ("strict", "nobulk"):
            wl, r2, ref = r.get(f"wl_{mode}"), r.get(f"r2_{mode}"), r.get(f"ref_{mode}")
            if wl is None:
                s[f"wl_timeout_{mode}"] += 1
            if r2 is not None:
                s[f"compared_r2_{mode}"] += 1
                if wl != r2:
                    bad.append((r["run"], r["id"], r["method"], mode, wl, r2))
            elif ref is not None:
                s[f"compared_ref_{mode}"] += 1
                s[f"r2_timeout_{mode}"] += 1
                if wl != ref:
                    bad.append((r["run"], r["id"], r["method"], mode, wl, f"ref:{ref}"))
            else:
                s[f"uncompared_{mode}"] += 1
        s["wl_true_strict"] += r.get("wl_strict") is True
        s["v_sound"] += r.get("v_sound") is True
        s["v_undecided"] += bool(r.get("v_undecided"))
        tv = (r.get("t_wl_strict") or 0) + (r.get("t_wl_nobulk") or 0) + (r.get("t_verify") or 0)
        if r["id"] == "al_test_vga" or tv > 10:
            slow.append((r["run"], r["id"], r["method"], r.get("t_wl_strict"), r.get("t_wl_nobulk"), r.get("t_verify"),
                         r.get("t_r2_strict"), r.get("t_r2_nobulk")))
    tw = sorted((r.get("t_wl_strict") or 0) + (r.get("t_wl_nobulk") or 0) for r in rows if "error" not in r)
    tvv = sorted(r.get("t_verify") or 0 for r in rows if "error" not in r)
    out = {"counts": dict(s), "disagreements": bad, "slow_or_al_test_vga": slow}
    if tw:
        out["t_wl_both"] = {"median": tw[len(tw) // 2], "p95": tw[int(0.95 * len(tw))], "max": tw[-1]}
    if tvv:
        out["t_verify"] = {"median": tvv[len(tvv) // 2], "p95": tvv[int(0.95 * len(tvv))], "max": tvv[-1]}
    return out


def main(argv):
    if argv and argv[0] == "--summ":
        print(json.dumps(summarize([json.loads(x) for x in open(argv[1])]), indent=1))
        return
    from multiprocessing import Pool
    out = Path(argv[0])
    runs = argv[1:] or list(RUNSET)
    jobs = jobs_for(runs)
    print("jobs", len(jobs), file=sys.stderr, flush=True)
    rows = []
    with Pool(int(os.environ.get("VERG_WORKERS", "6")), initializer=_init) as pool, out.open("w") as f:
        for r in pool.imap_unordered(_job, jobs, chunksize=1):
            if r is None:
                continue
            rows.append(r)
            f.write(json.dumps(r) + "\n")
            f.flush()
    print(json.dumps(summarize(rows), indent=1))


# ------------------------------------------------------------------------------------------------- pytest entry
needs_runs = pytest.mark.skipif(not (RUNS / "A3_align" / "artifacts").exists(), reason="round-2 runs only on the server")


@pytest.fixture(scope="module")
def items():
    _init()
    return ITEMS


@needs_runs
def test_al_test_vga_verification_under_10_s(items):
    from n2s import graph as G
    from n2s.drawio import read_drawio
    from n2s.extract import extract
    if "al_test_vga" not in items:
        pytest.skip("al_test_vga not loadable here")
    c = items["al_test_vga"]["circuit"]
    files = sorted((RUNS / "A3_align" / "artifacts").glob("al_test_vga__*.drawio"))
    assert files, "no saved al_test_vga drawing"
    for f in files:
        ext, _ = extract(read_drawio(f.read_text(encoding="utf-8"), name=c.name))
        t0 = time.perf_counter()
        ts = G.topo_match(c, ext, "strict", timeout_s=30.0)
        tn = G.topo_match(c, ext, "nobulk", timeout_s=30.0)
        v = G.verify(c, ext)
        dt = time.perf_counter() - t0
        assert dt < 10.0, (f.name, dt, ts.t_ms, tn.t_ms, v.stats.get("t_ms"))
        assert ts.equivalent is not None and tn.equivalent is not None, f.name
        ref = REF.get(("A3_align", "al_test_vga", _stem(f)[1]))
        if ref is not None and ref[0] is not None:
            assert (ts.equivalent, tn.equivalent) == tuple(ref), (f.name, ts.equivalent, tn.equivalent, ref)


@needs_runs
def test_wl_pruned_verdicts_equal_round2_on_a_sample(items):
    jobs = [j for j in jobs_for(("A3_dev", "A3_test", "A3_align", "D3_lt", "F_eesch")) if "al_test_vga" not in j[1]]
    sample = jobs[::max(1, len(jobs) // 60)]
    rows = [r for r in (check_drawing(run, p, with_r2=True, with_verify=False) for run, p in sample) if r]
    summ = summarize(rows)
    assert not summ["disagreements"], summ["disagreements"]
    assert summ["counts"].get("compared_r2_strict", 0) >= 40, summ["counts"]


if __name__ == "__main__":
    main(sys.argv[1:])
