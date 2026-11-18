"""Port policy (readability round 7, step s4; spec C4): how the engine honours a plan's `port_side`.

A plan's `port_side` {net: L|R|T|B} asks for a net's port glyph on one side of the drawing. Before this step realize
put the glyph beyond the device extent on that side, level with the net's outermost pin there, however far that pin
was from the side: tails of up to 6.5 pitches with up to 7 bends, and every bottom-side port floated (its glyph's
coarse box covered the one cell its wire must take). The official dev drawings never draw a port tail longer than
3 pitches. Three settings decide how far the engine goes for a requested side:

  pull  CP-SAT placement weight (n2s.place): the device of the net nearest to the requested side is pulled toward
        that side (the slots between it and the side: L its column, R width - column, T its row, B last row - row)
        with this weight per slot beyond `free`. 0 = off.
  free  slots from the side that cost nothing (a port that close needs no long tail).
  tail  the longest port tail realize draws, in device pitches (the drawing's median nearest-neighbour distance of
        device centres, as n2s.portcheck measures it). A requested-side port that would need a longer straight tail
        is drawn at its outermost pin's free exit instead (recorded with why "tail": the side is not drawn); a tail
        the router draws longer (a detour) is cut back to the cap, or the glyph re-hung off the rest of its net
        (why "route"). None = no cap.

Plan key `port_policy` (n2s.studio.tools MODEL_PLAN_SCHEMA):
  absent                            DEFAULT = {tail: 3, pull: 0, free: 2} (the pull is off by default: on the dev
                                    probe a weight of 1 beyond 2 free slots raised the oracle DF-X by +0.013 at equal
                                    crossings, but on dev_confirm90 it added crossings, +2% where the step without it
                                    cuts them by 6%; readability step s4, refine-logs/round7/READABILITY.md)
  {"tail": t, "pull": w, "free": f} these settings (a missing one keeps its default)
  "none"                            no pull and no cap: every requested side drawn whatever the tail (the round-2
                                    behaviour, apart from the always-on fixes below)

Always on, whatever the key (they change where a port glyph sits and how it is wired, never which side a plan asked
for):
  * a port whose route fails is re-hung on a straight stub off its routed tree instead of floating, joined by name
    (and a bottom-side glyph no longer blocks its own exit);
  * a port net drawn with labels gets its port glyph instead of the label of its outermost pin toward the requested
    side (else the side its class suggests: outputs right, the rest left): on a tail out to that side within the cap,
    else at the pin's label stub - instead of a name-joined pin in a column at the top-left corner;
  * the column of name-joined port pins that remain (rails drawn with markers, nets drawn nowhere) sits 3 grid steps
    from the drawing instead of 8, moved further out only where something is in the way (engine7.ensure_ports).
"""
from __future__ import annotations

DEFAULT_TAIL = 3.0              # pitches: the official dev drawings' longest port tail
DEFAULT_PULL = 0                # CP-SAT weight per slot beyond `free` (W_PLAN is 6 per slot of a row / column target);
                                # off by default (the dev confirmation set: more crossings with it)
DEFAULT_FREE = 2                # slots from the side that the pull leaves free
MAX_PULL = 20
MAX_FREE = 50
OFF = "none"
DEFAULT = {"tail": DEFAULT_TAIL, "pull": DEFAULT_PULL, "free": DEFAULT_FREE}

# the plan key's schema (n2s.studio.tools MODEL_PLAN_SCHEMA / PLAN_SCHEMA; a string must be "none", which
# tools.plan_problems checks: the studio's schema subset has no oneOf)
SCHEMA = {"type": ["object", "string"],
          "description": "how port_side is honoured: {tail, pull, free} or \"none\". tail: the longest port tail, in "
                         "device pitches (a requested side that needs more is drawn at the net's outermost pin and "
                         "reported unmet); pull: placement weight drawing the net's outermost device toward its "
                         "requested side for every slot beyond free (0 = off). Default {tail: 3, pull: 0, free: 2}. "
                         "\"none\": no cap and no pull, every requested side drawn whatever the tail",
          "properties": {"tail": {"type": "number", "exclusiveMinimum": 0},
                         "pull": {"type": "integer", "minimum": 0, "maximum": MAX_PULL},
                         "free": {"type": "integer", "minimum": 0, "maximum": MAX_FREE}},
          "additionalProperties": False}


def _whole(x, lo, hi) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and lo <= x <= hi and float(x) == int(x)


def _positive(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and x > 0


def params(plan: dict | None) -> tuple[dict, str]:
    """({"tail": pitches or None, "pull": weight, "free": slots}, mode) of a plan: mode 'default' (key absent),
    'explicit' ({tail, pull, free}) or 'none' (no cap, no pull). A malformed value counts as absent, a malformed entry
    keeps its default (draft.sanitize_plan drops them; tools.plan_problems rejects them)."""
    v = (plan or {}).get("port_policy")
    if isinstance(v, str) and v.strip().lower() == OFF:
        return {"tail": None, "pull": 0, "free": 0}, "none"
    out = dict(DEFAULT)
    if isinstance(v, dict):
        if _positive(v.get("tail")):
            out["tail"] = float(v["tail"])
        if _whole(v.get("pull"), 0, MAX_PULL):
            out["pull"] = int(v["pull"])
        if _whole(v.get("free"), 0, MAX_FREE):
            out["free"] = int(v["free"])
        return out, "explicit"
    return out, "default"


def sanitize(v):
    """(kept value or None, [problems]) for draft.sanitize_plan: "none" in any case is kept as "none"; a tail that is
    not a positive number, a pull or free that is not a whole number in range, and unknown entries are dropped and
    reported (an object none of whose entries is kept is dropped whole); any other value is dropped whole."""
    if isinstance(v, str):
        if v.strip().lower() == OFF:
            return OFF, []
        return None, [f"port_policy {v!r}: a string must be \"none\""]
    if not isinstance(v, dict):
        return None, [f"port_policy {v!r}: not an object or \"none\""]
    keep, probs = {}, []
    for k, x in v.items():
        if k == "tail":
            if _positive(x):
                keep["tail"] = float(x)
            else:
                probs.append(f"port_policy.tail {x!r}: not a positive number of pitches")
        elif k == "pull":
            if _whole(x, 0, MAX_PULL):
                keep["pull"] = int(x)
            else:
                probs.append(f"port_policy.pull {x!r}: not a whole number in [0, {MAX_PULL}]")
        elif k == "free":
            if _whole(x, 0, MAX_FREE):
                keep["free"] = int(x)
            else:
                probs.append(f"port_policy.free {x!r}: not a whole number in [0, {MAX_FREE}]")
        else:
            probs.append(f"port_policy.{k}: unknown entry")
    if v and not keep:                     # every entry dropped: a malformed value, dropped whole (review fix)
        return None, probs
    return keep, probs


def side_requests(plan: dict | None, nets) -> dict:
    """{net: side} of the plan's port_side entries with a valid side whose net is in `nets` (the non-rail nets of the
    circuit being placed)."""
    out = {}
    for n, s in sorted(((plan or {}).get("port_side") or {}).items()):
        s_ = str(s or "").upper()[:1]
        if s_ in ("L", "R", "T", "B") and n in nets:
            out[n] = s_
    return out
