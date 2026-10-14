"""I5 E1 factorial attribution runner (WP-F; I5 §5.5, §8.1b; METHOD_V3 §7.1).

One job = (circuit, placer P, seed, repeat). The placement is computed once per job and shared by every cell of the
job: orientation O x router R x representation (rails/ports) x labels L. Every cell climbs the pitch ladder with no label
fallback (L stays controlled) and is gated by the certificate (binding.verify_file `sound`, when WP-C's verifier is
present) and, alongside, by the round-2 gate (graph.equivalent 'strict' on the re-read draw.io). A cell that fails the
gate at every rung, or a job that hits the timeout, is an ITT failure (rows are written; analyze_factorial ranks them
worst).

Blocks (I5 §8.1b; --blocks):
  core    P {anchor, reduced, cfree, template, elk, weave} x O {none, heuristic+local} x R {anchor, anchor_rrr0, blind0,
          libavoid} x stub/terminal x L none
  elk_ia  P {anchor, elk} x O {none, heuristic+local} x R elk_ia x free/terminal
  repr    P {anchor, elk} x O heuristic+local x R {anchor, libavoid} x {stub, routed} x {terminal, label}
  labels  P {anchor, elk, weave} x O heuristic+local x R anchor x L {none, llm}   (llm = saved intents, --intent-run)
  search  P {anchor, reduced} x seeds 0..3 (K = 4 offline selection in analyze_factorial)
  libavoid_gate  P anchor x O heuristic+local x R {anchor, libavoid} (plan §5.1: libavoid certified on >= 90% of AG-dev)
Placements elk / weave are slot mappings (placers.from_drawing) of the saved native drawings of --baseline-run when they
exist, else of a live layout-only run; their fidelity (tau_x, tau_y) is written per row.

Rows (JSONL, resumable by (id, P, seed, repeat)): levels id, set, n_dev, tier, P, O, R, rep_rails, rep_ports, L, K,
seed, repeat, block; gates rung_cert, rung_r2, cert_ok, exact_topo (r2 gate), cert_fail_reason; geometry crossings,
crossings_* (when metrics decomposes them), bends, wirelength_per_dev, area_per_dev, label_wire_syms, n_labels; contacts
contact_t / contact_pin / contact_overlap (every row); records symmetry_* and fallbacks (placement attributes when
place.py sets them), route statistics; timing t_place, t_realize, t_cell, timeout; environment ortools_version, workers,
profile, engine config key; fid_* for slot mappings.

Usage (server; launch_r3_factorial.sh pins the environment):
  python scripts/run_factorial.py --set ag_abl --blocks core --out <dir>/factorial.jsonl --workers 6
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import signal
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

RUNS = Path("/media/lenovo/data2/netlist2schematic/runs")
PITCH_LADDER = [(160, 140), (200, 170), (240, 200), (300, 240)]     # = agent.PITCH_LADDER (round 2)
METRIC_KEYS = ("crossings", "crossings_diffnet", "crossings_same_net", "crossings_rail", "netless_wires", "bends",
               "wirelength", "wirelength_per_dev", "area_per_dev", "n_labels", "label_wire_syms", "symbol_overlaps",
               "wire_through_symbol", "collinear_overlaps", "dangling_ends", "convention_score", "ports_named",
               "ports_total")

BLOCKS = {
    "core": dict(P=("anchor", "reduced", "cfree", "template", "elk", "weave"), O=("none", "heuristic+local"),
                 R=("anchor", "anchor_rrr0", "blind0", "libavoid"), REP=(("stub", "terminal"),), L=("none",),
                 seeds=(0,)),
    "elk_ia": dict(P=("anchor", "elk"), O=("none", "heuristic+local"), R=("elk_ia",), REP=(("free", "terminal"),),
                   L=("none",), seeds=(0,)),
    "repr": dict(P=("anchor", "elk"), O=("heuristic+local",), R=("anchor", "libavoid"),
                 REP=(("stub", "terminal"), ("routed", "terminal"), ("stub", "label"), ("routed", "label")),
                 L=("none",), seeds=(0,)),
    "labels": dict(P=("anchor", "elk", "weave"), O=("heuristic+local",), R=("anchor",), REP=(("stub", "terminal"),),
                   L=("none", "llm"), seeds=(0,)),
    "search": dict(P=("anchor", "reduced"), O=("heuristic+local",), R=("anchor",), REP=(("stub", "terminal"),),
                   L=("none",), seeds=(0, 1, 2, 3)),
    # plan §5.1 10-24 libavoid gate: libavoid certified at some rung on >= 90% of AG-dev (ANCHOR's router alongside)
    "libavoid_gate": dict(P=("anchor",), O=("heuristic+local",), R=("anchor", "libavoid"), REP=(("stub", "terminal"),),
                          L=("none",), seeds=(0,)),
}


class JobTimeout(Exception):
    pass


def _alarm(signum, frame):  # noqa: ARG001
    raise JobTimeout()


def _cert(c, txt):
    """(cert_ok, reason, fields) from the name-bound certificate; (None, 'unavailable', {}) without WP-C's verifier."""
    try:
        from n2s.binding import verify_file
        v = verify_file(c, txt)
    except NotImplementedError:
        return None, "unavailable", {}
    except Exception as e:  # noqa: BLE001
        return False, f"error:{type(e).__name__}", {}
    codes = sorted({i.code for i in v.errors()}) if hasattr(v, "errors") else []
    return bool(v.sound), ";".join(codes)[:200], {"exact_bound": bool(v.sound), "exact_attr": v.exact_attr,
                                                 "cert_verified": bool(v.verified), "verify_undecided": v.undecided}


