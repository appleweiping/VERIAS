"""Label policy after placement (readability round 7, step s3; spec C2).

A plan without its own label list (no `label_nets` key: the rules arm's empty plan, the prior's relations, every
hierarchical cell drawn by io/xschem_hier with an empty plan, a draft that leaves labels to the engine) used to get no
signal-net labels at all except the island-bridge nets of `place.island_split`. Long multi-pin nets were then drawn as
one wire tree across the whole sheet, and they carried most of the bends and crossings of such drawings.

After placement, before the exactness ladder, `policy_labels` adds every net to the label set that meets all of:
  * not a rail (is_ground / is_supply by name or by the deck's rail context);
  * on at least 2 devices (MOS bulks not counted);
  * the official dev drawings label nets of its class and fan-out at a rate >= `rate`
    (labels.by_class_fanout["<class>|<bucket>"], else labels.by_class["<class>"], with at least MIN_N dev cases;
    class = n2s.netclass.net_class (= studio.brief.net_class, through which the conventions were fitted), fan-out =
    pins without MOS bulks, as the conventions were fitted). The rates are read from RATES (label_rates.json), the
    engine's own frozen copy of those two tables of the studio's knowledge/learned_conventions.json (review fix: a
    later knowledge batch changes the prompts, not the engine's default drawings; to move the engine to new rates,
    write a new snapshot and run the engine gate); its sha is recorded in info["label_policy"]["rates"];
  * its devices' slot span (max col - min col) + (max row - min row) >= `span`;
  * not in the plan's wire_nets or port_side, not already a label net (plan or island bridge);
  * not supply-like (n2s.railpolicy's detector, readability step s7; it replaced step s3's short name list: VBAT*,
    V+ / V-, a VIN* that powers a transistor). Inside realize_plan the detector's supplies are rails already for a
    plan that does not lay the circuit out; the test matters for the other plans.
The nets go through realize's all-or-nothing label path (a net whose labels cannot all be placed is rolled back to a
wire and reported in label_rollbacks); every candidate drawing is still verified by the engine ladder.

Plan key `label_policy` (n2s.studio.tools MODEL_PLAN_SCHEMA):
  absent                  the default policy {rate 0.2, span 4} when the plan has no `label_nets` key; off when it
                          has one (a plan's own label list stays authoritative, even an empty one)
  {"rate": r, "span": s}  the policy with these thresholds (missing ones default), applied in addition to the plan's
                          own label_nets
  "none"                  off
"""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path

from .netclass import net_class
from .netlist import Circuit, is_ground, is_supply

CONVENTIONS = Path(__file__).resolve().parent / "studio" / "knowledge" / "learned_conventions.json"   # the source
RATES = Path(__file__).resolve().parent / "label_rates.json"     # the engine's frozen copy of its label tables

DEFAULT_RATE = 0.2
DEFAULT_SPAN = 4
DEFAULT = {"rate": DEFAULT_RATE, "span": DEFAULT_SPAN}
MIN_N = 5                       # dev cases a conventions rate needs before the policy trusts it
OFF = "none"

# the plan key's schema (n2s.studio.tools MODEL_PLAN_SCHEMA / PLAN_SCHEMA; a string must be "none", which
# tools.plan_problems checks: the studio's schema subset has no oneOf)
SCHEMA = {"type": ["object", "string"],
          "description": "long multi-pin nets drawn with labels after placement: {rate, span} (a net is labelled when "
                         "official drawings label nets of its class and fan-out at >= rate and its devices span >= "
                         "span slots, rows + columns; default {rate: 0.2, span: 4}) or \"none\". Without this key the "
                         "policy is on only when the plan has no label_nets; given, it adds to label_nets. Never "
                         "labels rails, wire_nets, port_side nets or supply-like ports (a declared port that only feeds "
                         "transistors from above, e.g. a regulator's VIN: see rails)",
          "properties": {"rate": {"type": "number", "minimum": 0, "maximum": 1},
                         "span": {"type": "integer", "minimum": 0}},
          "additionalProperties": False}



def params(plan: dict | None) -> tuple[dict | None, str]:
    """(thresholds or None, mode) of a plan: mode 'default' (key absent, no label_nets), 'plan_labels' (key absent,
    the plan has label_nets: off), 'explicit' ({rate, span}), 'none' (off). A malformed value - also an object with an
    unknown or invalid entry (valid) - counts as absent (draft.sanitize_plan drops it; tools.plan_problems rejects it);
    an empty object is the policy with its default thresholds."""
    p = plan or {}
    v = p.get("label_policy")
    if isinstance(v, str) and v.strip().lower() == OFF:
        return None, "none"
    if isinstance(v, dict) and not valid(v):      # an unknown or invalid entry: a malformed value (review fix)
        v = None
    if isinstance(v, dict):
        out = dict(DEFAULT)
        r, s = v.get("rate"), v.get("span")
        if isinstance(r, (int, float)) and not isinstance(r, bool):
            out["rate"] = float(r)
        if isinstance(s, (int, float)) and not isinstance(s, bool):
            out["span"] = int(s)
        return out, "explicit"
    if "label_nets" in p:
        return None, "plan_labels"
    return dict(DEFAULT), "default"


