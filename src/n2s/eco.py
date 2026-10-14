"""Incremental update / ECO (WP-E; I7 §4.11; ROUND3_DECISIONS.md amendment 8: parameter-only ECO as a measured
utility).

MVP stretch: update(prev_text, new_c) re-netlists the previous file, diffs it by identity and, when only attributes
changed, patches the <object> attributes and regenerates the label text; geometry is untouched and reverify runs
automatically. Anything else raises NeedsRegeneration with the reason. Full fix (fixed= placement, windowed CP-SAT,
partial rip-up) is post-deadline.

WP0 skeleton: signatures only.
"""
from __future__ import annotations


class NeedsRegeneration(Exception):
    """The change is not parameter-only (devices added/removed/rewired); carries the reason."""


def update(prev_text: str, new_c) -> tuple:
    """(new_text, reverify.Report) for a parameter-only change of the circuit drawn in prev_text."""
    raise NotImplementedError("WP-E: eco.update (I7 §4.11)")


__all__ = ["NeedsRegeneration", "update"]
