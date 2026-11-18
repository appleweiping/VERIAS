"""Review fixes of the readability branch (refine-logs/round7/READABILITY.md, "Review fixes"): one regression test per
confirmed finding. No model calls; the engine and the plan tools only."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s.drawing import DDevice, DLabel, DPin, DWire, Drawing  # noqa: E402

BENCH = ROOT / "data/external/r7_bench"


def _dev(name, pins, box):
    return DDevice(name=name, kind="res", x=box[0], y=box[1], pins={r: DPin(r, x, y, n) for r, (x, y, n) in pins.items()},
                   bbox=box)


# ---------------------------------------------------------------------------- F1: baselines keep round-2 completion
def test_legacy_port_completion_is_the_round2_one():
    """ensure_ports(legacy=True) (the external baselines' completion): name-joined pins 8 grid steps left of the
    bounds taken before the stubs, from the top of the drawing, in the order met, and placed when met (a later stub
    sees them); the engine's default (no legacy) still uses the step-s4 column."""
    from n2s.engine7 import COLUMN_GAP, ensure_ports

    def drawing():
        d = Drawing(name="t")
        d.devices["R1"] = _dev("R1", {"p": (100, 100, "A"), "n": (100, 160, "B")}, (90.0, 100.0, 110.0, 160.0))
        d.wires.append(DWire("A", [(100, 100), (100, 60)]))
        d.labels.append(DLabel("A", 100, 60, "net", "A"))
        return d
    d = drawing()
    ensure_ports(d, ["VSS", "A", "VDD"], legacy=True)
    pins = [(lab.net, lab.x, lab.y) for lab in d.labels if lab.kind == "port"]
    assert pins == [("VSS", 90.0 - 80, 60.0), ("A", 90.0 - 80, 90.0), ("VDD", 90.0 - 80, 120.0)]
    d2 = drawing()
    ensure_ports(d2, ["VSS", "A", "VDD"])
    assert {lab.x for lab in d2.labels if lab.kind == "port"} == {90.0 - COLUMN_GAP * 10}


# drawings of the two label-grid baselines at commit 7a431180 (before the readability branch): sha256[:16] of to_json
BASELINE_SHAS = {"ag-1047/ac": "7c48090faf1bf3b0", "ag-1047/vb": "b47c9a3e615d1eb9",
                 "ag-2455/vb": "b978b60a03b2c885", "i2n-1347/ac": "cc8f8400529c148b", "ar-1713/vb": "7f512f6e8cfd2aab"}


@pytest.mark.skipif(not BENCH.exists(), reason="benchmark not available")
def test_label_grid_baselines_draw_as_before_the_branch():
    """vb_planner / ac_shelf drawings are byte-identical to the ones of commit 7a431180 (the review measured 172 of
    180 dev_confirm90 baseline drawings moved by step s4's port column before the fix, 0 after)."""
    from n2s.baselines import ac_shelf, vb_planner
    from n2s.bench7 import load_design
    for key, sha in BASELINE_SHAS.items():
        pid, arm = key.split("/")
        c = load_design((BENCH / pid / "input.sp").read_text(), pid, flatten=False)
        dr = (ac_shelf if arm == "ac" else vb_planner).draw(c)
        assert hashlib.sha256(dr.to_json().encode()).hexdigest()[:16] == sha, key