def valid(v: dict) -> bool:
    """A label_policy object whose every entry is valid: rate a number in [0, 1], span a whole number >= 0 (SCHEMA)."""
    for k, x in v.items():
        num = isinstance(x, (int, float)) and not isinstance(x, bool)
        if not ((k == "rate" and num and 0 <= x <= 1) or (k == "span" and num and x >= 0 and float(x) == int(x))):
            return False
    return True


def net_pins(c: Circuit) -> dict:
    """net -> [(device, role)] without MOS bulks (as scripts/r7/learn_conventions.net_pins)."""
    out: dict = defaultdict(list)
    for d in c.devices:
        for r, n in d.pins.items():
            if n and not (d.kind in ("nmos", "pmos") and r == "b"):
                out[n].append((d.name, r))
    return out


def supply_like(c: Circuit, net: str, pins=None) -> str | None:
    """Why `net` is supply-like (to be drawn as a supply, not as signal labels), or None: the rail detector of
    n2s.railpolicy (readability step s7, spec C6), which replaced step s3's short name list. `pins` is accepted for
    the callers of that list and not used."""
    from .railpolicy import supply_like as _rail_supply_like
    why = _rail_supply_like(c, net)
    return f"supply-like port ({why})" if why else None


def fanout_bucket(k: int) -> str:
    return "2" if k <= 2 else "3" if k == 3 else "4-5" if k <= 5 else "6+"


_CONV: dict = {}


def conventions(path=None) -> dict:
    """The label rates the policy reads ({"labels": {by_class_fanout, by_class}}): RATES, the engine's frozen copy
    (default), or another conventions file given as `path` (e.g. the studio's knowledge file); {} when absent; cached
    per file state."""
    p = Path(path or RATES)
    if not p.exists():
        return {}
    st = p.stat()
    key = (str(p), st.st_size, st.st_mtime_ns)
    if key not in _CONV:
        _CONV.clear()
        _CONV[key] = json.loads(p.read_text())
    return _CONV[key]


def rates_sha(conv: dict | None = None) -> str | None:
    """sha256[:16] of the label tables the policy reads (by_class_fanout and by_class; RATES by default): recorded in
    info["label_policy"]["rates"], so a drawing names the rates that drew it."""
    lab = ((conv if conv is not None else conventions()) or {}).get("labels") or {}
    if not lab:
        return None
    tabs = {k: lab.get(k) for k in ("by_class_fanout", "by_class")}
    return hashlib.sha256(json.dumps(tabs, sort_keys=True).encode()).hexdigest()[:16]


def label_rate(net: str, fanout: int, conv: dict) -> tuple[float | None, int, str]:
    """(rate, dev cases, key) of the official dev label rate of `net`'s class and fan-out (by class when the fan-out
    bucket is missing); rate None when there are fewer than MIN_N cases."""
    lab = (conv or {}).get("labels") or {}
    cls = net_class(net)
    key = f"{cls}|{fanout_bucket(fanout)}"
    r = (lab.get("by_class_fanout") or {}).get(key)
    if not r:
        key = cls
        r = (lab.get("by_class") or {}).get(cls)
    if not isinstance(r, dict) or r.get("rate") is None or (r.get("n") or 0) < MIN_N:
        return None, int((r or {}).get("n") or 0) if isinstance(r, dict) else 0, key
    return float(r["rate"]), int(r["n"]), key


def slot_span(pl, devs) -> int | None:
    rows = [pl.row[d] for d in devs if d in pl.row]
    cols = [pl.col[d] for d in devs if d in pl.col]
    if not rows or not cols:
        return None
    return int((max(cols) - min(cols)) + (max(rows) - min(rows)))


def policy_labels(c: Circuit, pl, plan: dict | None, thresholds: dict, labelled=(), conv: dict | None = None
                  ) -> tuple[set, dict]:
    """(nets, report): the nets the policy adds to the label set of placement `pl` (see the module doc), and a
    report {"nets": [...], "excluded": {net: why}} (nets that pass the rate and span tests but are kept as wires)."""
    if conv is None:
        conv = conventions()
    p = plan or {}
    rate_min, span_min = float(thresholds.get("rate", DEFAULT_RATE)), int(thresholds.get("span", DEFAULT_SPAN))
    wired = set(p.get("wire_nets") or [])
    sided = set(p.get("port_side") or {})
    labelled = set(labelled)
    pins = net_pins(c)
    out, excluded = set(), {}
    for net in sorted(pins):
        lst = pins[net]
        if is_ground(net) or is_supply(net):
            continue
        devs = sorted({d for d, _ in lst})
        if len(devs) < 2:
            continue
        rate, _n, _key = label_rate(net, len(lst), conv)
        if rate is None or rate < rate_min:
            continue
        sp = slot_span(pl, devs)
        if sp is None or sp < span_min:
            continue
        if net in labelled:
            continue
        why = ("in the plan's wire_nets" if net in wired else "the plan gives it a port side" if net in sided
               else supply_like(c, net, lst))
        if why:
            excluded[net] = why
            continue
        out.add(net)
    return out, {"nets": sorted(out), "excluded": excluded}
