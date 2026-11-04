"""Designer-agreement metrics (WP-I; I8 §4.7-4.8; plan §2.5 #20: implemented here, re-exported by metrics.py (WP-K);
ROUND3_DECISIONS.md §2: designer agreement (tau-b, mirrored-pair F1 against designer drawings and ALIGN constraints) is
a pre-registered primary outcome).

  order_agreement(sch, ref, tol=5)       Kendall tau-b per axis on quantized coordinates; exact own-slot null E = 0
  ref_agree_kappa(sch, ref, n_perm, seed) legacy ref_agree with its own-slot chance and kappa (continuity only)
  grouping_ari(sch, ref, axis, tol)      row / column grouping ARI (pure Python, no scikit-learn)
  pin_coords(sch)                        {device: {pin role: (x, y)}} from the drawn geometry
  mirror_pairs_from_pins(pins, kinds, tol) mirrored pairs by pin geometry (reflection about a common axis), matched
  terminal_order_agreement(gen, ref, tol) vertical order of terminal pairs by pin identity; bulk excluded; no roles
  label_decisions(sch) / label_f1(pred, gold)  label-style decisions and F1
  conventions(sch, c, st=None, ext=None, netmap=None, *, gt=None)  convention compliance against gold structures
plus own_slot_null, pair_f1 / mirror_pair_f1 (MP outcome), position_pairs, content-free baselines.
Content-free baselines are reported in every table (random grid, export order, name order, default orientation).

The implementation is in n2s/wpi/designer_metrics.py (see n2s/wpi/__init__.py for why); this module is the API.
"""
from __future__ import annotations

from .wpi.designer_metrics import (EPS, MIRROR_KINDS, adjusted_rand_index, center, centers,  # noqa: F401
                                   content_free_layouts, conventions, conventions_gt, default_orientation_pins,
                                   dev_insts, device_kinds, flow_terminals, grouping_ari, kendall_tau_b,
                                   label_counts, label_decisions, label_f1, mirror_pair_f1, mirror_pairs_from_pins,
                                   order_agreement, order_agreement_xy, own_slot_null, pair_f1, pin_coords,
                                   position_pairs, ref_agree_kappa, terminal_order_agreement)

__all__ = ["order_agreement", "ref_agree_kappa", "grouping_ari", "pin_coords", "mirror_pairs_from_pins",
           "terminal_order_agreement", "label_decisions", "label_f1", "conventions",
           "order_agreement_xy", "kendall_tau_b", "own_slot_null", "adjusted_rand_index", "device_kinds",
           "position_pairs", "pair_f1", "mirror_pair_f1", "label_counts", "conventions_gt", "flow_terminals",
           "content_free_layouts", "default_orientation_pins", "dev_insts", "center", "centers"]
