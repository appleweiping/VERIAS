"""Benchmark B4: AnalogCoder-24 Closed-Loop `ngspice 42` Simulation, `xschem` Round-Trip, Virtuoso Handoff & VRT Prep.

Executes across all 24 official AnalogCoder benchmark tasks (`/home/antigravity/refs/AnalogCoder/problem_set.tsv`,
8 Easy, 5 Medium, 11 Hard):
  1. Extracts each official SPICE circuit + `.model` cards + stimulus sources from `sample_design/p1.py .. p24.py`
     into `data/r9_analogcoder24/<ac_id>/input.sp` and verifies baseline `ngspice 42` batch simulation;
  2. Evaluates `VERIAS` (when live drafts exist), `VERIAS-Zero`, `Rules`, `ELK`, `Weave`, `VB-Planner`, and `AC-Shelf`:
     - `Valid_X %` (dual-pass `xschem 3.4.4` netlist + isomorphism + drawcheck),
     - `Valid_AM %` (`Valid_X` and `R_overlap == 0`),
     - `Sim_RT %` (`ngspice 42` batch simulation of the **re-netlisted `xschem` schematic** matching the original SPICE
       DC/tran node voltages within `5e-3 V`!),
     - `Virtuoso_OK %` (`virtuoso_handoff.export` SKILL manifest preflight == 0 problems),
     - Geometric readability (`crossings`, `bends`, `R_overlap`, `phi_read`, `time_s`),
     - Exports rendered `xschem` PNGs (`runs/r9/analogcoder24/vrt_images/`) for Blind Multimodal Visual Round-Trip
       (`VRT`) netlist reconstruction!
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "N2S_CPSAT_WORKERS"):
    os.environ.setdefault(_v, "1")
if os.path.isdir("/home/antigravity/refs/weave/cli"):
    os.environ.setdefault("N2S_WEAVE_DIR", "/home/antigravity/refs/weave/cli")

import argparse
import csv
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts/r7"))

from n2s import amschem_metrics as AM  # noqa: E402
from n2s import fidelity as F  # noqa: E402
from n2s.io import xschem as XS  # noqa: E402
from n2s.io.vb_manifest import preflight, process_map_template, to_manifest  # noqa: E402
from n2s.spectral_prior import SpectralPrior  # noqa: E402
from n2s.studio.session import Session  # noqa: E402
from n2s.verias import reference_free_readability, refine_and_arbitrate_from_draft, run_verias_zero  # noqa: E402

AC_ROOT = Path("/home/antigravity/refs/AnalogCoder")
DATA_AC = ROOT / "data/r9_analogcoder24"


def extract_pyspice_deck(task_id: int) -> str:
    """Execute `sample_design/p<id>.py` up to `circuit` construction (without running PySpice simulator) and emit SPICE."""
    sd = AC_ROOT / "sample_design"
    src_lines = (sd / f"p{task_id}.py").read_text().splitlines()
    trimmed = []
    for ln in src_lines:
        if "circuit.simulator(" in ln or "simulator =" in ln:
            break
        trimmed.append(ln)
    code = "\n".join(trimmed) + "\nprint('===SPICE_START===')\nprint(str(circuit))\nprint('===SPICE_END===')\n"
    proc = subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(sd),
        capture_output=True,
        text=True,
        timeout=20,
        check=True,
    )
    out = proc.stdout
    m = re.search(r"===SPICE_START===\n(.*)\n===SPICE_END===", out, re.S)
    if not m:
        raise RuntimeError(f"Failed to extract SPICE for p{task_id}: {proc.stderr[:300]}")
    raw = m.group(1).strip()
    # Clean non-ASCII unit symbols (Ω -> Ohm) and wrap top-level elements into a clean `.subckt` for hierarchical/port clarity
    raw = raw.replace("Ω", "").replace("μ", "u")
    return raw + "\n.end\n"


def wrap_top_as_subckt(raw_spice: str, cell_name: str, ports: list[str]) -> tuple[str, list[str], dict[str, list[str]], list[str]]:
    """Separate top-level `.model` cards and child `.subckt` definitions (keeping child-scoped `.model` cards inside
    their respective `.subckt`s!) while wrapping top-level elements into `.subckt <cell_name>`."""
    model_lines: list[str] = []
    sub_models: dict[str, list[str]] = {}
    subckt_lines: list[str] = []
    top_elem_lines: list[str] = []
    sub_stack: list[str] = []
    for ln in raw_spice.splitlines():
        s = ln.strip()
        if not s or s.startswith("*"):
            continue
        low = s.lower()
        if low.startswith(".title") or low == ".end" or low.startswith(".end "):
            continue
        if low.startswith(".subckt"):
            sname = s.split()[1]
            sub_stack.append(sname)
            subckt_lines.append(s)
        elif low.startswith(".ends"):
            if sub_stack:
                sub_stack.pop()
            subckt_lines.append(s)
        elif sub_stack:
            if low.startswith(".model"):
                sub_models.setdefault(sub_stack[-1].lower(), []).append(s)
            subckt_lines.append(s)
        elif low.startswith(".model"):
            if s not in model_lines:
                model_lines.append(s)
        else:
            top_elem_lines.append(s)

    # Collect port nets that actually appear in top_elem_lines
    clean_ports = [p.strip() for p in ports if p.strip() and p.strip() != "-"]
    used_tokens = {tok for ln in top_elem_lines for tok in ln.split()[1:20]}
    matched_ports = []
    for cp in clean_ports:
        for tok in sorted(used_tokens):
            if tok.lower() == cp.lower() and tok not in matched_ports:
                matched_ports.append(tok)
    header_ports = " ".join(matched_ports) if matched_ports else ""
    deck_parts = [f"* AnalogCoder {cell_name}"]
    deck_parts.extend(model_lines)
    deck_parts.extend(subckt_lines)
    deck_parts.append(f".subckt {cell_name}" + (f" {header_ports}" if header_ports else ""))
    deck_parts.extend(top_elem_lines)
    deck_parts.append(f".ends {cell_name}")
    deck_parts.append(".end")
    return "\n".join(deck_parts) + "\n", model_lines, sub_models, matched_ports


def run_ngspice_op_tran(flat_or_hier_spice: str, cell_name: str | None, probe_nodes: list[str]) -> dict:
    """Run `ngspice -b` operating-point + short transient check and return converged node voltages."""
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        lines = ["* ngspice verification deck"]
        body = [ln for ln in flat_or_hier_spice.splitlines() if ln.strip().lower() != ".end"]
        lines.extend(body)
        if cell_name:
            hdr_ports = []
            # Check whether top cell already drives each port internally via a V/I source
            in_target = False
            driven_ports: set[str] = set()
            for ln in body:
                toks = ln.strip().split()
                if not toks:
                    continue
                if toks[0].lower() == ".subckt" and len(toks) >= 2 and toks[1].lower() == cell_name.lower():
                    in_target = True
                    hdr_ports = toks[2:]
                elif toks[0].lower().startswith(".ends") and in_target:
                    in_target = False
                elif in_target and toks[0][0].upper() in ("V", "I") and len(toks) >= 3:
                    driven_ports.add(toks[1].lower())
            lines.append(f"Xdut {' '.join(hdr_ports)} {cell_name}".strip())
            # If an external clock/reference port (e.g., clk_ref in PLL p24) has no internal source, attach deterministic testbench stimulus
            for hp in hdr_ports:
                if hp != "0" and hp.lower() not in driven_ports and "clk" in hp.lower():
                    lines.append(f"Vtb_{hp} {hp} 0 PULSE(0 1.0 1n 0.2n 0.2n 20n 40n)")
        p_list = [p for p in (hdr_ports if cell_name else probe_nodes) if p != "0"][:6]
        lines.append(".options noacct nomod rshunt=1e12")
        lines.append(".control")
        lines.append("tran 10n 2u uic")
        if p_list:
            lines.append("let idx_last = length(time) - 1")
            for idx_k, p in enumerate(p_list):
                lines.append(f"let vp_{idx_k} = v({p})[idx_last]")
                lines.append(f"print vp_{idx_k}")
        lines.append("quit")
        lines.append(".endc")
        lines.append(".end")
        sp_file = td_p / "sim.sp"
        sp_file.write_text("\n".join(lines) + "\n")
        proc = subprocess.run(
            ["ngspice", "-b", str(sp_file)],
            capture_output=True,
            text=True,
            timeout=25,
        )
        out = proc.stdout + "\n" + proc.stderr
        ok = proc.returncode == 0 and ("tran simulation(s) aborted" not in out.lower()) and (
            "singular matrix" not in out.lower()
        )
        vals = {}
        for idx_k, p in enumerate(p_list):
            matches = re.findall(rf"vp_{idx_k}\s*=\s*([-+0-9.eE]+)", out.lower())
            if matches:
                try:
                    vals[p.lower()] = float(matches[-1])
                except ValueError:
                    pass
        return {"ok": bool(ok), "returncode": proc.returncode, "voltages": vals, "log_tail": out[-400:]}


def xschem_netlist_text(
    sch_path: Path,
    extra_dirs: list[Path],
    model_lines: list[str],
    sub_models: dict[str, list[str]],
    top_cell: str,
    top_ports: list[str],
) -> str:
    """Export actual SPICE netlist from `sch_path` using headless `XS.netlist_xschem` and attach `.model` cards."""
    nl = XS.netlist_xschem(sch_path, extra_dirs=extra_dirs, timeout=25)
    sub_blocks = []
    top_cards = []
    cur_sub: str | None = None
    for ln in nl.splitlines():
        s = ln.strip()
        if not s or s.startswith(("*", "**.subckt", "**.ends", ".GLOBAL")):
            continue
        low = s.lower()
        if low == ".end" or low.startswith(".end "):
            continue
        if low.startswith(".subckt"):
            cur_sub = s.split()[1].lower()
            sub_blocks.append(s)
            for ml in sub_models.get(cur_sub, []):
                sub_blocks.append(ml)
        elif low.startswith(".ends"):
            cur_sub = None
            sub_blocks.append(s)
        elif cur_sub is not None:
            sub_blocks.append(s)
        else:
            top_cards.append(s)
    out = ["* xschem round-trip netlist"] + list(model_lines) + sub_blocks
    hdr = f".subckt {top_cell}" + (f" {' '.join(top_ports)}" if top_ports else "")
    out.append(hdr)
    out.extend(top_cards)
    out.append(f".ends {top_cell}")
    out.append(".end")
    return "\n".join(out) + "\n"


def build_analogcoder24_dataset() -> list[dict]:
    DATA_AC.mkdir(parents=True, exist_ok=True)
    tasks = []
    with (AC_ROOT / "problem_set.tsv").open() as f:
        reader = csv.DictReader(f, delimiter="\t")
        for row in reader:
            tid = int(row["Id"])
            ac_id = f"ac_{tid:02d}_{row['Type'].lower()}"
            raw = extract_pyspice_deck(tid)
            ports = [x.strip() for x in (row["Input"] + "," + row["Output"]).split(",") if x.strip() and x.strip() != "-"]
            deck, model_lines, sub_models, matched_ports = wrap_top_as_subckt(raw, ac_id, ports)
            pdir = DATA_AC / ac_id
            pdir.mkdir(parents=True, exist_ok=True)
            (pdir / "input.sp").write_text(deck)
            sim_ref = run_ngspice_op_tran(deck, ac_id, matched_ports)
            meta = {
                "id": ac_id,
                "task_id": tid,
                "level": row["Level"],
                "type": row["Type"],
                "description": row["Circuit"],
                "ports": matched_ports,
                "model_lines": model_lines,
                "sub_models": sub_models,
                "sim_ref": sim_ref,
            }
            (pdir / "meta.json").write_text(json.dumps(meta, indent=2))
            tasks.append(meta)
    (DATA_AC / "manifest.json").write_text(json.dumps({"pairs": tasks}, indent=2))
    return tasks


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arms", default="verias_zero,rules,elk,weave,vb_planner,ac_shelf")
    ap.add_argument("--draft-root", default=str(ROOT / "runs/r9_drafts"))
    ap.add_argument("--backbone", default="pro")
    ap.add_argument("--out-root", default=str(ROOT / "runs/r9/analogcoder24"))
    args = ap.parse_args()

    tasks = build_analogcoder24_dataset()
    print(f"[B4 AnalogCoder-24] Built 24 official tasks; baseline ngspice ok={sum(t['sim_ref']['ok'] for t in tasks)}/24", flush=True)

    prior_p = ROOT / "models/r9/spectral_prior.pkl"
    prior = SpectralPrior.load(prior_p) if prior_p.exists() else None
    arms = [x.strip() for x in args.arms.split(",") if x.strip()]
    out_root = Path(args.out_root)
    out_root.mkdir(parents=True, exist_ok=True)
    vrt_dir = out_root / "vrt_images"
    vrt_dir.mkdir(parents=True, exist_ok=True)

    summary_rows = {}
    for arm in arms:
        recs = []
        for meta in tasks:
            pid = meta["id"]
            deck = (DATA_AC / pid / "input.sp").read_text()
            job = out_root / arm / pid
            if job.exists():
                shutil.rmtree(job)
            job.mkdir(parents=True, exist_ok=True)
            t0 = time.time()
            rec = {"pair": pid, "task_id": meta["task_id"], "level": meta["level"], "type": meta["type"], "arm": arm}
            try:
                if arm == "weave":
                    import run7 as R7  # type: ignore
                    wrec = R7.weave_record(deck, None, pid)
                    rec.update({
                        "deliverable": bool(wrec.get("deliverable")),
                        "valid_amschem": bool((wrec.get("amschem") or {}).get("valid_amschem")),
                        "sim_rt_ok": False,  # LTspice .asc cannot export hierarchical xschem SPICE
                        "virtuoso_ok": False,
                        "crossings": (wrec.get("amschem") or {}).get("crossings"),
                        "bends": (wrec.get("amschem") or {}).get("bends"),
                        "R_overlap": (wrec.get("amschem") or {}).get("R_overlap"),
                        "calls": 0,
                    })
                else:
                    render_img = arm in ("verias", "verias_zero", "elk", "rules")
                    sess = Session(deck, job, pid, render=render_img, time_limit=8.0)
                    c = sess.circuit
                    calls = 0
                    if arm in ("vb_planner", "ac_shelf"):
                        from n2s.baselines import ac_shelf, vb_planner
                        dr_b = (vb_planner if arm == "vb_planner" else ac_shelf).draw(c)
                        vw = sess.from_drawing(dr_b, tag=arm, parent=None, source="baseline")
                    elif arm == "elk":
                        from n2s.baselines import elk
                        from n2s.drawing import from_schematic
                        from n2s.engine7 import ensure_ports
                        dr_e = from_schematic(elk.run(c), c)
                        ensure_ports(dr_e, [p for p in (c.ports or []) if p], legacy=True)
                        vw = sess.from_drawing(dr_e, tag="elk", parent=None, source="baseline")
                    elif arm == "rules":
                        vw = sess.from_plan({}, tag="rules")
                    elif arm == "verias_zero":
                        vz = run_verias_zero(sess, prior=prior)
                        vw = sess.versions[vz["winner_version"]]
                    elif arm == "verias":
                        djob = Path(args.draft_root) / args.backbone / pid
                        sch_f = djob / "verias_draft_final.sch"
                        if not sch_f.exists():
                            sch_f = djob / "verias_draft_turn1.sch"
                        vd_idx = None
                        if sch_f.exists():
                            vd = sess.from_sch(sch_f, tag="draft_A", parent=None, source="llm")
                            vd_idx = vd.idx
                            mf = djob / "verias_draft_meta.json"
                            calls = int(json.loads(mf.read_text()).get("calls", 1)) if mf.exists() else 1
                        vr = refine_and_arbitrate_from_draft(sess, vd_idx, prior=prior)
                        vw = sess.versions[vr["winner_version"]]
                    else:
                        raise ValueError(arm)

                    deliv = bool(vw.deliverable)
                    dr_w = sess.drawing(vw.idx)
                    am = AM.scores(dr_w, None, deliverable=deliv)
                    rf = reference_free_readability(dr_w, c, sess.st)

                    sim_rt_ok = False
                    virt_ok = False
                    if deliv:
                        sess.finalize(vw.idx)
                        if vw.png and Path(vw.png).exists():
                            shutil.copyfile(vw.png, vrt_dir / f"{arm}__{pid}.png")
                        # 1. Re-netlist via xschem and simulate in ngspice 42!
                        nl_sp = xschem_netlist_text(
                            Path(vw.sch), [Path(vw.dir)], meta["model_lines"], meta.get("sub_models") or {}, pid, meta["ports"]
                        )
                        sim_rt = run_ngspice_op_tran(nl_sp, pid, meta["ports"])
                        ref_v = meta["sim_ref"].get("voltages") or {}
                        rt_v = sim_rt.get("voltages") or {}
                        v_match = all(abs(rt_v.get(k, 0.0) - v) <= 5e-3 for k, v in ref_v.items()) if ref_v else True
                        sim_rt_ok = bool(sim_rt["ok"] and v_match)
                        # 2. Virtuoso SKILL manifest export & preflight verification!
                        cell_nm = "".join(ch if ch.isalnum() else "_" for ch in pid)
                        vman = to_manifest(dr_w, c, cell_nm)
                        vpm = process_map_template(dr_w)
                        virt_ok = len(preflight(vman, vpm)) == 0

                    rec.update({
                        "deliverable": deliv,
                        "valid_amschem": bool(am.get("valid_amschem")),
                        "sim_rt_ok": sim_rt_ok,
                        "virtuoso_ok": virt_ok,
                        "crossings": am.get("crossings"),
                        "bends": am.get("bends"),
                        "R_overlap": am.get("R_overlap"),
                        "phi_read": rf["phi_read"],
                        "wire_share": rf["wire_share"],
                        "calls": calls,
                    })
            except Exception as e:  # noqa: BLE001
                rec.update({"deliverable": False, "valid_amschem": False, "sim_rt_ok": False, "virtuoso_ok": False,
                            "error": f"{type(e).__name__}: {str(e)[:200]}"})
            rec["time_s"] = round(time.time() - t0, 2)
            recs.append(rec)

        with (out_root / f"{arm}.jsonl").open("w") as fh:
            for r in recs:
                fh.write(json.dumps(r) + "\n")

        ok_recs = [r for r in recs if r.get("deliverable")]
        summary_rows[arm] = {
            "n": len(recs),
            "Valid_X_pct": round(100.0 * sum(bool(r.get("deliverable")) for r in recs) / len(recs), 2),
            "Valid_AM_pct": round(100.0 * sum(bool(r.get("valid_amschem")) for r in recs) / len(recs), 2),
            "Sim_RT_pct": round(100.0 * sum(bool(r.get("sim_rt_ok")) for r in recs) / len(recs), 2),
            "Virtuoso_OK_pct": round(100.0 * sum(bool(r.get("virtuoso_ok")) for r in recs) / len(recs), 2),
            "crossings": round(float(np.mean([r["crossings"] for r in ok_recs])), 2) if ok_recs else None,
            "bends": round(float(np.mean([r["bends"] for r in ok_recs])), 2) if ok_recs else None,
            "phi_read": round(float(np.mean([r.get("phi_read", 0.0) for r in ok_recs])), 4) if ok_recs else None,
            "time_s": round(float(np.mean([r["time_s"] for r in recs])), 2),
        }
        print(f"[B4 DONE] {arm}: {summary_rows.get(arm, 'done')}", flush=True)

    # Rebuild full summary_rows across all existing <arm>.jsonl in out_root so batched runs merge cleanly!
    all_summary = {}
    for jf in sorted(out_root.glob("*.jsonl")):
        arm_k = jf.stem
        rlist = [json.loads(ln) for ln in jf.read_text().splitlines() if ln.strip()]
        if not rlist:
            continue
        ok_r = [r for r in rlist if r.get("deliverable")]
        all_summary[arm_k] = {
            "n": len(rlist),
            "Valid_X_pct": round(100.0 * sum(bool(r.get("deliverable")) for r in rlist) / len(rlist), 2),
            "Valid_AM_pct": round(100.0 * sum(bool(r.get("valid_amschem")) for r in rlist) / len(rlist), 2),
            "Sim_RT_pct": round(100.0 * sum(bool(r.get("sim_rt_ok")) for r in rlist) / len(rlist), 2),
            "Virtuoso_OK_pct": round(100.0 * sum(bool(r.get("virtuoso_ok")) for r in rlist) / len(rlist), 2),
            "crossings": round(float(np.mean([r["crossings"] for r in ok_r])), 2) if ok_r else None,
            "Planarity": round(float(np.mean([1.0 / (1.0 + float(r["crossings"])) if r.get("valid_amschem") and r.get("crossings") is not None else 0.0 for r in rlist])), 4),
            "bends": round(float(np.mean([r["bends"] for r in ok_r])), 2) if ok_r else None,
            "phi_read": round(float(np.mean([r.get("phi_read", 0.0) for r in ok_r])), 4) if ok_r else None,
            "time_s": round(float(np.mean([r["time_s"] for r in rlist])), 2),
        }

    (ROOT / "results/r9").mkdir(parents=True, exist_ok=True)
    (ROOT / "results/r9/b4_analogcoder24.json").write_text(json.dumps(all_summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
