"""The pinned plan's label nets (n2s.studio.draft.plan_from_drawing): rails are left to the engine; with wire_internal
(LLM_SPEC R4, opt-in since round 8) auto-named internal nets too, which the engine then wires. Synthetic drawing, no xschem, no model."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s.drawing import DDevice, DLabel, Drawing, DPin  # noqa: E402
from n2s.studio.draft import plan_from_drawing  # noqa: E402


def test_internal_nets_and_rails_are_not_label_nets_of_the_plan():
    # R1 / R2 joined by name on n5 (auto name), BIAS and vdd: two unwired pieces each, labelled. Only BIAS stays.
    def res(name, x):
        return DDevice(name, "res", pins={"p": DPin("p", x, 0, "n5"), "n": DPin("n", x, 40, "BIAS")},
                       bbox=(x - 5, 0, x + 5, 40))

    def cap(name, x):
        return DDevice(name, "cap", pins={"p": DPin("p", x, 60, "vdd"), "n": DPin("n", x, 80, "out")},
                       bbox=(x - 5, 60, x + 5, 80))

    dr = Drawing("t", devices={"R1": res("R1", 0), "R2": res("R2", 100), "C1": cap("C1", 0), "C2": cap("C2", 100)},
                 labels=[DLabel(n, x, y) for n, y in (("n5", 0), ("BIAS", 40), ("vdd", 60)) for x in (0, 100)])
    # round 8: R4 is opt-in (wire_internal=True; it fails readability non-inferiority on the merged engine); by default
    # only the rails leave the label list
    assert plan_from_drawing(dr, wire_internal=True)["label_nets"] == ["BIAS"]
    assert plan_from_drawing(dr, pin=True, wire_internal=True)["label_nets"] == ["BIAS"]
    assert plan_from_drawing(dr)["label_nets"] == ["BIAS", "n5"]
    assert plan_from_drawing(dr, pin=True)["label_nets"] == ["BIAS", "n5"]
