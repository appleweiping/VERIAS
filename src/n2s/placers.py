"""Placer registry (WP-F; I5 §5.4.5; ROUND3_DECISIONS.md amendment 9 template placer).

Interface: PLACERS[name](c, st, *, seed=0, cfg=None, source=None, col_gap=45) -> place.Placement

| name          | definition                                                                                      |
| anchor        | CP-SAT with cfg.conv and the I5/I6 symmetry protocol                                            |
| reduced       | use_rows=False, symmetry off, port sides off; keeps stack, HPWL, vspan, width ("reduced-convention") |
| cfree         | reduced + stack=0, R = ceil(sqrt(n)) + 1, gate_side=none ("convention-free")                   |
| template      | recognised blocks by fixed templates, no CP-SAT (Hsu & Lin spirit, not a reimplementation)     |
| elk / weave   | layout-only runs of the baselines, then from_drawing                                            |
| from_drawing  | slot mapping of a drawing (x-clusters -> columns, y order kept); records fidelity tau_x/tau_y   |
| hier          | I6 place_hier (after the MVP)                                                                   |

WP0 skeleton: the registry is EMPTY on purpose. tests/round3/test_I5_component_attribution.py::
test_router_registry_has_an_external_level checks registry membership and stays red until WP-F registers working
placers (registering stubs would make it pass vacuously).
"""
from __future__ import annotations

PLANNED = ("anchor", "reduced", "cfree", "template", "elk", "weave", "from_drawing", "hier")

PLACERS: dict = {}   # name -> callable(c, st, *, seed=0, cfg=None, source=None, col_gap=45) -> Placement


def register(name: str):
    """Decorator: PLACERS[name] = fn."""
    def deco(fn):
        PLACERS[name] = fn
        return fn
    return deco


def from_drawing(c, st, *, seed: int = 0, cfg=None, source=None, col_gap: int = 45):
    """Slot mapping of an existing drawing (port of fx_cert_factorial.slotify_t) with fidelity statistics."""
    raise NotImplementedError("WP-F: placers.from_drawing (I5 §5.4.5)")


def template(c, st, *, seed: int = 0, cfg=None, source=None, col_gap: int = 45):
    """Building-block template placer (stages left to right by I6 signal flow, bias leftmost)."""
    raise NotImplementedError("WP-F: placers.template (I5 §5.4.5)")


__all__ = ["PLANNED", "PLACERS", "register", "from_drawing", "template"]