def ladder(c, st, pl, cfg, labels, router):
    """First passing rung under the certificate and under the round-2 gate; the kept drawing is the certificate's
    (the round-2 gate's when the certificate is unavailable)."""
    from n2s.drawio import read_drawio, to_drawio
    from n2s.extract import extract
    from n2s.graph import equivalent
    from n2s.realize import realize
    t0 = time.time()
    first = {"cert": None, "r2": None}
    keep, last = {}, None
    cert_available = True
    for k, pitch in enumerate(PITCH_LADDER):
        sch = realize(c, pl, st, label_nets=set(labels), pitch=pitch, cfg=cfg, router=router)
        txt = to_drawio(sch)
        ok2 = bool(equivalent(c, extract(read_drawio(txt))[0], "strict"))
        okc, why, cf = _cert(c, txt)
        if okc is None:
            cert_available = False
        last = (k, sch, txt, ok2, okc, why, cf)
        if ok2 and first["r2"] is None:
            first["r2"], keep["r2"] = k, last
        if okc and first["cert"] is None:
            first["cert"], keep["cert"] = k, last
        if first["r2"] is not None and (first["cert"] is not None or not cert_available):
            break
    tag = "cert" if cert_available else "r2"
    k, sch, txt, ok2, okc, why, cf = keep.get(tag, last)
    import hashlib
    row = {"rung_cert": -1 if first["cert"] is None else first["cert"], "rung_r2": -1 if first["r2"] is None else first["r2"],
           "cert_ok": okc, "cert_fail_reason": "" if okc else why, "exact_topo": ok2, "gate": tag, "rung_kept": k,
           "draw_hash": hashlib.sha256(txt.encode()).hexdigest()[:16], "t_realize": round(time.time() - t0, 2), **cf}
    return sch, row


def _orient(c, pl, st, P, O, src_flips):
    from n2s.placers import orient
    plc = copy.deepcopy(pl)
    if P == "anchor" and O in ("heuristic", "heuristic+local"):
        return plc                       # place.py already chose gate sides with its symmetry groups
    return orient(c, plc, st, O, src_flips)


def _source_drawing(cid, P, baseline_run):
    if not baseline_run:
        return None
    art = RUNS / baseline_run / "artifacts"
    f = art / (f"{cid}__elk__elk.drawio" if P == "elk" else f"{cid}__weave__weave.drawio")
    return f if f.exists() else None


def _labels(cid, intent_run):
    if not intent_run:
        return []
    p = RUNS / intent_run / "artifacts" / f"{cid}__agent_labels__claude-sonnet-5.intent.json"
    if not p.exists():
        return []
    return list((json.loads(p.read_text()).get("intent") or {}).get("label_nets") or [])


