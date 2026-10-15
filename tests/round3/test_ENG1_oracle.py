"""ENG1 (WP-H): the I6 prototype oracle (r3/I6/final/oracle_final_I6.py, 26/26 on the prototype) re-run on the
production recognizer, roles and hierarchy (ACCEPTANCE.md WP-H harness "prototype oracle 26/26").

The I6 recognizer is selected explicitly (mode='declared'), so these checks hold under any engine profile.
Run: PYTHONPATH=src python -m pytest -q tests/round3/test_ENG1_oracle.py
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

import pytest

_root = Path(__file__).resolve().parents[2]
if (_root / "src" / "n2s").exists():
    sys.path.insert(0, str(_root / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_I6_final_contract as T  # noqa: E402
from n2s.hierarchy import build_hierarchy  # noqa: E402
from n2s.netlist import parse_netlist  # noqa: E402
from n2s.recognize import recognize  # noqa: E402


def _run(txt, name="c"):
    c = parse_netlist(txt, name)
    return c, recognize(c, mode="declared")


def _seeds(st):
    return {tuple(sorted(k.devices)): k for k in st.candidates if k.kind in ("diff", "cc")}


def _stages(c, st, back=None):
    f = (lambda x: back[x]) if back else (lambda x: x)
    h = build_hierarchy(c, st)
    return sorted((n.role, tuple(sorted(f(d) for d in n.devices))) for n in h.leaves()), h


def test_oracle_tri_stage1_pair_and_rejections():
    c, st = _run(T.TRI, "tri")
    acc = sorted(p for p, k in _seeds(st).items() if k.status == "accepted" and set(p) <= {"M1", "M2", "M3"})
    assert acc == [("M1", "M2")]
    s = _seeds(st)
    assert all(s[k].status == "rejected" and s[k].reason for k in (("M1", "M3"), ("M2", "M3")))
    assert 0 < s[("M1", "M2")].margin < float("inf")


def test_oracle_tri3_bank_without_hard_pair():
    c, st = _run(T.TRI3, "tri3")
    assert st.banks and not any(set(p) & {"M1", "M2", "M3"} for p in st.sym_pairs)


def test_oracle_quad_one_multi_pair_pairing_the_inputs():
    c, st = _run(T.QUAD, "quad")
    mp = [x for x in st.composites if x["kind"] == "multi_pair"]
    gate = {"M8": "vin1", "M9": "vin1", "M10": "vin2", "M11": "vin2"}
    assert len(mp) == 1 and all({gate[a], gate[b]} == {"vin1", "vin2"} for a, b in mp[0]["pairs"])


def test_oracle_latch_pairs_and_kind():
    c, st = _run(T.LATCH, "latch")
    pairs = {tuple(sorted(p)) for p in st.sym_pairs}
    assert ("M2", "M3") in pairs and ("M8", "M9") in pairs and any(x["kind"] == "latch" for x in st.composites)


def test_oracle_dda_pairs():
    c, st = _run(T.DDA, "dda")
    pairs = {tuple(sorted(p)) for p in st.sym_pairs}
    assert ("Q4", "Q5") in pairs and ("Q2", "Q3") in pairs


@pytest.mark.parametrize("nm", ["TRI", "TRI3", "QUAD", "LATCH", "DDA", "LDO", "BIAS_AMP"])
def test_oracle_one_partner(nm):
    c, st = _run(getattr(T, nm))
    use = Counter(d for p in st.sym_pairs for d in p)
    assert all(v == 1 for v in use.values()), st.sym_pairs


def test_oracle_ldo_vin_is_a_supply_without_pairs():
    c, st = _run(T.LDO, "ldo")
    assert st.roles.is_supply("VIN")
    assert not any(k.node == "VIN" and k.status == "accepted" for k in _seeds(st).values())


@pytest.mark.parametrize("nm", ["BODY_TIED_PMOS_PAIR", "RES_TAIL_PAIR"])
def test_oracle_real_tail_kept(nm):
    c, st = _run(getattr(T, nm))
    assert ("M1", "M2") in {tuple(sorted(p)) for p in st.sym_pairs}


def test_oracle_external_bias_pin_roles():
    c, st = _run(T.EXT_BIAS, "eb")
    assert st.roles.role("q7") == "bias" and st.roles.role("inp") == st.roles.role("inn") == "signal_in"


@pytest.mark.parametrize("nm", ["TRI", "BIAS_AMP", "LDO", "QUAD", "LATCH"])
def test_oracle_renaming_invariance_of_pairs_and_stages(nm):
    c = parse_netlist(getattr(T, nm), "x")
    c2, back = T._rename(c)
    st, st2 = recognize(c, mode="declared"), recognize(c2, mode="declared")
    p1 = {tuple(sorted(p)) for p in st.sym_pairs}
    p2 = {tuple(sorted(back[x] for x in p)) for p in st2.sym_pairs}
    s1, _ = _stages(c, st)
    s2, _ = _stages(c2, st2, back)
    assert p1 == p2 and s1 == s2


def test_oracle_bias_amp_stages_and_compensation():
    c, st = _run(T.BIAS_AMP, "ba")
    _, h = _stages(c, st)
    stg = {n.role: set(n.devices) for n in h.leaves()}
    assert stg.get("bias") == {"I1", "M8", "M9", "M10"}
    assert stg.get("input") == {"M1", "M2", "M3", "M4", "M5"}
    assert stg.get("output") == {"M6", "M7"}
    assert any(r.kind == "compensation" and r.device == "Cc" for r in h.relations)


def test_oracle_ldo_feedback_output_to_input():
    c, st = _run(T.LDO, "ldo")
    _, h = _stages(c, st)
    assert any((e.src_role, e.dst_role) == ("output", "input") for e in h.signal_flow.feedback)
