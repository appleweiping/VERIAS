"""Round 6c: band compaction (n2s.compact) - empty bands crossed only by perpendicular wires are shrunk by rigid shifts.

Checks: a synthetic drawing loses exactly its empty bands and keeps every wire attached (ends stay on pins / other
wire ends); straight pass-through joints inside a band are scaled with it and stay joined; engine drawings of real
development decks stay electrically exact after compaction (built, re-opened, re-netlisted by xschem).

Run: source scripts/env_local.sh && python -m pytest tests/round6b/test_r6c_compact.py -q
"""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
BENCH = ROOT / "data/r6_bench"
HAS_XSCHEM = shutil.which("xschem") is not None
SMALL = {"target": 1, "max_attempts": 4, "max_seconds": 60, "proxy_candidates": 1}


def _two_resistors():
    """R1 at the top, R2 far below, one vertical wire between them split into two collinear pieces."""
    from n2s.schematic import Inst, Schematic, Wire
    from n2s.symbols import LIB
    s = Schematic(name="t")
    r = LIB["res_v"]
    s.add(Inst(id="r1", sym=r, x=0, y=0, role="device", dev="R1"))
    s.add(Inst(id="r2", sym=r, x=0, y=600, role="device", dev="R2"))
    p1 = s.insts["r1"].pin_xy(list(r.pins)[1])
    p2 = s.insts["r2"].pin_xy(list(r.pins)[0])
    mid = (p1[0], 300)
    s.wires.append(Wire(net="n", pts=[p1, mid]))
    s.wires.append(Wire(net="n", pts=[mid, p2]))
    return s, p1, p2


def test_empty_band_is_closed_and_wires_stay_attached():
    from n2s.compact import compact
    s, p1, p2 = _two_resistors()
    out, info = compact(s, gap=20, axes=("y",))
    assert info["removed_y"] > 400                          # most of the 600-px gap is gone
    r1, r2 = out.insts["r1"], out.insts["r2"]
    rp = list(r1.sym.pins)
    q1, q2 = r1.pin_xy(rp[1]), r2.pin_xy(rp[0])
    assert q1 == p1 and q2[1] < p2[1]                        # R1 untouched, R2 moved up rigidly
    a, b = out.wires
    assert a.pts[0] == q1 and b.pts[-1] == q2                # ends still on the pins
    assert a.pts[-1] == b.pts[0]                             # the joint inside the band stays joined
    assert q1[1] <= a.pts[-1][1] <= q2[1]                    # ... and between the two ends (no fold-back)


def test_nothing_to_compact_returns_an_equal_drawing():
    from n2s.compact import compact
    s, *_ = _two_resistors()
    out, info = compact(s, gap=1000, axes=("y",))
    assert info["removed_y"] == 0
    assert [w.pts for w in out.wires] == [w.pts for w in s.wires]


@pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")
@pytest.mark.parametrize("pair", ["i2n_016", "ag_605", "ex_double_tail_sense_amplifier"])
def test_compacted_engine_drawing_stays_exact(pair, tmp_path):
    from n2s.compact import compact
    from n2s.engineer.engine import Draft
    from n2s.engineer.session import Session
    s = Session(BENCH / pair / "input.sp", tmp_path / pair, None, "t")
    try:
        v0 = s.from_draft(s.eng.rules_draft(budget=SMALL), "rules")
        assert v0.electrical_ok
        sch2, info = compact(v0.ir, gap=20)
        v1 = s.from_draft(Draft(sch=sch2, pl=None, labels=frozenset(), port_sides={}, verified=True, rung=0,
                                source="compact"), "compact", present=False, origin="finish")
        assert v1.electrical_ok, v1.lvs
        assert info["area_after"] <= info["area_before"] * 1.05
    finally:
        s.close()
