"""WP-I (group DATA) -- designer gold and reference acceptance (METHOD_V3 §7.2 rows owned by WP-I:
test_M3_designer_gold.py::{test_ltspice_designer_mirror_pairs_from_pins, test_align_const_json_symmetry_pairs_load,
test_reference_acceptance_rule, test_tau_maps_names_through_craw_rename}; written under this group's file prefix).
    PYTHONHASHSEED=0 python -m pytest -q tests/round3/test_DATA_designer_gold.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
if str(REPO / "src") not in sys.path:
    sys.path.insert(0, str(REPO / "src"))

from n2s import datasets as D  # noqa: E402
from n2s import designer_metrics as M  # noqa: E402
from n2s.eda import xschem_read as X  # noqa: E402
from n2s.netlist import parse_netlist  # noqa: E402
from n2s.schematic import Inst, Schematic  # noqa: E402
from n2s.symbols import Symbol  # noqa: E402

# ----------------------------------------------------------------------------------------------- xschem fixtures
NFET_SYM = """v {xschem version=3.4.4 file_version=1.2}
K {type=nmos
format="@spiceprefix@name @pinlist sky130_fd_pr__@model W=@W L=@L m=@m"
template="name=M1 model=nfet_01v8 W=1 L=1 m=1 spiceprefix=X"
}
L 4 -20 0 0 0 {}
L 4 0 -20 0 20 {}
L 4 0 -20 20 -30 {}
L 4 0 20 20 30 {}
B 5 17.5 -32.5 22.5 -27.5 {name=D dir=inout}
B 5 -22.5 -2.5 -17.5 2.5 {name=G dir=in}
B 5 17.5 27.5 22.5 32.5 {name=S dir=inout}
B 5 17.5 -2.5 22.5 2.5 {name=B dir=in}
"""
LAB_SYM = """v {xschem version=3.4.4 file_version=1.2}
K {type=label
format="*.alias @lab"
template="name=p1 lab=xxx"
}
B 5 -1.25 -1.25 1.25 1.25 {name=p dir=in}
"""
PAIR_SCH = """v {xschem version=3.4.4 file_version=1.2}
C {nfet.sym} 0 0 0 0 {name=M1 W=2 L=1 m=1}
C {nfet.sym} 200 0 0 1 {name=M2 W=2 L=1 m=1}
N 20 -30 20 -80 {lab=outp}
N 180 -30 180 -80 {lab=outn}
N 20 30 180 30 {lab=tail}
N 20 0 20 30 {lab=tail}
N 180 0 180 30 {lab=tail}
N -20 0 -60 0 {lab=inp}
N 220 0 260 0 {lab=inn}
C {lab_pin.sym} 20 -80 0 0 {name=l1 lab=outp}
C {lab_pin.sym} 180 -80 0 0 {name=l2 lab=outn}
C {lab_pin.sym} -60 0 0 0 {name=l3 lab=inp}
C {lab_pin.sym} 260 0 0 0 {name=l4 lab=inn}
C {lab_pin.sym} 100 30 0 0 {name=l5 lab=tail}
"""
PAIR_NET = """** sch_path: /x/pair.sch
**.subckt pair
XM1 outp inp tail tail sky130_fd_pr__nfet_01v8 W=2 L=1 m=1
XM2 outn inn tail tail sky130_fd_pr__nfet_01v8 W=2 L=1 m=1
**.ends
.end
"""


def _write(tmp_path, sch_text, name="pair.sch"):
    (tmp_path / "nfet.sym").write_text(NFET_SYM)
    (tmp_path / "lab_pin.sym").write_text(LAB_SYM)
    p = tmp_path / name
    p.write_text(sch_text)
    return X.read_sch(str(p), [str(tmp_path)])


def test_reference_acceptance_rule(tmp_path):
    sch = _write(tmp_path, PAIR_SCH)
    ok = X.accept_reference(sch, PAIR_NET, "sky130")
    assert ok["two_way"] and ok["pin_match"] and ok["wired_pin_share"] == pytest.approx(1.0) and ok["accepted"], ok
    # the reader's geometry: M2 is the mirror image of M1 (flip), detected from pin geometry
    assert M.mirror_pairs_from_pins(M.pin_coords(sch), M.device_kinds(sch)) == {frozenset({"M1", "M2"})}
    # (1) attribute disagreement with xschem's netlist -> rejected
    bad_w = X.accept_reference(sch, PAIR_NET.replace("XM2 outn inn tail tail sky130_fd_pr__nfet_01v8 W=2", "XM2 outn inn tail tail nfet W=3"),
                               "sky130")
    assert not bad_w["two_way"] and not bad_w["accepted"]
    # (1) topology disagreement -> rejected
    bad_t = X.accept_reference(sch, PAIR_NET.replace("XM2 outn inn tail", "XM2 outn inp tail"), "sky130")
    assert not bad_t["two_way"] and not bad_t["accepted"]
    # (2) a dangling pin (M2's gate wire and label removed) -> rejected even though the topology bijection holds
    dangling = "\n".join(ln for ln in PAIR_SCH.splitlines() if "220 0 260 0" not in ln and "lab=inn" not in ln)
    sch2 = _write(tmp_path, dangling, "dangling.sch")
    rec = X.accept_reference(sch2, PAIR_NET.replace("XM2 outn inn", "XM2 outn net1"), "sky130")
    assert rec["two_way"] and not rec["pin_match"] and not rec["accepted"] and rec["dangling_pins"] == ["M2.g"]
    # (3) every pin attached by a label placed on the pin, no wire: pin match holds, wired_pin_share < 0.5 -> rejected
    labels_only = """v {xschem version=3.4.4 file_version=1.2}