def job(item, P, seed, repeat, block, a):
    import ortools
    from n2s import datasets as D
    from n2s.config import EngineConfig, Repr
    from n2s.contacts import contact_audit
    from n2s.pipeline import evaluate
    from n2s.placers import PLACERS
    from n2s.recognize import recognize
    spec = BLOCKS[block]
    c, cid = item["circuit"], item["id"]
    base_cfg = EngineConfig.active()
    base = {"id": cid, "set": a.set, "n_dev": len(c.devices), "tier": D.size_tier(len(c.devices)), "P": P,
            "seed": seed, "K": seed + 1, "repeat": repeat, "block": block, "profile": base_cfg.profile,
            "cfg_key": base_cfg.key(), "ortools_version": ortools.__version__,
            "workers": int(os.environ.get("N2S_CPSAT_WORKERS", base_cfg.workers)),
            "pythonhashseed": os.environ.get("PYTHONHASHSEED")}
    rows = []
    signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(a.timeout)
    try:
        st = recognize(c)
        t = time.time()
        src = _source_drawing(cid, P, a.baseline_run) if P in ("elk", "weave") else None
        pl = PLACERS[P](c, st, seed=seed, cfg=base_cfg, source=src)
        base["t_place"] = round(time.time() - t, 2)
        for k in ("status", "n_rows", "n_cols"):
            base[f"place_{k}"] = getattr(pl, k, None)
        for k in ("symmetry_enforced", "symmetry_softened", "symmetry_dropped", "fallbacks", "time_capped", "n_solves"):
            v = getattr(pl, k, None)
            if v is not None:
                base[k] = len(v) if isinstance(v, (list, dict, set, tuple)) else v
        fid = getattr(pl, "fidelity", None) or {}
        base.update({f"fid_{k}": v for k, v in fid.items()})
        src_flips = getattr(pl, "src_flips", {}) or {}
        llm_labels = _labels(cid, a.intent_run)
        for O in spec["O"]:
            for R in spec["R"]:
                for rails, ports in spec["REP"]:
                    for L in spec["L"]:
                        tc = time.time()
                        r = dict(base, O=O, R=R, rep_rails=rails, rep_ports=ports, L=L)
                        try:
                            plo = _orient(c, pl, st, P, O, src_flips)
                            cfg = base_cfg.replace(gate_side=O, router={"name": R},
                                                   representation=Repr(rails=rails, ports=ports, label_fallback=False))
                            labels = llm_labels if L == "llm" else []
                            r["n_label_nets"] = len(labels)
                            sch, lad = ladder(c, st, plo, cfg, labels, R)
                            r.update(lad)
                            ev = evaluate(c, sch, st)
                            r.update({k: ev.get(k) for k in METRIC_KEYS if k in ev})
                            au = contact_audit(sch, c)
                            r.update(contact_t=au["t_contact"], contact_pin=au["pin_touch"], contact_overlap=au["overlap"],
                                     contact_coincide=au["pin_coincide"])
                            rs = sch.meta.get("route_stats") or {}
                            r.update({f"route_{k}": v for k, v in rs.items() if isinstance(v, (int, float, str))})
                            r["route_failed_nets"] = len(sch.meta.get("route_failed_nets") or [])
                            if R == "elk_ia":
                                r.update({f"fid_ia_{k}": v for k, v in (sch.meta.get("fidelity") or {}).items()})
                            r["g_nr"] = sch.meta.get("g_nr")
                        except JobTimeout:
                            raise
                        except Exception as e:  # noqa: BLE001
                            r["error"] = repr(e)[:300]
                            r["trace"] = traceback.format_exc()[-600:]
                        r["t_cell"] = round(time.time() - tc, 2)
                        r["timeout"] = False
                        rows.append(r)
    except JobTimeout:
        rows.append(dict(base, timeout=True, error=f"job timeout {a.timeout}s"))
    except Exception as e:  # noqa: BLE001
        rows.append(dict(base, timeout=False, error=repr(e)[:300], trace=traceback.format_exc()[-800:]))
    finally:
        signal.alarm(0)
    return rows


def main():
    import multiprocessing as mp
    from concurrent.futures import ProcessPoolExecutor, as_completed

    from run_bench import load_set
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", default="ag_abl")
    ap.add_argument("--blocks", default="core")
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--timeout", type=int, default=900, help="job timeout in seconds (ITT failure)")
    ap.add_argument("--repeats", type=int, default=1, help="repeat each job (noise band / determinism)")
    ap.add_argument("--ids", default="")
    ap.add_argument("--max-dev", type=int, default=10 ** 6)
    ap.add_argument("--placers", default="", help="restrict P levels")
    ap.add_argument("--baseline-run", default="A3_dev", help="run whose saved ELK / Weave drawings are slot-mapped")
    ap.add_argument("--intent-run", default="A3_dev", help="run whose saved LLM label intents give L=llm")
    a = ap.parse_args()
    assert a.workers <= 6, "the server is shared: at most 6 worker processes"
    items = load_set(a.set, 15, 0)
    if a.ids:
        keep = set(a.ids.split(","))
        items = [it for it in items if it["id"] in keep]
    items = [it for it in items if len(it["circuit"].devices) <= a.max_dev]
    only = set(a.placers.split(",")) if a.placers else None
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        for ln in out.read_text().splitlines():
            if ln.strip():
                r = json.loads(ln)
                if not r.get("timeout"):
                    done.add((r["id"], r["P"], r["seed"], r.get("repeat", 0), r.get("block")))
    jobs = []
    for block in a.blocks.split(","):
        spec = BLOCKS[block]
        for it in items:
            for P in spec["P"]:
                if only and P not in only:
                    continue
                for seed in spec["seeds"]:
                    for rep in range(a.repeats):
                        if (it["id"], P, seed, rep, block) not in done:
                            jobs.append((it, P, seed, rep, block))
    jobs.sort(key=lambda j: -len(j[0]["circuit"].devices))
    print(f"{len(items)} circuits, {len(jobs)} jobs", flush=True)
    with ProcessPoolExecutor(a.workers, mp_context=mp.get_context("fork")) as ex:
        futs = {ex.submit(job, it, P, s, rep, b, a): (it["id"], P, s, rep, b) for it, P, s, rep, b in jobs}
        for k, f in enumerate(as_completed(futs)):
            try:
                rows = f.result()
            except Exception as e:  # noqa: BLE001
                i, P, s, rep, b = futs[f]
                rows = [{"id": i, "P": P, "seed": s, "repeat": rep, "block": b, "error": repr(e)[:200]}]
            with open(out, "a") as fh:
                for r in rows:
                    fh.write(json.dumps(r, sort_keys=True) + "\n")
            r0 = rows[0]
            print(f"[{k + 1}/{len(jobs)}] {futs[f]} rows={len(rows)} x={r0.get('crossings')} cert={r0.get('cert_ok')} "
                  f"r2={r0.get('exact_topo')} err={str(r0.get('error', ''))[:80]}", flush=True)


if __name__ == "__main__":
    main()
