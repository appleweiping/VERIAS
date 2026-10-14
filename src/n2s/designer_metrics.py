"""Designer-agreement metrics (WP-I; I8 §4.7-4.8; plan §2.5 #20: implemented here, re-exported by metrics.py (WP-K);
ROUND3_DECISIONS.md §2: designer agreement (tau-b, mirrored-pair F1 against designer drawings and ALIGN constraints) is
a pre-registered primary outcome).

  order_agreement(sch, ref, tol=5)       Kendall tau-b per axis on quantized coordinates; exact own-slot null E = 0
  ref_agree_kappa(sch, ref, n_perm, seed) legacy ref_agree with its own-slot chance and kappa (continuity only)
  grouping_ari(sch, ref, axis, tol)      row / column grouping ARI (numpy, no scikit-learn)
  pin_coords(sch)                        {device: {pin role: (x, y)}} from the drawn geometry
  mirror_pairs_from_pins(pins, kinds, tol) mirrored pairs by pin geometry (reflection about a common axis), matched
  terminal_order_agreement(gen, ref, tol) vertical order of terminal pairs by pin identity; bulk excluded; no roles
  label_decisions(sch) / label_f1(pred, gold)  label-style decisions and F1
  conventions(sch, c, st=None, ext=None, netmap=None, *, gt=None)  convention compliance against gold structures
Content-free baselines are reported in every table (random grid, export order, name order, default orientation).

WP0 skeleton: signatures only.
"""
from __future__ import annotations


def order_agreement(sch, ref, tol: float = 5.0) -> dict:
    """{'tau_x', 'tau_y', 'tau', 'n_pairs_x', 'n_pairs_y'}."""
    raise NotImplementedError("WP-I: designer_metrics.order_agreement (I8 §4.7 a)")


def ref_agree_kappa(sch, ref, n_perm: int = 1000, seed: int = 0) -> dict:
    raise NotImplementedError("WP-I: designer_metrics.ref_agree_kappa (I8 §4.7 a)")


def grouping_ari(sch, ref, axis: int, tol: float = 5.0) -> float:
    raise NotImplementedError("WP-I: designer_metrics.grouping_ari (I8 §4.7 b)")


def pin_coords(sch) -> dict:
    raise NotImplementedError("WP-I: designer_metrics.pin_coords (I8 §4.7 c)")


def mirror_pairs_from_pins(pins: dict, kinds: dict, tol: float = 5.0) -> set:
    """set[frozenset] of mirrored device pairs."""
    raise NotImplementedError("WP-I: designer_metrics.mirror_pairs_from_pins (I8 §4.7 c)")


def terminal_order_agreement(pins_gen: dict, pins_ref: dict, tol: float = 5.0) -> float:
    raise NotImplementedError("WP-I: designer_metrics.terminal_order_agreement (I8 §4.7 d)")


def label_decisions(sch) -> set:
    raise NotImplementedError("WP-I: designer_metrics.label_decisions (I8 §4.5)")


def label_f1(pred: set, gold: set) -> tuple:
    """(precision, recall, F1)."""
    raise NotImplementedError("WP-I: designer_metrics.label_f1 (I8 §4.5)")


def conventions(sch, c, st=None, ext=None, netmap=None, *, gt=None) -> dict:
    """Convention compliance; with gt the rules are evaluated against gold structures (no generator component)."""
    raise NotImplementedError("WP-I: designer_metrics.conventions (I8 §4.8)")


__all__ = ["order_agreement", "ref_agree_kappa", "grouping_ari", "pin_coords", "mirror_pairs_from_pins",
           "terminal_order_agreement", "label_decisions", "label_f1", "conventions"]
