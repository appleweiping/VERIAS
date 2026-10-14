"""WP-M3 probe engine: one flag per §3 row changing exactly one config field (METHOD_V3 §7.2 test_M3_flags.py).
Targets `probe.m3.config`; WP-F ports the flag table to `EngineConfig` / `N2S_ABL`."""
from __future__ import annotations

from probe.m3.config import FLAGS, ROW_FLAG, ProbeConfig, diff, with_flags


def test_every_component_row_has_one_flag_changing_one_field():
    base = ProbeConfig()
    rows = {"M2", "M3", "M4a", "M4b", "M5", "M6", "M7", "M8", "M9", "M10", "M11", "M12", "M13", "M14", "M15", "M16",
            "M17", "L2", "L3", "L4"}
    assert rows <= set(ROW_FLAG)
    for row, flag in ROW_FLAG.items():
        cfg = with_flags(base, [flag])
        d = diff(base, cfg)
        assert len(d) == 1, (row, flag, d)
        field, value = FLAGS[flag]
        assert d == {field: (getattr(base, field), value)}
    # every flag (incl. the pre-declared redesigns) changes exactly one field, and no two §3 rows share a field
    for flag in FLAGS:
        assert len(diff(base, with_flags(base, [flag]))) == 1
    fields = [FLAGS[f][0] for f in ROW_FLAG.values()]
    assert len(fields) == len(set(fields))


def test_unknown_flag_rejected():
    import pytest
    with pytest.raises(ValueError):
        with_flags(ProbeConfig(), ["no_such_flag"])


def test_fixed_budgets_and_constants():
    cfg = ProbeConfig()
    assert (cfg.n_slots, cfg.seeds_per_slot, cfg.E_move, cfg.E_lab, cfg.snapshot_at, cfg.bend_cap) == (3, 2, 12, 8, 12, 2)
    assert (1 + cfg.n_slots) * cfg.seeds_per_slot + cfg.E_move + cfg.E_lab == 28
    from probe.m3 import hierarchy as H
    from probe.m3 import place as PL
    assert H.K_MAX == 16 and H.PROX_MAX == 256 and PL.W_LVL == int(PL.W_HPWL * 2)
