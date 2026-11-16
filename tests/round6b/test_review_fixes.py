"""Round-6b integrity-review fixes (results/r6b/integrity_review.json): each test fails on the reviewed code.

Run: source scripts/env_local.sh && python -m pytest tests/round6b -q
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
HAS_XSCHEM = shutil.which("xschem") is not None


def test_direct_library_offers_3_terminal_mos_only_for_an_implied_bulk(tmp_path):
    from n2s.baselines.llm_direct import direct_library
    from n2s.engineer.engine import Engine
    d = tmp_path / "t.sp"
    d.write_text(".subckt t vdd gnd vin vout\nM1 vdd vin vout vout nmos\nM2 vout vin gnd gnd nmos\n.ends t\n")
    e = Engine(d, "t")
    with e.ctx.rails_ctx():
        lib = direct_library(e.c)
    assert "nmos3" not in lib.usable["M1"] and "nmos4" in lib.usable["M1"]
    assert "nmos3" in lib.usable["M2"]


def test_insert_col_must_open_room_and_insert_row_is_gone():
    from n2s.engineer.loader import load_deck
    from n2s.engineer.ops import PLAN_OPS, apply_plan_ops
    c = load_deck(ROOT / "data/r6_bench/ex_telescopic_ota/input.sp")["circuit"]
    plan = {"devices": {d.name: {"col": i, "row": 0} for i, d in enumerate(c.devices)}}
    _new, ok, rj = apply_plan_ops(plan, [{"op": "insert_col", "at": 0}, {"op": "insert_col", "at": 2}], c)
    assert len(ok) == 1 and len(rj) == 1 and "insert_row" not in PLAN_OPS


def test_review_prompt_does_not_depend_on_the_selection_rule():
    from n2s.engineer.prompts import review_request
    a = review_request("c", 1, 3, "state", structure_rule=True)
    b = review_request("c", 1, 3, "state", structure_rule=False)
    assert a == b


def test_replay_tag_picks_the_reply_that_names_the_requested_devices(tmp_path):
    from n2s.model import CachedClient, Message, ModelRequest, ScriptedClient
    w = CachedClient(ScriptedClient(replies=['{"plan": {"devices": {"a1": {}, "a2": {}}}}',
                                             '{"plan": {"devices": {"m1": {}, "m2": {}}}}']), tmp_path / "c")
    w.complete(ModelRequest(system="s", messages=[Message("user", "pair A: a1 a2")], tag="plan:ota:plan_loop"))
    w.complete(ModelRequest(system="s", messages=[Message("user", "pair B: m1 m2")], tag="plan:ota:plan_loop"))
    r = CachedClient(ScriptedClient(), tmp_path / "c", mode="replay_tag").complete(
        ModelRequest(system="new", messages=[Message("user", "cell with m1 and m2")], tag="plan:ota:plan"))
    assert set(r.data["plan"]["devices"]) == {"m1", "m2"}


def test_stale_lock_is_not_waited_on(tmp_path):
    import os
    import time
    from n2s.model import CachedClient, Message, ModelRequest, ScriptedClient
    c = CachedClient(ScriptedClient(replies=['{"x": 1}']), tmp_path / "c", lock_wait=5)
    req = ModelRequest(system="s", messages=[Message("user", "q")], tag="t")
    lock = (tmp_path / "c" / f"scripted__scripted__{req.fingerprint()[:32]}.lock")
    lock.write_text("dead")
    old = time.time() - 60
    os.utime(lock, (old, old))
    t0 = time.time()
    assert c.complete(req).data == {"x": 1} and time.time() - t0 < 4


@pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")
def test_finalize_version_policy_refuses_a_non_exact_version(tmp_path):
    from n2s.engineer.session import Session
    deck = tmp_path / "inv.sp"
    deck.write_text(".subckt inv vdd gnd a y\nM1 y a gnd gnd nmos w=1u l=1u\nM2 y a vdd vdd pmos w=2u l=1u\n.ends inv\n")
    s = Session(deck, tmp_path / "s", "inv", "t")
    with pytest.raises(ValueError):
        s.finalize("version:0")
    with pytest.raises(ValueError):
        s.finalize("nonsense")


def test_exemplars_never_show_the_target_family_or_test_pairs():
    """Exemplars come from the DEVELOPMENT data only (round 6b v2: the dev split and the original test split, which
    the frozen run turned into development data; v3: also test2, whose audit drove the v3 revision; v5: also test3) -
    never from the fresh split test4 - and never from the circuit's own family (leave-family-out)."""
    import json as _j
    from n2s.engineer.exemplars import _all, _manifest, select
    man = _manifest()
    assert all(man[e["pair"]]["split"] in ("dev", "test", "test2", "test3") for e in _all())
    assert not any(man[e["pair"]]["split"] == "test4" for e in _all())
    for pid, m in man.items():
        for e in select(pid):
            assert e["family_id"] != m["family_id"] and e["category"] == m["category"]
