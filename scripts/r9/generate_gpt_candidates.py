"""Concurrent GPT candidate drafter (`scripts/r9/generate_gpt_candidates.py`) using `n2s.llm.chat` (`~/.n2s_env`).

Supports all three GPT tiers from the OpenAI-compatible endpoint:
  * `pro`        -> `gpt-6.2-astra`
  * `flash`      -> `gpt-6.2-sol`
  * `flash_lite` -> `gpt-6.1-terra`

Generates and stages into `<draft_root>/<backbone>/<pid>/`:
  1. `direct_draft` (`LLM-Direct` / `draft_A2`): context-free native `.sch` draft (Turn 1 + optional Turn 2 gate repair);
  2. `verias_draft` (`VERIAS` / `VERIAS-1Call` `draft_A`): `C1`-enriched native `.sch` draft with collinear wire &
     multi-branch orientation conventions (Turn 1 + optional Turn 2 gate/overlap repair);
  3. `gpt_plan_1.json` (optional `--with-plan`, `1` call): coordinate-free Analog Stage `Plan JSON` (`blocks`, `rows`,
     `cols`, `relations`, `orient`, `axis`, `first`, `port_side`, `label_nets`) compiled via `C2 + C3`.
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "N2S_CPSAT_WORKERS"):
    os.environ.setdefault(_v, "1")

import argparse
import concurrent.futures as cf
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts/r9"))

from draft_helper import build_prompts, stage_sch  # noqa: E402
from n2s import amschem_metrics as AM  # noqa: E402
from n2s.benches import BENCH  # noqa: E402
from n2s.llm import chat, extract_json  # noqa: E402
from n2s.spectral_prior import SpectralPrior  # noqa: E402

BACKBONE_MODEL = {
    "pro": "gpt-6.2-astra",
    "flash": "gpt-6.2-sol",
    "flash_lite": "gpt-6.1-terra",
}

VERIAS_DRAFT_ADDENDUM = """

# Additional Strict Geometric & Orientation Conventions
1. **Zero Redundant Wire Jogs**: When connecting symmetric sources/drains to a tail transistor or routing horizontal gate/stage buses, keep left and right horizontal wire branches on the EXACT SAME `y` coordinate (zero 10-unit vertical steps). Align single-pin boundary ports (`n2s_ipin`/`n2s_opin`/`n2s_iopin`) directly onto the target pin's `y` (or `x`) coordinate for 0-bend straight entry.
2. **Unified Top Supply & Bottom Ground Rails**: Place all top `VDD`/`VCC` ties onto one continuous horizontal top rail wire (`N x_min y_vdd x_max y_vdd {lab=VDD}`) with a single `n2s_vdd.sym`, and place bottom `VSS`/`0` ties onto a clean bottom ground rail (or aligned bottom ground symbols).
3. **Device Left/Right Gate & Base Orientation**:
   - Differential pairs (shared source/emitter): gates face OUTWARD (`left` device `flip=0` gate L, `right` device `flip=1` gate R).
   - 2-branch diode current mirrors / cross-coupled latches: gates face INWARD (`left` device `flip=1` gate R, `right` device `flip=0` gate L).
   - 3+ branch co-row shared-gate/base bus (`[d_0, d_1, ..., d_{k-1}]` left-to-right): `d_0` faces RIGHT (`flip=1`) and `d_1..d_{k-1}` face LEFT (`flip=0`) so gates connect cleanly without jumping over transistor channels; if non-diode followers are driven strictly from a node on their left, face all of them LEFT (`flip=0`) toward that driver.
   - Single-ended transistors: flip horizontally so the gate faces the side of its driving net/port (never wrap a gate wire across its own channel).
Return ONE JSON object: {"sch": "<the complete .sch file text>", "notes": "<one line>"}.
"""

STAGE_PLAN_SYSTEM = """You are a senior analog IC architect designing a textbook transistor-level schematic layout plan.
Given a SPICE netlist and structural circuit analysis, output ONLY a single valid JSON object specifying the exact 2D stage grid (`rows`, `cols`) and device orientations (no pixel coordinates, no prose outside ```json ... ```).

