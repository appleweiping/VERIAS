"""ENG2 / WP-F -- config.py behaviour (single source of truth for every behaviour switch).

  * METHOD_V3 §7.2 `test_M3_flags.py::test_every_component_row_has_one_flag_changing_one_field` (owner WP-F): every §3
    component row has one N2S_ABL token, and on the r3 profile it changes exactly one top-level EngineConfig field;
  * `field=value` tokens; nested `router.` / `conv.` / `representation.` keys; unknown keys go to `params`;
  * the label gate comes from the active profile (labels.current_gate read N2S_LABEL_GATE only, WP0 verifier note);
  * `EngineConfig.active` is the single entry point (explicit cfg wins, else from_env).
Run: PYTHONPATH=src python -m pytest -q tests/round3/test_ENG2_config.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if (ROOT / "src" / "n2s").exists():
    sys.path.insert(0, str(ROOT / "src"))

from n2s.config import ABL_FLAGS, M3_FLAGS, EngineConfig, apply_flags, profile  # noqa: E402


@pytest.mark.parametrize("row", sorted(M3_FLAGS))
def test_every_component_row_has_one_flag_changing_one_field(row):
    r3 = profile("r3")
    tok = M3_FLAGS[row]
    cfg = apply_flags(r3, [tok])
    diff = EngineConfig.diff(r3, cfg)
    assert len(diff) == 1, f"{row} ({tok}) changes {sorted(diff)}"
    assert not cfg.flags, f"{row} ({tok}) fell through to a generic flag: {cfg.flags}"


def test_m3_tokens_are_known_or_field_assignments():
    names = set(EngineConfig.field_names())
    for row, tok in M3_FLAGS.items():
        if "=" in tok:
            assert tok.split("=", 1)[0] in names, (row, tok)
        else:
            assert tok in ABL_FLAGS, (row, tok)


def test_field_assignment_tokens():
    c = EngineConfig.from_env({"N2S_ABL": "gate_side=none,router.rrr_iters=0,conv.order=0,representation.rails=routed,"
                                          "direction_norm=on,beam_width=3"})
    assert c.gate_side == "none" and c.router.rrr_iters == 0 and c.conv.order == 0
    assert c.representation.rails == "routed" and c.direction_norm is True
    assert c.get("beam_width") == "3" and not c.flags
    with pytest.raises(ValueError):
        EngineConfig.from_env({"N2S_ABL": "zs_slot=maybe"})


def test_label_gate_follows_the_profile_and_the_override():
    assert EngineConfig.current_label_gate({}) == "g_name"
    assert EngineConfig.current_label_gate({"N2S_PROFILE": "r3"}) == "g_free"
    assert EngineConfig.current_label_gate({"N2S_PROFILE": "r3", "N2S_LABEL_GATE": "g_name"}) == "g_name"
    assert EngineConfig.current_label_gate({"N2S_LABEL_GATE": "g_free"}) == "g_free"


def test_active_is_the_single_entry_point():
    r3 = profile("r3")
    assert EngineConfig.active(r3) is r3
    assert EngineConfig.active(None, {"N2S_PROFILE": "r3"}) == r3
    assert EngineConfig.active(None, {}) == profile("r2")
    with pytest.raises(TypeError):
        EngineConfig.active({"profile": "r3"})


def test_r2_profile_is_unchanged_and_r3_carries_the_method_v3_defaults():
    r2, r3 = profile("r2"), profile("r3")
    assert EngineConfig() == r2
    assert (r2.gate_side, r2.place_mode, r2.direction_norm, r2.score, r2.bulk_rule) == \
        ("heuristic+local", "flat", False, "published", "r2")
    assert (r3.gate_side, r3.place_mode, r3.direction_norm, r3.score, r3.bulk_rule) == \
        ("heuristic", "blockwise", True, "xl", "implied_bulk")
    # legacy round-2 Table-IV arms keep their meaning (I5 §5.3)
    assert apply_flags(r2, ["noflipls"]).gate_side == "heuristic"
    assert apply_flags(r2, ["noflip"]).gate_side == "none"
    assert apply_flags(r2, ["mirroronly"]).gate_side == "mirror_only"
