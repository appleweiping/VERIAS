"""LLM_SPEC R5: the brief's statements as drawing claims (n2s.studio.briefclaims), their dev rates in the learned
conventions, and the redesigned brief (n2s.studio.brief2). No model calls; xschem is not needed."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s.bench7 import load_design  # noqa: E402
from n2s.studio import brief as B  # noqa: E402
from n2s.studio import brief2 as B2  # noqa: E402
from n2s.studio import briefclaims as BC  # noqa: E402

KNOW = ROOT / "src/n2s/studio/knowledge"

OTA5T = """.subckt ota vinp vinn vout vdd vss vb
M1 n1 vinp tail vss nmos w=2u l=1u
M2 vout vinn tail vss nmos w=2u l=1u
M3 n1 n1 vdd vdd pmos w=4u l=1u
M4 vout n1 vdd vdd pmos w=4u l=1u
M5 tail vb vss vss nmos w=4u l=2u
.ends ota
"""
# a cascode current mirror (ag-972's topology): three low-confidence cascodes, one on a shared node
CASCODE = """.subckt dut VDD VSS VPB1 VPB2 VNB2 VNB1 Iin Iout
XM3 n2 VNB2 Iin VSS sky130_fd_pr__nfet_01v8 l=0.15 w=1
XM2 n1 VNB1 VSS VSS sky130_fd_pr__nfet_01v8 l=0.15 w=1
XM4 Iout VNB2 n1 VSS sky130_fd_pr__nfet_01v8 l=0.15 w=1
XM6 Iout VPB2 n2 VDD sky130_fd_pr__pfet_01v8 l=0.15 w=1
XM5 n2 VPB1 VDD VDD sky130_fd_pr__pfet_01v8 l=0.15 w=1
XM1 Iin n2 VSS VSS sky130_fd_pr__nfet_01v8 l=0.15 w=1
.ends dut
"""


class FakeGeo(BC.Geo):
    """A Geo from centres in pitch units (y down) and gate sides, without a drawing."""

    def __init__(self, c: dict, gates: dict | None = None, labels=(), sides=None):
        self.p = 1.0
        self.c = {k: (float(x), float(y)) for k, (x, y) in c.items()}
        self.o = {k: ({"gate": gates[k]} if gates and k in gates else {}) for k in c}
        self.labels = set(labels)
        self.side = {k: set(v) for k, v in (sides or {}).items()}


def _data(deck: str, name: str):
    c = load_design(deck, name, flatten=False)
    return B.brief_data(c), c


def test_claims_cover_structures_paths_levels():
    data, c = _data(OTA5T, "ota")
    kinds = {cl["kind"] for cl in BC.claims(data, c)}
    assert {"diff_pair", "tail", "tail_centred", "mirror_load", "levels", "levels_order", "signal_path"} <= kinds
    assert all(k in BC.KIND_TESTS for k in kinds)


def test_check_diff_pair_tail_and_levels():
    data, c = _data(OTA5T, "ota")
    cls = {cl["kind"]: cl for cl in BC.claims(data, c)}
    # textbook drawing: pair level and mirrored at y=1, tail below between them, loads level at y=0
    g = FakeGeo({"M1": (0, 1), "M2": (2, 1), "M5": (1, 2), "M3": (0, 0), "M4": (2, 0)},
                gates={"M1": "L", "M2": "R", "M3": "R", "M4": "L"})
    assert BC.check(cls["diff_pair"], g)["level_mirrored"] is True
    t = BC.check(cls["tail"], g)
    assert t["rail_side"] is True and t["centred"] is True
    assert BC.check(cls["mirror_load"], g)["one_row"] is True
    # the brief's levels put M1, M2 and M5 ... ; a counted test returns (followed, instances)
    lv = BC.check(cls["levels"], g)["same_row"]
    assert isinstance(lv, tuple) and BC.counts(lv)[1] >= 1 and 0.0 <= BC.rate(lv) <= 1.0
    # the same pair drawn on two rows and unmirrored breaks the claim
    g2 = FakeGeo({"M1": (0, 1), "M2": (2, 2), "M5": (5, 2), "M3": (0, 0), "M4": (2, 0)},
                 gates={"M1": "L", "M2": "L"})
    assert BC.check(cls["diff_pair"], g2)["level_mirrored"] is False
    assert BC.check(cls["tail"], g2)["centred"] is False


def test_cascode_node_class_and_levels_rows():
    data, c = _data(CASCODE, "dut")
    cl = BC.claims(data, c)
    cas = {(x["lo"], x["up"]): x["node_class"] for x in cl if x["kind"] == "cascode"}
    assert cas[("XM5", "XM6")] == "shared"          # n2 also feeds XM3 and XM1's gate
    assert cas[("XM2", "XM4")] == "series"          # n1 joins only XM2 and XM4
    lv = next(x for x in cl if x["kind"] == "levels")
    # the official drawing of ag-972 does not put same-level devices in one row; rows by level do
    official = FakeGeo({"XM5": (2.08, -3), "XM6": (2.08, -2), "XM3": (-0.25, -1), "XM4": (2.09, -1),
                        "XM1": (0.25, 0), "XM2": (2.09, 0)})
    by_level = FakeGeo({"XM5": (1.8, 0.25), "XM3": (1.8, 1.25), "XM6": (3.8, 1.25), "XM1": (2.2, 2.25),
                        "XM4": (3.5, 2.25), "XM2": (3.5, 3.25)})
    assert BC.rate(BC.check(lv, official)["same_row"]) == 0.0
    assert BC.rate(BC.check(lv, by_level)["same_row"]) == 1.0


def test_hypothesis_claims_function_and_ports():
    assert BC.function_of("RF / LC circuit (inductors with active devices): LNA")[0] == "rf_lc"
    assert BC.function_of("two-stage amplifier")[0] == "amplifier"
    cl = {"kind": "function", "qual": "rf_lc", "types": ["oscillator", "rf"]}
    g = FakeGeo({"M1": (0, 0)})
    assert BC.check(cl, g, circuit_type="power") == {"type_ok": False}
    assert BC.check(cl, g, circuit_type="rf") == {"type_ok": True}
    port = {"kind": "port_dir", "qual": "in", "net": "VC", "dir": "in"}
    assert BC.check(port, FakeGeo({"M1": (0, 0)}, sides={"VC": {"B"}})) == {"side_ok": False}
    assert BC.check(port, FakeGeo({"M1": (0, 0)}, sides={"VC": {"L"}})) == {"side_ok": True}


def test_learned_conventions_carry_the_brief_rates():
    conv = json.loads((KNOW / "learned_conventions.json").read_text())
    r = conv["rates"]
    for key in ("brief_levels_same_row", "brief_rail_like_labelled", "brief_cascode_same_col@series",
                "brief_cascode_same_col@shared", "brief_mirror_one_row@high|several", "brief_function_type_ok@rf_lc",
                "brief_signal_path_ltr_step", "brief_diff_pair_level_mirrored@high"):
        assert key in r and r[key]["n"] > 0, key
    # the measured basis of the redesign (DEV_LOG R5): stack levels are not rows in official drawings
    assert r["brief_levels_same_row"]["rate"] < 0.5 and r["brief_levels_same_row"]["n"] > 10000
    # the counted rate equals k / n
    assert abs(r["brief_levels_same_row"]["rate"] - r["brief_levels_same_row"]["k"] / r["brief_levels_same_row"]["n"]) \
        < 1e-3


# ============================================================================ brief version 2
CONV = {"rates": {
    "brief_diff_pair_level_mirrored": {"rate": 0.82, "n": 800},
    "brief_diff_pair_level_mirrored@high": {"rate": 0.94, "n": 300},
    "brief_tail_rail_side@high": {"rate": 0.97, "n": 600}, "brief_tail_rail_side": {"rate": 0.88, "n": 900},
    "brief_tail_centred_centred@high": {"rate": 0.85, "n": 600},
    "brief_tail_centred_centred": {"rate": 0.72, "n": 900},
    "brief_mirror_load_one_row@high": {"rate": 0.91, "n": 400}, "brief_mirror_load_one_row": {"rate": 0.91, "n": 400},
    "brief_cascode_same_col": {"rate": 0.61, "n": 1690},
    "brief_cascode_same_col@series": {"rate": 0.68, "n": 771},
    "brief_cascode_same_col@shared": {"rate": 0.56, "n": 919},
    "brief_signal_path_ltr_step": {"rate": 0.83, "n": 2800},
    "brief_rail_like_labelled": {"rate": 0.25, "n": 131},
    "brief_function_type_ok@amplifier": {"rate": 0.84, "n": 508},
    "brief_function_type_ok@rf_lc": {"rate": 0.50, "n": 236},
    "brief_feedback_outside": {"rate": 0.37, "n": 414},
}}


def test_brief2_drops_the_imprecise_statements_and_quotes_rates():
    c = load_design(OTA5T, "ota", flatten=False)
    v1, v2 = B.brief(c), B2.brief(c, conv=CONV)
    assert "stack levels" in v1 and "stack levels" not in v2
    assert "devices (name kind model" in v1 and "devices (name kind model" not in v2
    assert "is probably an input" not in v2 and "high fan-out" not in v2 and "branch:" not in v2
    assert "- diff_pair: halves level and mirrored 94% (high)" in v2
    assert "- tail: on the rail side of its pair 97% (high); centred on the pair's axis 85% (high)" in v2
    assert "- mirror_load: in one row 91% (high)" in v2
    assert "83% of dev path steps" in v2
    # every structure of the brief is still named with its roles and evidence
    for s in B.brief_data(c)["structures"]:
        assert f"{s['id']} {s['type']}" in v2


def test_brief2_cascodes_by_node_and_rail_like_as_a_fact():
    c = load_design(CASCODE, "dut", flatten=False)
    v2 = B2.brief(c, conv=CONV)
    assert "- cascode: in the column of the device it cascodes 68% (series node), 56% (shared node)" in v2 or \
        "- cascode: in the column of the device it cascodes 56% (shared node), 68% (series node)" in v2
    deck = """.subckt ldo VIN VSS VOUT VREF