JSON Schema:
{
  "pin": true,
  "blocks": [{"name": "bias", "devices": ["M1", "M2"]}, {"name": "core", "devices": ["M3", "M4"]}],
  "block_order": ["bias", "core"],
  "rows": {"M1": 0, "M2": 0, "M3": 1, "M4": 1},
  "cols": {"M1": 0, "M2": 1, "M3": 0, "M4": 1},
  "relations": [["M1", "left_of", "M2"], ["M1", "above", "M3"]],
  "orient": {
    "M1": {"gate": "R", "flip_v": false},
    "M2": {"gate": "L", "flip_v": false}
  },
  "axis": {"R1": "V", "C1": "H"},
  "first": {"R1": "p"},
  "port_side": {"Vin": "L", "Vout": "R"},
  "label_nets": []
}

Analog Design Rules:
1. Complete & Unique `(row, col)` Grid: Include EVERY circuit device in both `"rows"` and `"cols"`, and give every device a UNIQUE `(row, col)` pair (never assign two devices the exact same `(row, col)` cell).
2. Top-to-bottom rows (`0, 1, 2, ...`): row 0 at top near VDD (PMOS current mirrors / loads), middle rows for cascode / input pairs / passives, bottom row near VSS/GND (NMOS tails, current sinks, bottom BJT cores). Co-row matched differential pairs, cross-coupled latches, and current-mirror branches on the exact same integer row!
3. Left-to-right columns (`0, 1, 2, ...`): startup / bias references on the left, differential / main input stages next, gain / cascode / compensation in the middle-right, output stage and feedback divider on the right (`Vin` left, `Vout` right). Stack cascodes and series loads in the exact same integer column as the branch they carry! For symmetric matched pairs (e.g., `(M1, M2)`, `(M3, M4)`, `(Q1, Q2)`), place the lower-numbered half (`M1`, `M3`, `Q1`) on the LEFT (`smaller col`) and the higher-numbered half (`M2`, `M4`, `Q2`) on the RIGHT (`larger col`), keeping all vertically stacked cascodes/loads aligned with their respective left/right branch!
4. Orientations (`orient` for every MOS/BJT):
   - `flip_v`: always `false` when PMOS/PNP source/emitter is up and NMOS/NPN drain/collector is up.
   - Differential pairs: outward (`left` half `"gate": "L"`, `right` half `"gate": "R"`).
   - 2-device diode mirrors & cross-coupled pairs: inward (`left` `"gate": "R"`, `right` `"gate": "L"`).
   - 3+ device co-row shared-gate/base bus (`d_0..d_{k-1}` left-to-right): `d_0` `"gate": "R"`, `d_1..d_{k-1}` `"gate": "L"` (or all `"L"` if non-diode followers driven strictly from left).
   - Single-ended transistors: `"gate"` (`"L"` or `"R"`) facing the column of its gate driver / input port.
