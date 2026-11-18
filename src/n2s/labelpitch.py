"""Which pitch rung a plan's own label nets choose (plan key `label_pitch`; review fix of the readability branch).

The exactness ladder (n2s.engine7) keeps the first pitch of PITCH_LADDER at which the drawing is exact. A plan label
net is drawn with one label per pin, all or nothing (n2s.realize): when one of its pins has no room for its label the
net rolls back to a wire tree (info["label_rollbacks"]). Under one placement for a plan with rows / cols (readability
step s1, spec C1) that happens at the first pitch for nets the plan names, e.g. a bias net drawn as labels in the
official drawing then crosses the circuit as long wires.

  "keep"   when some of the plan's label nets roll back at the first exact rung, the wider rungs are tried as well and
           the first exact one at which fewer of them roll back is kept (it stops at one where none does). Compaction
           after routing (n2s.compact) then removes the extra room the labels did not need.
  "first"  the first exact rung, whatever rolls back (the ladder before this fix).

Only the plan's own `label_nets` count (not the label policy's nets nor the islands' bridge labels). Plans without
label nets draw exactly as before. Recorded in info["label_pitch"] = {mode, how, tries, rung_first, rung, rolled_back,
wider}.
"""
from __future__ import annotations

MODES = ("keep", "first")
DEFAULT = "first"
# the plan key's schema (n2s.studio.tools MODEL_PLAN_SCHEMA)
SCHEMA = {"type": "string", "enum": list(MODES),
          "description": "when some of the plan's label_nets do not fit as labels at the tightest pitch (they would be "
                         "drawn as wires): \"keep\" draws the drawing at a wider pitch where they fit (compaction "
                         "then removes the room the labels did not need); \"first\" (default) keeps the tightest "
                         "exact pitch and draws those nets as wires"}


def params(plan: dict | None) -> tuple[str, str]:
    """(mode, how): how = 'default' (key absent or malformed: draft.sanitize_plan drops a malformed value,
    tools.plan_problems rejects it) or 'explicit'."""
    v = (plan or {}).get("label_pitch")
    if isinstance(v, str) and v.strip().lower() in MODES:
        return v.strip().lower(), "explicit"
    return DEFAULT, "default"
