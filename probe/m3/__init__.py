"""WP-M3 probe engine for METHOD_V3 (refine-logs/round3/METHOD_V3.md §2, §4.4, §6.1, §7.1, §7.2).

The probe engine is the round-2 engine (`n2s`, profile r2, unchanged) plus the I6 prototype recognizer and the method
A/C/judge probe code, assembled behind the METHOD_V3 §2 interfaces. Every C decision of the development protocol runs
on it (METHOD_V3 §6.1, "Engine"). Its modules are written as the production module skeletons, so the production work
packages port them rather than rewrite them:

| probe module            | production target (owner)                        |
|-------------------------|--------------------------------------------------|
| `probe.m3.canon`        | `n2s/canon.py` (WP-H, with I8 `canonical_order`)  |
| `probe.m3.roles`        | `n2s/roles.py`, `n2s/recognize.py` (WP-H)         |
| `probe.m3.hierarchy`    | `n2s/hierarchy.py` (WP-H)                         |
| `probe.m3.place`        | `n2s/place.py` (WP-P)                             |
| `probe.m3.drawing`      | `n2s/realize.py` (WP-G), `n2s/metrics.py` (WP-K)  |
| `probe.m3.labels`       | `n2s/labels.py` (WP-J)                            |
| `probe.m3.agent`        | `n2s/agent.py` (WP-J)                             |
| `probe.m3.search`       | `n2s/search.py` (WP-J)                            |
| `probe.m3.config`       | `n2s/config.py`, `n2s/ablation.py` (WP-F)         |
| `probe.m3.stats`        | `scripts/analyze_components.py` (WP-K)            |
| `probe.m3.splits`       | `data/dev_splits_r3.json` writer (WP-K)           |

The five ports of METHOD_V3 §6.1 live in: `canon.canonical_order`; rule L1 (labels are routing-only, no islands, no
name-based auto-bridges: `drawing.draw` never re-places, `place` never sees labels); the I6 feasibility lemma with
slack domains, constructive witness and symmetry-preserving compaction (`place.solve_leaf`); the gate-side heuristic
(`place.orient`, the HPWL flip local search is never called); flow-level rows (`place.compose(align_rows='flow_level')`).

No LLM or VLM call is ever made by this package: `agent.plan_v3` reads a response cache only and raises `CacheMiss`.
"""
from __future__ import annotations

import os
import sys

ENGINE_VERSION = "m3-probe-0.1"


def _ensure_n2s_on_path():
    """Import `n2s` from this checkout's `src/` when it is not importable already (tests and server runs set
    PYTHONPATH explicitly; this is only a convenience)."""
    try:
        import n2s  # noqa: F401
        return
    except ImportError:
        pass
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.normpath(os.path.join(here, "..", "..", "src"))
    if os.path.isdir(os.path.join(src, "n2s")) and src not in sys.path:
        sys.path.insert(0, src)


_ensure_n2s_on_path()