5. Two-terminal passives (`axis` in `"V"`/`"H"`, `first` in `"p"`/`"n"` or `"a"`/`"k"` for diodes): rail-connected resistors/caps/sources stand `"V"` with rail-appropriate `first` (`"p"` on top if `p` has higher potential); Miller compensation caps bridging adjacent columns lie `"H"`.
6. `label_nets`: keep `[]` (empty — wire all internal nets!) for circuits `<= 20` devices; for larger circuits (`> 20` devices), list ONLY high-fanout global clock/bias nets (`fanout >= 5`) if needed, NEVER anonymous `netXX` stage nets and NEVER `VDD`/`VSS`.
"""


def extract_sch_text(reply: str) -> str:
    txt = ""
    try:
        obj = extract_json(reply)
        if isinstance(obj, dict) and isinstance(obj.get("sch"), str) and obj["sch"].strip():
            txt = obj["sch"].strip()
    except Exception:  # noqa: BLE001
        txt = ""

    if not txt:
        m = re.search(r"```(?:sch|xschem|plaintext|text)?\s*(v\s*\{xschem.*?)\s*```", reply, re.S)
        if m:
            txt = m.group(1).strip()
        else:
            idx = reply.find("v {xschem")
            txt = reply[idx:].strip() if idx >= 0 else reply.strip()
            if "```" in txt:
                txt = txt.split("```")[0].strip()
        # Handle unparsed JSON string fallback if `\n` remained literal
        if "\\n" in txt and txt.count("\n") <= 2:
            if '",' in txt:
                txt = txt.split('",', 1)[0]
            txt = txt.replace("\\n", "\n").replace('\\"', '"').strip()

    # Ensure newline after `v {xschem version=3.4.4 file_version=1.2\n}` if single-line header
    lines = txt.splitlines()
    if lines and lines[0].startswith("v {xschem") and lines[0].endswith("}") and len(lines[0]) > 20:
        hdr = lines[0][:-1] + "\n}"
        lines = [hdr] + lines[1:]
    return "\n".join(lines).strip() + "\n"


def run_arm_sch(
    pid: str,
    job_dir: Path,
    arm: str,
    model: str,
    backbone: str,
    max_turns: int = 2,
    overwrite: bool = False,
) -> dict:
    meta_f = job_dir / f"{arm}_meta.json"
    final_f = job_dir / f"{arm}_final.sch"
    if not overwrite and meta_f.exists() and (final_f.exists() or (job_dir / f"{arm}_turn1.sch").exists()):
        try:
            old_m = json.loads(meta_f.read_text())
            if old_m.get("gpt_model") == model and int(old_m.get("max_turns", 2)) == max_turns and old_m.get("fmt_v") == 2:
                return old_m
        except Exception:  # noqa: BLE001
            pass

    for fn in (f"{arm}_turn1.sch", f"{arm}_turn2.sch", f"{arm}_final.sch", f"{arm}_meta.json"):
        p = job_dir / fn
        if p.exists():
            p.unlink()

    n_devs = 12
    pmeta = job_dir / "prompt_meta.json"
    if pmeta.exists():
        try:
            n_devs = int(json.loads(pmeta.read_text()).get("n_devices", 12))
        except Exception:  # noqa: BLE001
            n_devs = 12

    sys_txt = (job_dir / "system_prompt.txt").read_text()
    prompt_file = "verias_prompt.txt" if arm == "verias_draft" else "direct_prompt.txt"
    user_txt = (job_dir / prompt_file).read_text()
    if arm == "verias_draft":
        user_txt = user_txt + VERIAS_DRAFT_ADDENDUM

    effort = "medium" if (backbone == "pro" and n_devs < 20) else "low"
    msgs = [{"role": "system", "content": sys_txt}, {"role": "user", "content": user_txt}]
    r1 = chat(model, msgs, temperature=0.0, tag=f"{arm}:{pid}:t1", timeout=300, extra={"reasoning_effort": effort})
    sch1 = extract_sch_text(r1["text"])
    t1_path = job_dir / f"{arm}_turn1.sch"
    t1_path.write_text(sch1)
    st1 = stage_sch(pid, job_dir, t1_path, arm, 1, backbone, notes=f"gpt:{model}")

    in_tok = int(r1["usage"]["in"])
    out_tok = max(1, round(len(sch1) / 3.8))
    n_calls = 1

    ov1 = 0
    if max_turns >= 2 and st1.get("deliverable") and (job_dir / f"{arm}_final.sch").exists():
        try:
            from n2s.drawing import Drawing
            sess_d = job_dir / f"sess_{arm}" / "v0" / "drawing.json"
            if sess_d.exists():
                ov1 = AM.r_overlap(Drawing.from_json(sess_d.read_text()))
        except Exception:  # noqa: BLE001
            ov1 = 0

    need_t2 = max_turns >= 2 and (bool(st1.get("needs_repair")) or (arm == "verias_draft" and ov1 > 0))
    final_rec = st1
    if need_t2:
        fb = st1.get("feedback") or (
            f"The schematic had {ov1} wire-through-device-body overlaps (R_overlap={ov1}). "
            "Route wires around unrelated device bounding boxes on clean 10-unit orthogonal tracks with zero overlaps, "
            'and return ONE JSON object: {"sch": "<complete corrected .sch>", "notes": "<one line>"}.'
        )
        msgs2 = msgs + [{"role": "assistant", "content": r1["text"]}, {"role": "user", "content": fb}]
        r2 = chat(model, msgs2, temperature=0.0, tag=f"{arm}:{pid}:t2", timeout=300, extra={"reasoning_effort": "low"})
        sch2 = extract_sch_text(r2["text"])
        t2_path = job_dir / f"{arm}_turn2.sch"
        t2_path.write_text(sch2)
        final_rec = stage_sch(pid, job_dir, t2_path, arm, 2, backbone, notes=f"gpt:{model}:t2")
        in_tok += int(r2["usage"]["in"])
        out_tok += max(1, round(len(sch2) / 3.8))
        n_calls = 2

    final_rec["gpt_model"] = model
    final_rec["fmt_v"] = 2
    final_rec["max_turns"] = max_turns
    final_rec["calls"] = n_calls
    final_rec["in_tokens"] = in_tok
    final_rec["out_tokens_est"] = out_tok
    meta_f.write_text(json.dumps(final_rec, indent=2))
    return final_rec


def run_stage_plan(
    pid: str,
    job_dir: Path,
    model: str,
    backbone: str,
    idx_plan: int = 1,
    temperature: float = 0.0,
    overwrite: bool = False,
) -> dict:
    pf = job_dir / f"gpt_plan_{idx_plan}.json"
    pmf = job_dir / f"gpt_plan_{idx_plan}_meta.json"
    if not overwrite and pf.exists() and pmf.exists():
        try:
            m = json.loads(pmf.read_text())
            if m.get("gpt_model") == model and m.get(" has_plan", m.get("has_plan")):
                return m
        except Exception:  # noqa: BLE001
            pass

    deck = (BENCH / pid / "input.sp").read_text()
    vp = (job_dir / "verias_prompt.txt").read_text()
    eng_idx = vp.find("# Engineering context")
    eng_ctx = vp[eng_idx:] if eng_idx >= 0 else ""
    alt_hint = ""
    if idx_plan >= 2:
        alt_hint = (
            "\nProvide an alternative textbook causal signal-flow stage decomposition:\n"
            "- Place ALL bias current sources/mirrors and PTAT/CTAT BJT reference cores in the LEFTMOST columns (cols 0..k), NEVER stacked underneath signal stages in bottom rows.\n"
            "- Order stages strictly by causal signal flow left-to-right: reference/bias core -> sensing/differential input stage (place `VIN+`/`INP` half left of `VIN-`/`INN` half when `+`/`-` ports exist) -> cascode/summing/error-amp gain stage -> output driver & resistor feedback divider on the FAR RIGHT.\n"
            "- Ensure every device has a unique `(row, col)` cell and symmetric load pairs with shared gates or dual diodes face INWARD (`left='R', right='L'`).\n"
        )
    user_p = (
        f"SPICE Netlist (`{pid}`):\n```spice\n{deck.strip()}\n```\n\n"
        f"{eng_ctx}\n{alt_hint}\n"
        "Return ONLY the coordinate-free JSON stage plan object inside ```json ... ```."
    )
    effort = "medium" if backbone == "pro" else "low"
    msgs = [{"role": "system", "content": STAGE_PLAN_SYSTEM}, {"role": "user", "content": user_p}]
    r = chat(
        model,
        msgs,
        temperature=temperature,
        sample_id=idx_plan - 1,
        tag=f"stage_plan{idx_plan}:{pid}",
        timeout=240,
        extra={"reasoning_effort": effort},
    )
    try:
        obj = extract_json(r["text"])
        if not isinstance(obj, dict):
            obj = {}
    except Exception:  # noqa: BLE001
        obj = {}

    pf_txt = json.dumps(obj, indent=2)
    pf.write_text(pf_txt)
    meta = {
        "pair": pid,
        "gpt_model": model,
        "calls": 1,
        "in_tokens": int(r["usage"]["in"]),
        "out_tokens_est": max(1, round(len(pf_txt) / 3.8)),
        "has_plan": bool(obj),
    }
    pmf.write_text(json.dumps(meta, indent=2))
    return meta


def run_subtask(sub: tuple) -> dict:
    pid, job_dir_s, sub_kind, model, backbone, max_turns, overwrite = sub
    t0 = time.time()
    job_dir = Path(job_dir_s)
    try:
        if sub_kind in ("direct_draft", "verias_draft"):
            r = run_arm_sch(pid, job_dir, sub_kind, model, backbone, max_turns=max_turns, overwrite=overwrite)
            return {
                "pair": pid,
                "sub": sub_kind,
                "ok": r.get("deliverable"),
                "calls": r.get("calls"),
                "s": round(time.time() - t0, 1),
            }
        idx_pl = int(sub_kind.split("_")[-1])
        temp_k = 0.0 if idx_pl == 1 else 0.25
        r_pl = run_stage_plan(pid, job_dir, model, backbone, idx_plan=idx_pl, temperature=temp_k, overwrite=overwrite)
        return {
            "pair": pid,
            "sub": sub_kind,
            "ok": r_pl.get("has_plan"),
            "calls": 1,
            "s": round(time.time() - t0, 1),
        }
    except Exception as e:  # noqa: BLE001
        return {
            "pair": pid,
            "sub": sub_kind,
            "ok": False,
            "error": f"{type(e).__name__}: {str(e)[:120]}",
            "s": round(time.time() - t0, 1),
        }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", required=True, help="Comma-separated pair IDs or @file")
    ap.add_argument("--draft-root", default=str(ROOT / "runs/r9_gpt_drafts"))
    ap.add_argument("--backbone", default="pro", choices=["pro", "flash", "flash_lite"])
    ap.add_argument("--model", default="")
    ap.add_argument("--prior", default=str(ROOT / "models/r9/spectral_prior.pkl"))
    ap.add_argument("--mode", default="all", choices=["all", "verias", "direct", "plan_only"])
    ap.add_argument("--with-plan", action="store_true")
    ap.add_argument("--num-plans", type=int, default=0)
    ap.add_argument("--max-turns", type=int, default=2)
    ap.add_argument("--jobs", type=int, default=16)
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()

    if args.ids.startswith("@"):
        pids = [x.strip() for x in Path(args.ids[1:]).read_text().split() if x.strip()]
    else:
        pids = [x.strip() for x in args.ids.split(",") if x.strip()]

    num_plans = max(args.num_plans, 1 if (args.with_plan or args.mode == "plan_only") else 0)
    model = args.model or BACKBONE_MODEL[args.backbone]
    prior = SpectralPrior.load(args.prior) if args.prior and Path(args.prior).exists() else None

    # 1. Prepare prompts quickly across circuits
    def _prep_one(pid: str) -> Path:
        jd = Path(args.draft_root) / args.backbone / pid
        if not (jd / "verias_prompt.txt").exists() or args.overwrite:
            build_prompts(pid, jd, prior)
        return jd

    with cf.ThreadPoolExecutor(max_workers=min(16, max(1, len(pids)))) as ex:
        job_dirs = list(ex.map(_prep_one, pids))

    # 2. Build independent arm-level subtasks so direct, verias, and stage plans execute concurrently!
    subtasks = []
    for pid, jd in zip(pids, job_dirs):
        if args.mode in ("all", "direct"):
            subtasks.append((pid, str(jd), "direct_draft", model, args.backbone, args.max_turns, args.overwrite))
        if args.mode in ("all", "verias"):
            subtasks.append((pid, str(jd), "verias_draft", model, args.backbone, args.max_turns, args.overwrite))
        for k_pl in range(1, num_plans + 1):
            subtasks.append((pid, str(jd), f"plan_{k_pl}", model, args.backbone, args.max_turns, args.overwrite))

    print(
        f"[gpt-gen] Running {len(subtasks)} subtasks across {len(pids)} circuits on {model} "
        f"(backbone={args.backbone}, mode={args.mode}, plans={num_plans}, max_turns={args.max_turns}, jobs={args.jobs})",
        flush=True,
    )
    done = 0
    with cf.ThreadPoolExecutor(max_workers=max(1, args.jobs)) as ex:
        futs = [ex.submit(run_subtask, st) for st in subtasks]
        for fut in cf.as_completed(futs):
            done += 1
            res = fut.result()
            if done <= 15 or done % 10 == 0 or done == len(subtasks):
                print(f"[{done}/{len(subtasks)}] {res}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