C {nfet.sym} 0 0 0 0 {name=M1 W=2 L=1 m=1}
C {nfet.sym} 200 0 0 1 {name=M2 W=2 L=1 m=1}
C {lab_pin.sym} 20 -30 0 0 {name=l1 lab=outp}
C {lab_pin.sym} 180 -30 0 0 {name=l2 lab=outn}
C {lab_pin.sym} -20 0 0 0 {name=l3 lab=inp}
C {lab_pin.sym} 220 0 0 0 {name=l4 lab=inn}
C {lab_pin.sym} 20 30 0 0 {name=l5 lab=tail}
C {lab_pin.sym} 180 30 0 0 {name=l6 lab=tail}
C {lab_pin.sym} 20 0 0 0 {name=l7 lab=tail}
C {lab_pin.sym} 180 0 0 0 {name=l8 lab=tail}
"""
    sch3 = _write(tmp_path, labels_only, "labels.sch")
    rec3 = X.accept_reference(sch3, PAIR_NET, "sky130")
    assert rec3["two_way"] and rec3["pin_match"] and rec3["wired_pin_share"] == 0.0 and not rec3["accepted"]


def test_xschem_transform_matches_the_rotation_macro():
    # flip mirrors x first, then rot turns by 90 degrees (y down): rot 1 maps (x, y) -> (-y, x)
    assert X.transform(20, -30, 0, 0) == (20, -30)
    assert X.transform(20, -30, 0, 1) == (-20, -30)
    assert X.transform(20, -30, 1, 0) == (30, 20)
    assert X.transform(20, -30, 2, 0) == (-20, 30)
    assert X.transform(20, -30, 3, 0) == (-30, -20)


def test_bus_labels_expand_like_xschem():
    from n2s.wpi.xschem_read import expand_label
    assert expand_label("a[3:0]") == ["a[3]", "a[2]", "a[1]", "a[0]"]
    assert expand_label("R[1..3]") == ["R1", "R2", "R3"]
    assert expand_label("x,y") == ["x", "y"]
    assert expand_label("plain") == ["plain"]


def test_eval_value_si_and_expressions():
    assert X.eval_value("1.5u") == pytest.approx(1.5e-6)
    assert X.eval_value("'1 * 2 '") == pytest.approx(2.0)
    assert X.eval_value("10meg") == pytest.approx(1e7)
    assert X.eval_value("@W") is None


# ----------------------------------------------------------------------------------------------- LTspice designer pairs
WEAVE = Path("/media/lenovo/data2/netlist2schematic/tools/weave/cli/symbols.json")
ASC = """Version 4
SHEET 1 880 680
SYMBOL nmos {x1} 0 {c1}
SYMATTR InstName M1
SYMBOL nmos {x2} 0 {c2}
SYMATTR InstName M2
SYMBOL res 400 0 R0
SYMATTR InstName R1
"""


@pytest.mark.skipif(not WEAVE.exists(), reason="Weave symbol table only on pw-server")
@pytest.mark.parametrize("x1,c1,x2,c2,pair", [
    (0, "R0", 224, "M0", True),          # mirror image about a vertical axis
    (0, "R90", 224, "M270", True),       # rotated devices, mirrored
    (0, "R0", 224, "R0", False),         # translated copy: not mirrored
])
def test_ltspice_designer_mirror_pairs_from_pins(x1, c1, x2, c2, pair):
    sch = D.asc_reference(ASC.format(x1=x1, c1=c1, x2=x2, c2=c2), "fixture")
    got = D.designer_pairs({"ref_schematic": sch, "circuit": None})
    assert (got == [["M1", "M2"]]) is pair, got


@pytest.mark.skipif(not WEAVE.exists(), reason="Weave symbol table only on pw-server")
def test_round2_weave_reader_double_mirrors_pins_and_fix_asc_mirror_restores_them():
    """baselines.weave.asc_to_schematic stores a mirrored symbol's pins already mirrored and also sets flipH, so
    pin_xy mirrors twice; fix_asc_mirror reads the drawn geometry (the pins land on the drawing's own wire ends)."""
    from n2s.baselines.weave import asc_to_schematic
    asc = ASC.format(x1=0, c1="R0", x2=224, c2="M0") + "WIRE 176 0 176 -64\n"     # wire on M2's mirrored drain
    raw, fixed = asc_to_schematic(asc, "f"), D.asc_reference(asc, "f")
    m2r = next(i for i in raw.insts.values() if i.dev == "M2")
    m2f = next(i for i in fixed.insts.values() if i.dev == "M2")
    wire_end = (176 * 0.625, 0.0)
    assert m2f.pin_xy("d") == pytest.approx(wire_end) and m2r.pin_xy("d") != pytest.approx(wire_end)


@pytest.mark.skipif(not (WEAVE.exists() and D.LT_DIR.exists()), reason="LTspice data only on pw-server")
def test_weave_fixed_reader_recovers_the_mirrored_drawings():
    r2, rej2 = D.circuits_ltspice(opaque=False, with_rejects=True, reader="r2")
    fx, rejf = D.circuits_ltspice(opaque=False, with_rejects=True, reader="weave_fixed")
    assert {i["id"] for i in r2} <= {i["id"] for i in fx}
    un2 = [r for r in rej2 if "unattached" in r["reason"]]
    unf = [r for r in rejf if "unattached" in r["reason"]]
    # pinned snapshot: 14 unattached-pin rejects under the round-2 reader, all with mirrored symbols; 13 recovered
    # (Common-emitter-BJT keeps 4 unattached pins for another reason)
    assert len(un2) == 14 and len(unf) <= 1 and len(fx) == len(r2) + len(un2) - len(unf)


# ----------------------------------------------------------------------------------------------- ALIGN gold
def test_align_const_json_gold_files_and_pair_rule():
    gold = D.align_gold()
    assert len(gold) == 40
    with_pairs = {k: v["pairs"] for k, v in gold.items() if v.get("pairs")}
    assert set(with_pairs) == {"high_speed_comparator", "niwc_opamp", "comparator"}
    assert len(with_pairs["high_speed_comparator"]) == 7 and ["mp11", "mp12"] in with_pairs["high_speed_comparator"]
    assert ["mn13", "mn14"] in with_pairs["high_speed_comparator"] and gold["high_speed_comparator"]["self_symmetric"] == ["mn0"]
    assert len(with_pairs["niwc_opamp"]) == 5 and gold["comparator"]["pairs_from"] == "variants"
    assert gold["vga_stage"]["groups"] == {"xdp": ["M00", "M01"]} and gold["vga_stage"]["pairs"] == []
    cons = [{"constraint": "GroupBlocks", "instances": ["a1", "a2"], "instance_name": "g1"},
            {"constraint": "GroupBlocks", "instances": ["b1", "b2"], "instance_name": "g2"},
            {"constraint": "SymmetricBlocks", "direction": "V", "pairs": [["g1", "g2"], ["c"], ["d", "e"]]}]
    r = D.align_const_pairs(cons)
    assert r["pairs"] == [["a1", "b1"], ["a2", "b2"], ["d", "e"]] and r["self_symmetric"] == ["c"]


@pytest.mark.skipif(not D.ALIGN_DIR.exists(), reason="ALIGN benchmark netlists only on pw-server")
def test_align_const_json_symmetry_pairs_load():
    """>= 1 pair for every benchmark circuit that declares symmetry, and every gold id maps to an IR device of the same
    kind (METHOD_V3 §7.2)."""
    gold = D.align_gold()
    items = {it["id"]: it for it in D.align(opaque=False)}
    declaring = [k for k, v in gold.items() if v.get("pairs") and f"al_{k}" in items]
    assert declaring == ["high_speed_comparator"]
    for k in declaring:
        it = items[f"al_{k}"]
        pairs = D.align_gold_pairs(it, gold)
        assert len(pairs) == len(gold[k]["pairs"]) >= 1
        kinds = {d.name: d.kind for d in it["circuit"].devices}
        assert all(kinds[a] == kinds[b] for a, b in pairs)


# ----------------------------------------------------------------------------------------------- tau under C-raw
def test_tau_maps_names_through_craw_rename():
    text = "M1 a b 0 0 nmos\nM2 c b 0 0 nmos\nM3 a a vdd vdd pmos\nM4 c a vdd vdd pmos\nM5 b b 0 0 nmos\n.end"
    item = {"id": "mirror", "circuit": parse_netlist(text, "mirror"), "source": "unit"}
    pos = {"M1": (0, 100), "M2": (200, 100), "M3": (0, 0), "M4": (200, 0), "M5": (100, 200)}
    ref = Schematic("ref")
    for n, (x, y) in pos.items():
        ref.add(Inst(id=n, sym=Symbol("nmos", 40, 60, {"d": (40, 0)}), x=x, y=y, role="device", dev=n, label=n))
    other = {"M1": (0, 0), "M2": (200, 100), "M3": (100, 100), "M4": (200, 0), "M5": (0, 200)}
    for seed in range(4):
        out = D.make_condition(item, "raw", seed=seed)
        gen = Schematic("gen")
        for n, (x, y) in other.items():
            new = out["dev_rename"][n]
            gen.add(Inst(id=new, sym=Symbol("nmos", 40, 60, {"d": (40, 0)}), x=x, y=y, role="device", dev=new, label=new))
        base = Schematic("base")
        for n, (x, y) in other.items():
            base.add(Inst(id=n, sym=Symbol("nmos", 40, 60, {"d": (40, 0)}), x=x, y=y, role="device", dev=n, label=n))
        assert M.order_agreement(gen, ref, name_map=out["dev_name_map"]) == M.order_agreement(base, ref)