M1 VOUT g VIN VIN pmos
M2 g VREF t VSS nmos
M3 g g VIN VIN pmos
M4 t VREF VSS VSS nmos
.ends ldo
"""
    c2 = load_design(deck, "ldo", flatten=False)
    if B.brief_data(c2)["facts"]["rail_like"]:
        t = B2.brief(c2, conv=CONV)
        assert "draw it like a rail" not in t and "like a rail in 25% of dev cases, otherwise as a wire" in t


def test_brief2_function_hypotheses_need_precision():
    # an RF / LC hypothesis (dev precision 50%) is left out, an amplifier one (84%) is kept with its rate
    deck = """.subckt lc out vdd vss vb
L1 vdd out 1n
M1 out vb vss vss nmos
C1 out vss 1p
.ends lc
"""
    c = load_design(deck, "lc", flatten=False)
    assert any("RF / LC" in h["text"] for h in B.brief_data(c)["hypotheses"])
    assert "RF / LC" not in B2.brief(c, conv=CONV)
    ota = load_design(OTA5T, "ota", flatten=False)
    if any("amplifier" in h["text"] for h in B.brief_data(ota)["hypotheses"]):
        assert "right in 84% of dev cases" in B2.brief(ota, conv=CONV)


def test_brief2_uses_the_learned_conventions_by_default():
    c = load_design(OTA5T, "ota", flatten=False)
    t = B2.brief(c)
    assert "n/a" not in t and "%" in t
