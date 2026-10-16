"""Geometric matching is preserved without weakening electrical correspondence."""
import pytest

pytest.importorskip("ortools")

from n2s.config import profile
from n2s.netlist import parse_top
from n2s.symmetry import matched_branches

CASCODE = """.subckt top vip vin op on vb vbp vdd vss
M1 d1 vip tail vss nmos w=2u l=1u
M2 d2 vin tail vss nmos w=2u l=1u
M3 op vb d1 vss nmos w=1u l=1u
M4 on vb d2 vss nmos w=1u l=1u
M5 op vbp vdd vdd pmos w=2u l=1u
M6 on vbp vdd vdd pmos w=2u l=1u
M7 tail vb vss vss nmos w=1u l=1u
.ends top
"""


def circuit(text=CASCODE):
    return parse_top(text, "top", profile="r3", title=False)


def protected(c):
    return matched_branches(c, [("M1", "M2")], [("M1", "M2")], [[("M1", "M2")]], {"vdd", "vss", "0"})


def test_unique_multilevel_matches_preserve_roles_parameters_and_provenance():
    result = protected(circuit())
    assert result.pairs == [("M3", "M4"), ("M5", "M6")]
    assert result.groups == [[("M1", "M2"), ("M3", "M4"), ("M5", "M6")]]
    assert all(e["model_and_all_params_equal"] and e["reciprocal_unique_partner"] for e in result.evidence)
    assert result.evidence[1]["parents"] == [("M3", "M4")]
    reversed_c = circuit()
    reversed_c.devices.reverse()
    assert protected(reversed_c) == result


@pytest.mark.parametrize("old,new", [
    ("M4 on vb d2 vss nmos w=1u l=1u", "M4 on vb d2 vss nmos w=2u l=1u"),
    ("M4 on vb d2 vss nmos", "M4 on vb d2 vss nmos_other"),
    ("M4 on vb d2 vss", "M4 on vb d2 vdd"),
    ("M4 on vb d2 vss", "M4 d2 vb on vss"),
    ("M4 on vb d2 vss nmos w=1u l=1u", "M4 on vb d2 vss nmos w=1u l=1u m=2"),
])
def test_mismatch_or_ds_exchange_does_not_create_protected_branch(old, new):
    assert not protected(circuit(CASCODE.replace(old, new))).pairs


def test_multiple_possible_partners_are_not_chosen_by_name_or_order():
    text = CASCODE.replace(".ends top", "M4b onb vb d2 vss nmos w=1u l=1u\n.ends top")
    assert not protected(circuit(text)).pairs


def test_unresolved_parameter_does_not_establish_matching():
    text = CASCODE.replace("nmos w=1u l=1u", "nmos w={unknown} l=1u")
    assert not protected(circuit(text)).pairs


def test_five_transistor_mirror_load_is_protected_without_changing_pin_roles():
    from n2s.search import arrangement_context
    text = """.subckt top vip vin op vb vdd vss
M1 op vip tail vss nmos w=2u l=1u
M2 n2 vin tail vss nmos w=2u l=1u
M3 op n2 vdd vdd pmos w=4u l=1u
M4 n2 n2 vdd vdd pmos w=4u l=1u
M5 tail vb vss vss nmos w=1u l=1u
.ends top
"""
    c = circuit(text)
    original_pins = {d.name: dict(d.pins) for d in c.devices}
    ctx = arrangement_context({"id": "ota5", "circuit": c})
    assert ctx.pc.protected == (("M3", "M4"),)
    assert {d.name: dict(d.pins) for d in c.devices} == original_pins


def test_budget_exhaustion_keeps_protected_geometry():
    from n2s.search import arrangement_context
    from probe.m3 import place as P
    ctx = arrangement_context({"id": "cascode", "circuit": circuit()})
    spec = P.leaf_spec(ctx, [d.name for d in ctx.c.devices], ctx.pairs0, 0, budget=1e-9)
    leaf = P.solve_leaf(ctx, spec)
    assert leaf.status == "CONSTRUCTIVE"
    assert all(leaf.row[a] == leaf.row[b] and leaf.col[a] != leaf.col[b] for a, b in ctx.pc.protected)
    assert len({leaf.col[a] + leaf.col[b] for a, b in spec.hard}) == 1


def test_production_protects_branch_pairs_from_llm_and_matched_drop():
    from n2s.search import arrangement_context
    from probe.m3.roles import soft_edit, matched_edit
    ctx = arrangement_context({"id": "cascode", "circuit": circuit()})
    assert set(ctx.pc.protected) == {("M3", "M4"), ("M5", "M6")}
    assert set(ctx.pc.protected) <= ctx.pairs0.hard
    edits = [(p, "do_not_mirror") for p in ctx.pc.protected]
    assert soft_edit(ctx.pairs0, ctx.pc, edits).hard == ctx.pairs0.hard
    assert not soft_edit(ctx.pairs0, ctx.pc, edits).edits
    assert matched_edit(ctx.pairs0, ctx.pc, 20, 0).hard == ctx.pairs0.hard
    from n2s.recognize import recognize
    st = recognize(ctx.c, cfg=profile("r3"))
    assert set(st.protected_pairs) == set(ctx.pc.protected)


def test_matching_pair_and_branch_positions_survive_actual_drawio_export():
    from n2s.drawio import read_drawio
    from n2s.search import arrangement_context
    from probe.m3 import hierarchy as H, place as P
    from probe.m3.drawing import draw
    ctx = arrangement_context({"id": "cascode", "circuit": circuit()})
    state = P.make_state(ctx, H.decorate(ctx.z.ZS, ctx, ctx.side_fn), ctx.pairs0, 0, ctx.cache, ctx.cfg)
    pl, _, _ = P.placement(ctx, state, ctx.cfg)
    groups = [("M1", "M2"), ("M3", "M4"), ("M5", "M6")]
    assert len({pl.col[a] + pl.col[b] for a, b in groups}) == 1
    assert all(pl.row[a] == pl.row[b] and pl.flipH[a] != pl.flipH[b] for a, b in groups)
    sch, _, verified, text = draw(ctx, pl, cfg=ctx.cfg)
    assert verified, sch.meta.get("production_verdict")
    actual = read_drawio(text)
    axes = set()
    for a, b in groups:
        ia, ib = [actual.insts["dev_" + d] for d in (a, b)]
        axis2 = ia.x + ia.sym.w / 2 + ib.x + ib.sym.w / 2
        axes.add(axis2)
        assert ia.y == ib.y and ia.flipH != ib.flipH
        assert ia.pin_map == ib.pin_map
        for role in ia.sym.pins:
            xa, ya = ia.pin_xy(role)
            xb, yb = ib.pin_xy(role)
            assert xa + xb == axis2 and ya == yb
    assert len(axes) == 1
