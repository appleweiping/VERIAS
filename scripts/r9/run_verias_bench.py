"""Unified Round-9 VERIAS Benchmark & Ablation Harness (`scripts/r9/run_verias_bench.py`).

Evaluates VERIAS, all 4 single-component ablations (`w/o C1`, `w/o C2`, `w/o C3`, `w/o C4`), `VERIAS-Zero` (0 LLM calls),
`LLM-Direct`, `AMSchem-Official` (on Core40), and deterministic/external baselines (`rules`, `prior`, `elk`, `weave`,
`vb_planner`, `ac_shelf`, `oracle`, `oracle_pin`) behind the common dual-pass `xschem 3.4.4` verification gate.

Strict zero-leakage protocol:
  * On `dev` (`dev_probe30`, `dev_confirm90`): forces `models/r9/spectral_prior_devholdout.pkl`;
  * On `val`, `test`, `core40`, `align`: uses `models/r9/spectral_prior.pkl` (trained exclusively on `r7_bench` `dev`).
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "N2S_CPSAT_WORKERS"):
    os.environ.setdefault(_v, "1")
if os.path.isdir("/home/antigravity/refs/weave/cli"):
    os.environ.setdefault("N2S_WEAVE_DIR", "/home/antigravity/refs/weave/cli")

import argparse
import concurrent.futures as cf
import json
import shutil
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts/r7"))

from n2s import amschem_metrics as AM  # noqa: E402
from n2s import drawcheck as DC  # noqa: E402
from n2s import fidelity as F  # noqa: E402
from n2s.benches import BENCH, BENCHES, reference  # noqa: E402
from n2s.drawing import Drawing, label_nets  # noqa: E402
from n2s.netlist import is_ground, is_supply  # noqa: E402
from n2s.provenance import code_version, file_sha  # noqa: E402
from n2s.spectral_prior import SpectralPrior  # noqa: E402
from n2s.studio.session import Session, sha256  # noqa: E402
from n2s.verias import reference_free_readability, refine_and_arbitrate_from_draft, run_verias_zero  # noqa: E402

ALL_ARMS = (
    "verias",
    "verias_1call",
    "verias_no_c1",
    "verias_no_c2",
    "verias_no_c3",
    "verias_no_c4",
    "verias_draft_only",
    "llm_direct",
    "verias_zero",
    "verias_zero_no_c1",
    "verias_zero_no_c2",
    "verias_zero_no_c3",
    "verias_zero_no_c4",
    "amschem_official",
    "rules",
    "prior",
    "elk",
    "weave",
    "vb_planner",
    "ac_shelf",
    "oracle",
    "oracle_pin",
)

_PRIOR_MEMO: dict[str, SpectralPrior] = {}


def get_spectral_prior(split: str) -> tuple[SpectralPrior | None, str]:
    rel = "models/r9/spectral_prior_devholdout.pkl" if split == "dev" else "models/r9/spectral_prior.pkl"
    p = ROOT / rel
    if not p.exists():
        return None, rel
    key = str(p.resolve())
    if key not in _PRIOR_MEMO:
        _PRIOR_MEMO[key] = SpectralPrior.load(p)
    return _PRIOR_MEMO[key], rel


def compute_label_f1(dr: Drawing, ref: Drawing | None) -> float | None:
    if ref is None:
        return None
    lp = {n for n in label_nets(dr) if n and not (is_ground(n) or is_supply(n))}
    lr = {n for n in (set(ref.meta.get("label_nets") or []) or label_nets(ref)) if n and not (is_ground(n) or is_supply(n))}
    if not lp and not lr:
        return 1.0
    if not lp or not lr:
        return 0.0
    return round(2.0 * len(lp & lr) / (len(lp) + len(lr)), 5)


def select_pair_ids(split: str, subset: str = "", ids_arg: str = "", limit: int = 0) -> list[str]:
    if ids_arg:
        if ids_arg.startswith("@"):
            return [x.strip() for x in Path(ids_arg[1:]).read_text().split() if x.strip()]
        return [x.strip() for x in ids_arg.split(",") if x.strip()]
    if subset:
        for sf in ("DEV_SUBSETS.json", "VAL_SUBSETS.json", "TEST_SUBSETS.json"):
            sp = ROOT / "data/r7_bench" / sf
            if sp.exists():
                d = json.loads(sp.read_text())
                if subset in d:
                    out = list(d[subset])
                    return out[:limit] if limit else out
        if subset == "test_eesch":
            import test_eesch_subset as TES  # type: ignore
            out = TES.select()
            return out[:limit] if limit else out
        raise ValueError(f"Unknown subset {subset!r}")
    bname = "core40" if split == "core40" else ("align" if split == "align" else "r7")
    man = json.loads(BENCHES[bname][1].read_text())["pairs"]
    out = [r["id"] for r in man if r.get("split", split) == split]
    return out[:limit] if limit else out


def score_delivered(dr: Drawing, c, ref: Drawing | None, deliverable: bool, st=None) -> dict:
    am = AM.scores(dr, ref, deliverable=deliverable)
    comp = F.compactness(dr)
    rf = reference_free_readability(dr, c, st)
    out = {
        "deliverable": bool(deliverable),
        "valid_amschem": bool(am.get("valid_amschem")),
        "amschem": am,
        "compact": comp,
        "readability": rf,
        "label_f1": compute_label_f1(dr, ref) if deliverable else (0.0 if ref is not None else None),
        "df_named": None,
    }
    if ref is not None and deliverable:
        ident = {n: n for n in dr.devices if n in ref.devices}
        out["df_named"] = F.score(dr, ref, ident) if ident else None
        out["compact_ref"] = F.compactness(ref)
    return out


def eval_amschem_official_pair(pid: str, c, ref: Drawing | None) -> dict:
    """Score official author-released AMSchem `accepted-20261113-v6` geometry IR on Core40."""
    from n2s.io.amschem import PORT_KINDS, correspondence, read_reference
    from n2s.netlist import PIN_ROLES

    raw_id = pid[3:] if pid.startswith("am_") else pid
    ir_path = Path("/home/antigravity/data_external/amschem_official_preds") / raw_id / "prediction.geometry.ir.json"
    if not ir_path.exists():
        return {"deliverable": False, "error": f"missing {ir_path}"}
    ir = json.loads(ir_path.read_text())

    # Load official scs->SPICE instance rename map from Core40 manifest
    man = json.loads((ROOT / "data/r8_core40/manifest.json").read_text())["pairs"]
    mrow = next((r for r in man if r["id"] == raw_id or r["id"] == pid), {})
    devs_by = {d.name: d for d in c.devices}
    rename = {d.name: d.name for d in c.devices}
    for scs_nm, card_nm in (mrow.get("renamed") or {}).items():
        rename[scs_nm] = card_nm
    kinds = {d.name: (d.kind, len(d.pins)) for d in c.devices}

    for inst in ir.get("instances") or []:
        kind, tpl = inst.get("kind", ""), inst.get("template_symbol", "")
        if kind in PORT_KINDS or kind in ("gnd", "vdd") or tpl in ("gnd", "vdd", "vss"):
            continue
        iid = inst.get("instance_id")
        cname = rename.get(iid)
        if not cname or cname not in devs_by:
            continue
        d = devs_by[cname]
        elec = inst.setdefault("electrical", {})
        ports = inst.get("ports") or []
        tids = [p.get("terminal_id") for p in ports]
        if d.kind in ("nmos", "pmos"):
            if "body" not in tids and "b" in d.pins and not elec.get("implicit_body"):
                elec["implicit_body"] = d.pins["b"]
        elif not elec.get("order"):
            if d.kind in ("npn", "pnp") and set(tids) == {"collector", "base", "emitter"}:
                elec["order"] = ["collector", "base", "emitter"]
            else:
                roles = PIN_ROLES.get(d.kind) or tuple(f"p{i}" for i in range(len(d.pins)))
                want_nets = [d.pins[r] for r in roles]
                # Match terminal_ids in netlist role order by net (breaking ties by conn0/conn1/in+/in- order)
                used = set()
                order = []
                for wn in want_nets:
                    chosen = None
                    for idx_p, p in enumerate(ports):
                        if idx_p not in used and p.get("net") == wn:
                            chosen = p["terminal_id"]
                            used.add(idx_p)
                            break
                    if chosen is None:
                        for idx_p, p in enumerate(ports):
                            if idx_p not in used:
                                chosen = p["terminal_id"]
                                used.add(idx_p)
                                break
                    if chosen is not None:
                        order.append(chosen)
                elec["order"] = order

    raw_sp = ir.get("subckt_ports")
    if isinstance(raw_sp, list) and raw_sp and isinstance(raw_sp[0], str):
        ir["subckt_ports"] = [{"name": s, "net": s} for s in raw_sp]

    dr = read_reference(ir, rename, kinds)
    rep = correspondence(dr, c)
    # Match AMSchem's own validity definition: pin correspondence holds + geometric check passes (or correspondence holds)
    # Note: score_delivered computes valid_amschem = deliverable and R_overlap == 0
    ok = not rep["problems"]
    res = score_delivered(dr, c, ref, deliverable=ok)
    res.update({
        "validity_basis": "AMSchem official geometry IR pin-net correspondence + R_overlap==0",
        "calls": 7.0,
        "ir_report": rep,
    })
    return res


def run_single(task: tuple) -> dict:
    pid, arm, split, out_root_s, draft_root_s, backbone, render, tl, code_ver = task
    out_root = Path(out_root_s)
    out = out_root / split / arm / pid
    rec: dict = {
        "pair": pid,
        "arm": arm,
        "split": split,
        "backbone": backbone,
        "harness": "run_verias_bench_r9",
        **code_ver,
    }
    t0 = time.time()
    try:
        if out.exists():
            shutil.rmtree(out)
        out.mkdir(parents=True, exist_ok=True)
        deck = (BENCH / pid / "input.sp").read_text()
        ref = reference(pid)

        if arm == "weave":
            import run7 as R7  # type: ignore
            wrec = R7.weave_record(deck, ref, pid)
            rec.update(wrec)
            rec["valid_amschem"] = bool((wrec.get("amschem") or {}).get("valid_amschem"))
            rec["calls"] = 0
            rec["time"] = round(time.time() - t0, 2)
            (out / "record.json").write_text(json.dumps(rec, default=str, indent=1))
            return rec

        sess = Session(deck, out, pid, render=render, time_limit=tl)
        c = sess.circuit

        if arm == "amschem_official":
            rec.update(eval_amschem_official_pair(pid, c, ref))
            rec["time"] = round(time.time() - t0, 2)
            (out / "record.json").write_text(json.dumps(rec, default=str, indent=1))
            return rec

        sp_prior, sp_rel = get_spectral_prior(split)
        if sp_prior is not None:
            rec["spectral_prior_file"] = sp_rel
            rec["spectral_prior_sha"] = file_sha(ROOT / sp_rel)

        calls = 0
        out_tokens = 0
        winner_v = None

        if arm in ("vb_planner", "ac_shelf"):
            from n2s.baselines import ac_shelf, vb_planner
            dr_b = (vb_planner if arm == "vb_planner" else ac_shelf).draw(c)
            v = sess.from_drawing(dr_b, tag=arm, parent=None, source="baseline")
            winner_v = v.idx
        elif arm == "elk":
            from n2s.baselines import elk
            from n2s.drawing import from_schematic
            from n2s.engine7 import ensure_ports
            dr_e = from_schematic(elk.run(c), c)
            ensure_ports(dr_e, [p for p in (c.ports or []) if p], legacy=True)
            v = sess.from_drawing(dr_e, tag="elk", parent=None, source="baseline")
            winner_v = v.idx
        elif arm == "rules":
            v = sess.from_plan({}, tag="rules")
            winner_v = v.idx
        elif arm == "prior":
            from n2s.prior import LayoutPrior
            lp_rel = "models/r7/layout_prior_devholdout.pkl" if split == "dev" else "models/r7/layout_prior.pkl"
            lp = LayoutPrior.load(ROOT / lp_rel)
            v = sess.from_plan({"relations": lp.relations(c, sess.st, tau=0.70)}, tag="prior")
            winner_v = v.idx
        elif arm in ("oracle", "oracle_pin"):
            from n2s.studio.draft import plan_from_drawing
            assert ref is not None, f"{arm} requires a reference drawing"
            v = sess.from_plan(plan_from_drawing(ref, c, pin=(arm == "oracle_pin")), tag=arm)
            winner_v = v.idx
        elif arm.startswith("verias_zero"):
            ab_map = {
                "verias_zero": (),
                "verias_zero_no_c1": ("no_c1",),
                "verias_zero_no_c2": ("no_c2",),
                "verias_zero_no_c3": ("no_c3",),
                "verias_zero_no_c4": ("no_c4",),
            }
            vz = run_verias_zero(sess, prior=sp_prior, ablate=ab_map[arm])
            winner_v = vz["winner_version"]
            rec["verias_diag"] = vz["diagnostics"]
        elif arm in ("verias", "verias_1call", "verias_no_c1", "verias_no_c2", "verias_no_c3", "verias_no_c4", "verias_draft_only", "llm_direct"):
            assert draft_root_s, f"{arm} requires --draft-root"
            djob = Path(draft_root_s) / backbone / pid
            use_direct = arm in ("llm_direct", "verias_no_c1")
            sch_kind = "direct_draft" if use_direct else "verias_draft"
            if arm == "llm_direct" and (djob / "direct_draft_turn1.sch").exists():
                sch_f = djob / "direct_draft_turn1.sch"
            else:
                sch_f = djob / f"{sch_kind}_final.sch"
                if not sch_f.exists():
                    sch_f = djob / f"{sch_kind}_turn2.sch" if (djob / f"{sch_kind}_turn2.sch").exists() else (djob / f"{sch_kind}_turn1.sch")
            meta_f = djob / f"{sch_kind}_meta.json"
            if meta_f.exists():
                dm = json.loads(meta_f.read_text())
                if arm == "llm_direct":
                    calls = 1
                    out_tokens = int(dm.get("turn1_out_tokens_est") or max(1, int(dm.get("out_tokens_est", 0)) // max(1, int(dm.get("calls", 1)))))
                else:
                    calls = int(dm.get("calls", 1))
                    out_tokens = int(dm.get("out_tokens_est", 0))
                rec["draft_meta"] = {k: dm.get(k) for k in ("calls", "out_chars", "out_tokens_est", "deliverable", "sha")}

            v_draft_idx = None
            if sch_f.exists():
                vd = sess.from_sch(sch_f, tag="draft_A", parent=None, source="llm")
                v_draft_idx = vd.idx
            else:
                rec["draft_missing"] = str(sch_f)

            v_alt_idx = None
            extra_plans: list[tuple[str, dict, float]] = []
            if split == "core40" and arm in ("verias", "verias_no_c2", "verias_no_c3"):
                alt_f = djob / "direct_draft_final.sch"
                if not alt_f.exists():
                    alt_f = djob / "direct_draft_turn2.sch" if (djob / "direct_draft_turn2.sch").exists() else (djob / "direct_draft_turn1.sch")
                if alt_f.exists():
                    vd2 = sess.from_sch(alt_f, tag="draft_A2", parent=None, source="llm_alt")
                    v_alt_idx = vd2.idx
                    alt_meta_f = djob / "direct_draft_meta.json"
                    if alt_meta_f.exists():
                        dm2 = json.loads(alt_meta_f.read_text())
                        calls += int(dm2.get("calls", 1))
                        out_tokens += int(dm2.get("out_tokens_est", 0))
                        rec["alt_draft_meta"] = {k: dm2.get(k) for k in ("calls", "out_chars", "out_tokens_est", "deliverable", "sha")}

                for k_pl, wt_pl in ((1, 1.35), (2, 1.20)):
                    pf = djob / f"gpt_plan_{k_pl}.json"
                    pmf = djob / f"gpt_plan_{k_pl}_meta.json"
                    if pf.exists():
                        try:
                            p_obj = json.loads(pf.read_text())
                            if isinstance(p_obj, dict) and p_obj:
                                extra_plans.append((f"plan_surg_B{k_pl}", p_obj, wt_pl))
                                if pmf.exists():
                                    pm = json.loads(pmf.read_text())
                                    calls += int(pm.get("calls", 1))
                                    out_tokens += int(pm.get("out_tokens_est", 0))
                                else:
                                    calls += 1
                        except Exception:  # noqa: BLE001
                            pass

            if arm in ("llm_direct", "verias_draft_only"):
                winner_v = v_draft_idx
            else:
                ab_map = {
                    "verias": (),
                    "verias_1call": (),
                    "verias_no_c1": ("no_c1",),
                    "verias_no_c2": ("no_c2",),
                    "verias_no_c3": ("no_c3",),
                    "verias_no_c4": ("no_c4",),
                }
                vr = refine_and_arbitrate_from_draft(
                    sess,
                    v_draft_idx,
                    prior=sp_prior,
                    alt_draft_version=v_alt_idx,
                    extra_plans=extra_plans or None,
                    ablate=ab_map[arm],
                )
                winner_v = vr["winner_version"]
                rec["verias_diag"] = vr["diagnostics"]
                rec["winner_tag"] = vr["winner_tag"]
        else:
            raise ValueError(f"Unsupported arm {arm}")

        rec["calls"] = calls
        rec["out_tokens"] = out_tokens
        if winner_v is not None and winner_v < len(sess.versions):
            vw = sess.versions[winner_v]
            if vw.deliverable:
                sess.finalize(vw.idx)
            rec.update({
                "rung": vw.rung,
                "sha": vw.sha,
                "xs_named_ok": vw.checks.get("named_ok"),
                "xs_iso": vw.checks.get("iso"),
                "stable": vw.checks.get("stable"),
                "xs_named_diffs": (vw.checks.get("diffs") or [])[:8],
                "gate_failed": vw.checks.get("gate_failed"),
                "findings": vw.checks.get("findings"),
                "t_stage": vw.t_stage,
                "gen_time": vw.metrics.get("gen_time"),
            })
            if (Path(vw.dir) / "drawing.json").exists():
                if vw.sch and Path(vw.sch).exists():
                    assert sha256(vw.sch) == vw.sha, "SHA mismatch after staging"
                dr_w = sess.drawing(vw.idx)
                rec.update(score_delivered(dr_w, c, ref, deliverable=bool(vw.deliverable), st=sess.st))
            else:
                rec["deliverable"] = False
                rec["valid_amschem"] = False
        else:
            rec["deliverable"] = False
            rec["valid_amschem"] = False
    except Exception as e:  # noqa: BLE001
        rec["deliverable"] = False
        rec["valid_amschem"] = False
        rec["error"] = f"{type(e).__name__}: {str(e)[:300]}"
        rec["trace"] = traceback.format_exc()[-1200:]

    rec["time"] = round(time.time() - t0, 2)
    (out / "record.json").write_text(json.dumps(rec, default=str, indent=1))
    return rec


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True, choices=["core40", "align", "test", "dev", "val"])
    ap.add_argument("--subset", default="")
    ap.add_argument("--ids", default="")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--arms", required=True, help="Comma-separated arms from ALL_ARMS")
    ap.add_argument("--out-root", default=str(ROOT / "runs/r9"))
    ap.add_argument("--draft-root", default=str(ROOT / "runs/r9_drafts"))
    ap.add_argument("--backbone", default="pro")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--time-limit", type=float, default=3.0)
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()

    arms = [x.strip() for x in args.arms.split(",") if x.strip()]
    for arm in arms:
        if arm not in ALL_ARMS:
            raise ValueError(f"Unknown arm {arm!r}; valid={ALL_ARMS}")

    pids = select_pair_ids(args.split, subset=args.subset, ids_arg=args.ids, limit=args.limit)
    cver = code_version()
    out_root = Path(args.out_root)
    (out_root / args.split).mkdir(parents=True, exist_ok=True)
    import multiprocessing as mp
    spawn_ctx = mp.get_context("spawn")

    for arm in arms:
        t_arm = time.time()
        log_f = out_root / args.split / f"{arm}.jsonl"
        results_by_pid: dict[str, dict] = {}
        if log_f.exists():
            for ln in log_f.read_text().splitlines():
                if ln.strip():
                    try:
                        rec_prev = json.loads(ln)
                        if args.overwrite and rec_prev.get("pair") in set(pids):
                            continue
                        err_s = str(rec_prev.get("error") or "")
                        det_fail = ("unsupported for Weave" in err_s) or ("TimeoutExpired" in err_s)
                        if rec_prev.get("pair") and (not err_s or det_fail):
                            results_by_pid[rec_prev["pair"]] = rec_prev
                    except Exception:  # noqa: BLE001
                        pass
        todo_pids = [pid for pid in pids if pid not in results_by_pid]
        tasks = [
            (pid, arm, args.split, str(out_root), args.draft_root, args.backbone, args.render, args.time_limit, cver)
            for pid in todo_pids
        ]
        print(
            f"[R9] Running split={args.split} subset={args.subset or 'all'} arm={arm} backbone={args.backbone} "
            f"n={len(pids)} (todo={len(todo_pids)}) jobs={args.jobs}...",
            flush=True,
        )
        if tasks:
            with log_f.open("w" if (args.overwrite and not results_by_pid) else "a") as fh_inc:
                if args.jobs <= 1:
                    for t in tasks:
                        r = run_single(t)
                        results_by_pid[r["pair"]] = r
                        fh_inc.write(json.dumps(r, default=str) + "\n")
                        fh_inc.flush()
                else:
                    with cf.ProcessPoolExecutor(max_workers=args.jobs, mp_context=spawn_ctx) as ex:
                        futs = [ex.submit(run_single, t) for t in tasks]
                        for fut in cf.as_completed(futs):
                            r = fut.result()
                            results_by_pid[r["pair"]] = r
                            fh_inc.write(json.dumps(r, default=str) + "\n")
                            fh_inc.flush()

        ordered = [results_by_pid[pid] for pid in pids if pid in results_by_pid]
        # Keep any extra pairs from other subsets intact while rewriting canonical order!
        extra_recs = [v for k, v in results_by_pid.items() if k not in set(pids)]
        with log_f.open("w") as fh:
            for r in ordered + extra_recs:
                fh.write(json.dumps(r, default=str) + "\n")

        n_deliv = sum(bool(r.get("deliverable")) for r in ordered)
        n_valid = sum(bool(r.get("valid_amschem")) for r in ordered)
        dfxs = [
            float((r.get("df_named") or {}).get("DF_X") or 0.0) if r.get("deliverable") else 0.0
            for r in ordered
            if r.get("df_named") is not None or not r.get("deliverable")
        ]
        cxs = [float((r.get("amschem") or {}).get("crossings", 0)) for r in ordered if r.get("deliverable")]
        bds = [float((r.get("amschem") or {}).get("bends", 0)) for r in ordered if r.get("deliverable")]
        scx = [float((r.get("amschem") or {}).get("S_cross") or 0.0) if r.get("valid_amschem") else 0.0 for r in ordered]
        sbd = [float((r.get("amschem") or {}).get("S_bend") or 0.0) if r.get("valid_amschem") else 0.0 for r in ordered]
        df_str = f"{sum(dfxs)/len(ordered):.4f}" if args.split != "align" else "N/A"
        cx_str = f"{sum(cxs)/max(1,len(cxs)):.2f}"
        bd_str = f"{sum(bds)/max(1,len(bds)):.2f}"
        print(
            f"[R9 DONE] {args.split}/{arm} ({time.time()-t_arm:.1f}s): deliv={n_deliv}/{len(pids)} valid={n_valid}/{len(pids)} "
            f"DF_X={df_str} S_cross={sum(scx)/len(ordered):.4f} S_bend={sum(sbd)/len(ordered):.4f} cross={cx_str} bends={bd_str}",
            flush=True,
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
