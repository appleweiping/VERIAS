"""Round-6b command line: the workbench's tools as commands, flat and hierarchical jobs (cell by cell), the skill
generated from the prompt texts.

Run: source scripts/env_local.sh && python -m pytest tests/round6b -q
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
HAS_XSCHEM = shutil.which("xschem") is not None
INV = ".subckt inv vdd gnd a y\nM1 y a gnd gnd nmos w=1u l=1u\nM2 y a vdd vdd pmos w=2u l=1u\n.ends inv\n"


def cli(*args, ok=True):
    env = dict(os.environ)
    env["PYTHONPATH"] = f"{ROOT / 'src'}:{ROOT}:{ROOT / 'scripts'}" + (":" + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    r = subprocess.run([sys.executable, "-m", "n2s.engineer", *map(str, args)], capture_output=True, text=True,
                       cwd=str(ROOT), env=env, timeout=600)
    if ok:
        assert r.returncode == 0, r.stdout + r.stderr
    return r


def test_skill_file_is_generated_from_the_prompts():
    from n2s.engineer.prompts import KEEP_STRUCTURE, REVIEW_GUIDE, UNDERSTAND, skill_text
    committed = (ROOT / ".claude" / "skills" / "n2s-engineer" / "SKILL.md").read_text(encoding="utf-8")
    assert committed == skill_text(), "regenerate: python -m n2s.engineer skill --write"
    for t in (UNDERSTAND, REVIEW_GUIDE, KEEP_STRUCTURE):
        assert t in committed


@pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")
def test_cli_flat_job(tmp_path):
    deck = tmp_path / "inv.sp"
    deck.write_text(INV)
    job = tmp_path / "job"
    r = cli("start", deck, "--out", job, "--draft")
    assert "rule-engine draft (v0)" in r.stdout and "picture:" in r.stdout
    plan = {"devices": {"M2": {"col": 0, "row": 0, "gate": "left"}, "M1": {"col": 0, "row": 1, "gate": "left"}},
            "ports": {"a": "left", "y": "right"}}
    (tmp_path / "plan.json").write_text(json.dumps(plan))
    r = cli("plan", job, tmp_path / "plan.json")
    assert "Electrical check of the saved file" in r.stdout and "OK" in r.stdout
    (tmp_path / "ops.json").write_text(json.dumps([{"op": "gate", "device": "M1", "side": "right"}]))
    r = cli("ops", job, tmp_path / "ops.json")
    assert "v2 (ops1, from v1)" in r.stdout
    r = cli("status", job)
    assert "delivered now (structure): v" in r.stdout
    r = cli("finalize", job, "--version", 7, ok=False)
    assert r.returncode == 2
    r = cli("finalize", job)
    rec = json.loads(r.stdout[: r.stdout.rindex("}") + 1])
    assert rec["electrical_ok"] and (job / "final" / "inv.sch").exists()
    tools = (job / "tools.jsonl").read_text().splitlines()
    assert [json.loads(t)["tool"] for t in tools][:2] == ["draw_plan", "apply_ops"]


@pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")
def test_cli_hierarchical_job_cell_by_cell(tmp_path):
    deck = ROOT / "data/r6_bench/cdb_wl_double_tail_sense_amplifier/input.sp"
    job = tmp_path / "job"
    r = cli("start", deck, "--out", job)
    assert "cells (children first)" in r.stdout
    from n2s.engineer.workbench import Job
    cells = Job(job).state["cells"]
    assert len(cells) >= 2
    (tmp_path / "empty.json").write_text(json.dumps({"devices": {}}))     # the engine completes an empty plan
    for k, cell in enumerate(cells):
        r = cli("cells", job)
        assert f"{cell} [current]" in r.stdout
        r = cli("plan", job, tmp_path / "empty.json")
        assert "Electrical check" in r.stdout
        r = cli("finalize", job)
        assert '"electrical_ok": true' in r.stdout, r.stdout
    d = json.loads((job / "design.json").read_text())
    assert d["electrical_ok"] and d["cells"] == cells and (job / "final").exists()
    top = (job / "cells" / cells[-1] / "final").glob("*.sch")
    assert any(cells[0] in p.read_text() for p in top)       # the child is drawn as one instance of its symbol
