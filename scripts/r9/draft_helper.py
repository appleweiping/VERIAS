"""Helper CLI and library for live multi-backbone drafting & staging (`VERIAS`, `LLM-Direct`, `AMSchem-Matched`).

Supports two strict scientific operations:
  1. `prepare`: writes self-contained prompt bundles (`verias_prompt.txt`, `direct_prompt.txt`, `amschem_prompt.txt`)
     for a list of pair IDs into `<draft_root>/<backbone>/<pid>/`, shipping any hierarchical role-block `.sym` files;
  2. `stage`: stages an LLM-authored `.sch` file (`draft_verias.sch` or `draft_direct.sch`) or AMSchem IR JSON through
     the dual-pass `xschem 3.4.4` verification gate (`Session.from_sch`), returning exact pass/fail + `REPAIR` /
     `LABEL_ONLY_REPAIR` feedback (mirroring `llm_direct7` and `studio.drivers.run_draft` with max 2 turns = 1 initial
     draft + at most 1 repair turn) and recording token/character provenance in `draft_meta.json`.
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "N2S_CPSAT_WORKERS"):
    os.environ.setdefault(_v, "1")

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s.baselines.llm_direct7 import (  # noqa: E402
    LABEL_ONLY_REPAIR,
    REPAIR,
    SYSTEM as DRAFT_SYSTEM,
    XSCHEM_FORMAT,
    instance_attributes,
    label_only_finding,
    symbol_table,
)
from n2s.benches import BENCH  # noqa: E402
from n2s.spectral_prior import SpectralPrior  # noqa: E402
from n2s.studio.brief import brief as brief_text, house_rules  # noqa: E402
from n2s.studio.prompts import draft_request  # noqa: E402
from n2s.studio.session import Session  # noqa: E402
from n2s.transfer import transferred_grid  # noqa: E402
from n2s.verias import spectral_hints_text  # noqa: E402


def build_prompts(pid: str, job_dir: Path, prior: SpectralPrior | None) -> dict:
    deck = (BENCH / pid / "input.sp").read_text()
    sess = Session(deck, job_dir / "_prep", pid, render=False, time_limit=5.0)
    c = sess.circuit
    syms = symbol_table(c)
    attrs = instance_attributes(c)
    rules = house_rules()

    # 1. Context-free LLM-Direct prompt (exact llm_direct7 request)
    direct_user, _ = draft_request(deck, syms, attrs, XSCHEM_FORMAT, rules=rules)

    # 2. VERIAS C1-enriched editor-native draft prompt (brief + SpectralPrior equivariant hints + WL-Transfer grid)
    try:
        br = brief_text(sess)
    except Exception:  # noqa: BLE001
        br = ""
    hints_txt = ""
    if prior is not None:
        hints_txt, _hmeta = spectral_hints_text(c, prior, max_lines=28)
    ex_txt = ""
    if len(c.devices) <= 50:
        try:
            from n2s.studio.prompts import DRAFT_TRANSFER
            from n2s.topo_sim import exemplars
            exs = exemplars(sess, 1)
            if exs and exs[0].get("sim", 0.0) >= 0.60:
                tg = transferred_grid(sess, exs[0], min_coverage=0.50)
                if tg and tg.get("text"):
                    ex_txt = DRAFT_TRANSFER.format(grid=tg["text"])
        except Exception:  # noqa: BLE001
            ex_txt = ""

    verias_user, secs = draft_request(
        deck,
        syms,
        attrs,
        XSCHEM_FORMAT,
        rules=rules,
        brief=br,
        hints=hints_txt,
        exemplars=ex_txt,
        hints_version=1,
        exemplars_version=2 if ex_txt else 1,
    )

    job_dir.mkdir(parents=True, exist_ok=True)
    # Copy shipped role-block symbols to job_dir root so staging finds them immediately
    for sym_f in (job_dir / "_prep").glob("*.sym"):
        (job_dir / sym_f.name).write_text(sym_f.read_text())

    (job_dir / "system_prompt.txt").write_text(DRAFT_SYSTEM)
    (job_dir / "verias_prompt.txt").write_text(verias_user)
    (job_dir / "direct_prompt.txt").write_text(direct_user)
    meta = {
        "pair": pid,
        "n_devices": len(c.devices),
        "n_nets": len(c.nets()),
        "ports": list(c.ports or []),
        "verias_sections": secs,
    }
    (job_dir / "prompt_meta.json").write_text(json.dumps(meta, indent=2))
    return meta


def stage_sch(pid: str, job_dir: Path, sch_file: Path, arm: str, turn: int, backbone: str, notes: str = "") -> dict:
    """Stage `sch_file` (turn 1 or turn 2 repair) through `Session.from_sch` and return structured gate feedback."""
    assert turn in (1, 2), "Editor-native drafting allows at most 2 turns (initial draft + 1 repair)."
    t0 = time.time()
    deck = (BENCH / pid / "input.sp").read_text()
    sess_dir = job_dir / f"sess_{arm}"
    if turn == 1 and sess_dir.exists():
        import shutil
        shutil.rmtree(sess_dir)
    sess = Session(deck, sess_dir, pid, render=False, time_limit=8.0)
    # Re-stage turn 1 first if turn == 2 so session history has both turns
    t1_path = job_dir / f"{arm}_turn1.sch"
    sch_text = sch_file.read_text()
    cur_copy = job_dir / f"{arm}_turn{turn}.sch"
    if sch_file.resolve() != cur_copy.resolve():
        cur_copy.write_text(sch_text)

    if turn == 2 and t1_path.exists():
        sess.from_sch(t1_path, tag="draft1", parent=None, source="llm")
    v = sess.from_sch(cur_copy, tag=f"draft{turn}", parent=0 if (turn == 2 and len(sess.versions) == 1) else None, source="llm")

    lo_find = label_only_finding(sess, v) if v.deliverable else None
    needs_repair = (not v.deliverable) or (lo_find is not None and turn == 1)
    feedback = ""
    if not v.deliverable:
        fb_obj = {
            "named_ok": v.checks.get("named_ok"),
            "iso": v.checks.get("iso"),
            "diffs": (v.checks.get("diffs") or [])[:12],
            "gate_failed": v.checks.get("gate_failed"),
            "findings": v.checks.get("findings"),
            "error": v.checks.get("error"),
        }
        feedback = REPAIR.format(feedback=json.dumps(fb_obj, indent=1)[:3500])
    elif lo_find:
        feedback = LABEL_ONLY_REPAIR.format(feedback=lo_find)

    # Choose best deliverable turn in session
    delivs = [ver for ver in sess.versions if ver.deliverable]
    best = delivs[-1] if delivs else v
    if best.deliverable:
        sess.finalize(best.idx)
        (job_dir / f"{arm}_final.sch").write_text(Path(best.sch).read_text())

    # Estimate output tokens (~4 chars/token standard BPE)
    total_chars = sum(len((job_dir / f"{arm}_turn{k}.sch").read_text()) for k in (1, 2) if (job_dir / f"{arm}_turn{k}.sch").exists())
    calls = sum(1 for k in (1, 2) if (job_dir / f"{arm}_turn{k}.sch").exists())
    rec = {
        "pair": pid,
        "arm": arm,
        "backbone": backbone,
        "calls": calls,
        "out_chars": total_chars,
        "out_tokens_est": max(1, round(total_chars / 3.8)),
        "turn": turn,
        "deliverable": bool(best.deliverable),
        "label_only_warning": lo_find,
        "needs_repair": bool(needs_repair and turn == 1),
        "feedback": feedback,
        "sha": best.sha,
        "stage_s": round(time.time() - t0, 2),
        "notes": notes,
    }
    (job_dir / f"{arm}_meta.json").write_text(json.dumps(rec, indent=2))
    return rec


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_prep = sub.add_parser("prepare")
    p_prep.add_argument("--ids", required=True, help="Comma-separated pair IDs or @file")
    p_prep.add_argument("--out-dir", required=True)
    p_prep.add_argument("--prior", default=str(ROOT / "models/r9/spectral_prior.pkl"))

    p_stg = sub.add_parser("stage")
    p_stg.add_argument("--pid", required=True)
    p_stg.add_argument("--job-dir", required=True)
    p_stg.add_argument("--sch", required=True)
    p_stg.add_argument("--arm", choices=["verias_draft", "direct_draft"], required=True)
    p_stg.add_argument("--turn", type=int, default=1)
    p_stg.add_argument("--backbone", default="inherit")
    p_stg.add_argument("--notes", default="")

    args = ap.parse_args()
    if args.cmd == "prepare":
        if args.ids.startswith("@"):
            pids = [x.strip() for x in Path(args.ids[1:]).read_text().split() if x.strip()]
        else:
            pids = [x.strip() for x in args.ids.split(",") if x.strip()]
        prior = SpectralPrior.load(args.prior) if Path(args.prior).exists() else None
        out_root = Path(args.out_dir)
        for pid in pids:
            m = build_prompts(pid, out_root / pid, prior)
            print(f"[prepare] {pid}: devs={m['n_devices']} nets={m['n_nets']} secs={m['verias_sections']}", flush=True)
        return 0

    if args.cmd == "stage":
        res = stage_sch(args.pid, Path(args.job_dir), Path(args.sch), args.arm, args.turn, args.backbone, args.notes)
        print(json.dumps(res, indent=2), flush=True)
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
