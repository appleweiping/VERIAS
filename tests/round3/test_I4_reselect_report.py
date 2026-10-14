"""I4 (final design, review B must-fix 2) -- the offline trade-off report (scripts/reselect_label_weight.py).

The round-3 analysis compared ANCHOR and Rules-BoN 'at matched label budget' with UNEQUAL pools: on the n_labels basis
ANCHOR's pool has one label-free candidate in 68/90 AG-test circuits and none in 10/90, while Rules-BoN always has 4.
That table (b=0 +1.60, b=4 +1.02) measured pool size and is withdrawn. The report must
  * give every exchange rate with a bootstrap CI (break-even lambda* per set: AG-test 0.247 [0.135, 0.364],
    AG-dev 0.401 [0.245, 0.564], ALIGN 0.457 [0.245, 0.603]; r3/I4/I4_fin2_stats.out A);
  * compare label budgets only at equal search opportunity (equal pools or same-seed / same-placement pairs);
  * refuse to regenerate drawings outside the final runs' solver environment (N2S_CPSAT_WORKERS=2, N2S_CPSAT_DET=1,
    PYTHONHASHSEED=0; scripts/launch_v2_stage1.sh L8), because placements depend on the CP-SAT worker count.
Fails today: the script does not exist.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest


def _repo():
    here = Path(__file__).resolve()
    for p in (here.parents[2], Path(os.environ.get("N2S_REPO", "/media/lenovo/data2/netlist2schematic/dev"))):
        if (p / "src" / "n2s").exists():
            return p
    raise RuntimeError("cannot locate the repository (set N2S_REPO)")


REPO = _repo()
SCRIPT = REPO / "scripts" / "reselect_label_weight.py"
RUNS = Path("/media/lenovo/data2/netlist2schematic/runs")


def _run(args, env=None):
    assert SCRIPT.exists(), "scripts/reselect_label_weight.py does not exist"
    e = dict(os.environ, PYTHONPATH=str(REPO / "src"), **(env or {}))
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, timeout=900, env=e)


def test_report_has_cis_and_only_equal_opportunity_budget_comparisons():
    if not (RUNS / "A3_test").exists():
        pytest.skip("saved runs only on the experiment server")
    out = _run(["--run", "A3_test", "--boot", "2000"])
    assert out.returncode == 0, out.stderr
    t = out.stdout.lower()
    assert "lambda*" in t and "95% ci" in t
    assert "same-seed" in t and "same-placement" in t
    budget = [ln for ln in t.splitlines() if "budget" in ln and "b=" in ln]
    assert budget, "matched-budget lines expected"
    assert all("equal pools" in ln or "pool 4/4" in ln for ln in budget), budget


def test_regeneration_refuses_a_different_solver_environment():
    out = _run(["--run", "A3_test", "--regen", "ag0053"], env={"N2S_CPSAT_WORKERS": "4"})
    assert out.returncode != 0 and "solver environment" in (out.stderr + out.stdout).lower()
