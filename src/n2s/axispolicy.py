"""Two-terminal axis and direction when the plan is silent (readability round 7, step s8; spec C7).

Without a plan's `axis` / `first` for a resistor, capacitor, inductor or diode, the soft placer stands the part
vertically only when `place._net_levels` gives its two nets different levels, and those levels come from channel
devices, diodes and sources only. Parts on nets reached through resistor / inductor chains were therefore drawn
horizontally wherever they sat (most series parts in a branch), and a reverse-biased zener from a supply-like port
put that port BELOW the nets it feeds (i2n-1347: D2's anode n11 above VIN, so R13 / R17 / R9 stood upside down).

When the policy applies, `place` does three things for the parts the plan does not name:
  levels   the nets reached through R / L chains get levels by harmonic interpolation between the levelled nets
           (channel levels, supplies at the top, grounds at the bottom); a passive whose two nets then have different
           levels stands vertically, the higher net on top. A diode whose cathode sits on a supply-like port
           (n2s.railpolicy's detector) is drawn cathode up, as on a named supply, and is no level edge. The row
           count follows the new vertical parts. (lens P3)
  bridge   after that first placement, every non-rail R / C / L / diode the plan does not name is horizontal only
           when it bridges two columns at its own row (the nearest pin of each of its nets within a quarter row of
           its pin line, on opposite sides); otherwise it stands vertically, the net whose nearest pin is higher on
           top. Then placement is solved again with those axes, exactly as for a plan's `axis` / `first`
           (n2s.place.two_terminal_plan_pose). (lens P2, "bridge2") The second placement is kept only when its slot
           grid (rows x columns) is no larger than the first's; otherwise the first placement stays (the record says
           kept_first): a re-solve that spreads the circuit over more slots made the drawings larger (step s8 gate).
  size     only for circuits with at least `min_devices` devices (default 11: more than 10). In simple circuits the
           round-2 rule already matches 97% of the official axes; the bridge rule dropped that to 74% there.
Rail-connected parts keep the engine's rule (vertical, supply up / ground down: 94% official). Parts the plan names
in `axis`, `first` or (diodes) `orient` keep the plan's decision. Pinned plans (plan["pin"]) are never touched.
Every drawing is still verified by the engine ladder; this only changes placement and symbols.

Plan key `axis_policy` (n2s.studio.tools MODEL_PLAN_SCHEMA):
  absent                               off (DEFAULT_ON False: the spec's default - the policy for every plan without
                                       the key - failed the step's gate on area); with DEFAULT_ON, the default
                                       {min_devices 11, levels true, bridge true}
  {"min_devices": n, "levels": b, "bridge": b}   the policy with these settings (missing ones default)
  "none"                               off: the round-2 rule for every part the plan does not name
"""
from __future__ import annotations

import math

from .netlist import Circuit, is_ground, is_supply

DEFAULT_MIN_DEVICES = 11
DEFAULT = {"min_devices": DEFAULT_MIN_DEVICES, "levels": True, "bridge": True}
OFF = "none"
# whether a plan WITHOUT the key gets the policy (the spec's default). A plan with an object always gets it, "none"
# never. Off: the spec's default failed the step-s8 probe gate (rules area per device +5.2% in the medium tier,
# limit 3%; refine-logs/round7/READABILITY.md, step s8)
DEFAULT_ON = False
BRIDGE_KINDS = ("res", "cap", "ind", "diode")     # parts the bridge rule decides (kinds with a horizontal symbol)
LEVEL_KINDS = ("res", "ind")                      # the R / L chains levels are interpolated along (DC paths)

# the plan key's schema (n2s.studio.tools MODEL_PLAN_SCHEMA / PLAN_SCHEMA; a string must be "none", which
# tools.plan_problems checks: the studio's schema subset has no oneOf)
SCHEMA = {"type": ["object", "string"],
          "description": "two-terminal parts (R, C, L, diodes) the plan gives no axis / first: {min_devices, levels, "
                         "bridge} turns the policy on (missing settings: 11, true, true): in circuits of at least "
                         "min_devices devices, nets reached through resistor / inductor chains get a level between "
                         "the levelled nets around them (levels: the part stands vertically, the higher net on top; a "
                         "diode with its cathode on a supply-like port is drawn cathode up), and after placement a "
                         "part not on a rail lies horizontally only where it bridges two columns at its own row, else "
                         "it stands vertically with the net that attaches higher on top (bridge). \"none\" or no key: "
                         "off. Parts named in axis / first are never changed",
          "properties": {"min_devices": {"type": "integer", "minimum": 0},
                         "levels": {"type": "boolean"},
                         "bridge": {"type": "boolean"}},
          "additionalProperties": False}

# the slot geometry the bridge rule reads pin positions from (realize's rung-0 pitch and the house symbols)
PX, PY = 160, 140
ROW_TOL = 35                                      # px: "at its own row" (a quarter of the row pitch)


def params(plan: dict | None) -> tuple[dict | None, str]:
    """(settings or None, mode) of a plan: 'default' (key absent, DEFAULT_ON: the default settings), 'off' (key
    absent, DEFAULT_ON False), 'explicit' (an object; missing settings default), 'none' (off), 'pinned' (a pinned
    plan: off). A malformed value - also an object with an unknown or invalid entry - counts as absent
    (draft.sanitize_plan drops it; tools.plan_problems rejects it); an empty object is the policy with its defaults."""
    p = plan or {}
    if p.get("pin"):
        return None, "pinned"
    v = p.get("axis_policy")
    if isinstance(v, str) and v.strip().lower() == OFF:
        return None, "none"
    if isinstance(v, dict):
        if sanitize(v)[1]:                 # an unknown or invalid entry: a malformed value (as absent; review fix)
            return (None, "off") if not DEFAULT_ON else (dict(DEFAULT), "default")
        out = dict(DEFAULT)
        m = v.get("min_devices")
        if isinstance(m, (int, float)) and not isinstance(m, bool) and math.isfinite(m):
            out["min_devices"] = max(0, int(m))
        for k in ("levels", "bridge"):
            if isinstance(v.get(k), bool):
                out[k] = v[k]
        return out, "explicit"
    if not DEFAULT_ON:
        return None, "off"
    return dict(DEFAULT), "default"


def sanitize(v):
    """(kept value or None, [problems]) for draft.sanitize_plan: "none" in any case is kept as "none"; a min_devices
    that is not a whole number >= 0, a levels / bridge that is not a boolean, and unknown entries are dropped and
    reported; an object none of whose entries is kept is dropped whole (an empty object would turn the policy on;
    an empty object given as such is kept); any other value is dropped whole."""
    if isinstance(v, str):
        if v.strip().lower() == OFF:
            return OFF, []
        return None, [f"axis_policy {v!r}: a string must be \"none\""]
    if not isinstance(v, dict):
        return None, [f"axis_policy {v!r}: not an object or \"none\""]
    keep, probs = {}, []
    for k, x in v.items():
        if k == "min_devices":
            if isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and x >= 0 \
                    and float(x).is_integer():
                keep[k] = int(x)
            else:
                probs.append(f"axis_policy.min_devices {x!r}: not a whole number >= 0")
        elif k in ("levels", "bridge"):
            if isinstance(x, bool):
                keep[k] = x
            else:
                probs.append(f"axis_policy.{k} {x!r}: not a boolean")
        else:
            probs.append(f"axis_policy.{k}: unknown entry")
    if v and not keep:                     # every entry dropped: the value is malformed, not "on with defaults"
        return None, probs
    return keep, probs


def named_parts(plan: dict | None) -> set:
    """Devices whose two-terminal axis or direction the plan decides: keys of `axis` and `first`, and `orient`
    entries with flip_v (a diode's direction)."""
    p = plan or {}
    out = set()
    for k in ("axis", "first"):
        v = p.get(k)
        if isinstance(v, dict):
            out |= set(v)
    o = p.get("orient")
    if isinstance(o, dict):
        out |= {d for d, e in o.items() if isinstance(e, dict) and e.get("flip_v") is not None}
    return out


def silent_parts(c: Circuit, plan: dict | None) -> list:
    """The R / C / L / diodes of `c` (two distinct pins) the plan does not name (named_parts), in deck order."""
    named = named_parts(plan)
    out = []
    for d in c.devices:
        if d.kind not in BRIDGE_KINDS or d.name in named or len(d.pins) != 2:
            continue
        if len(set(d.pins.values())) != 2:
            continue
        out.append(d.name)
    return out


def context(c: Circuit, plan: dict | None) -> dict | None:
    """What `place` needs when the policy applies to this circuit and plan, else None:
    {"settings", "mode", "parts" (silent parts), "supply_like" (detector's supplies that are not rails already)}."""
    pol, mode = params(plan)
    if pol is None or len(c.devices) < pol["min_devices"]:
        return None
    parts = silent_parts(c, plan)
    if not parts:
        return None
    from .railpolicy import detect
    sup, _rep = detect(c)
    return {"settings": pol, "mode": mode, "parts": parts,
            "supply_like": sorted(n for n in sup if not is_supply(n) and not is_ground(n))}


def rail(n) -> bool:
    return is_supply(n) or is_ground(n)


# ----------------------------------------------------------------------------- levels through R / L chains
def interpolated_levels(c: Circuit, lvl: dict, supply_like=(), oriented=()) -> dict:
    """Levels of the nets reached through resistor / inductor chains, by harmonic interpolation between levelled nets:
    supplies and supply-like ports at 0, grounds below the deepest level, the other nets of `lvl`
    (place._net_levels over the `oriented` channel edges) at their own level. Free are the nets `lvl` does not level
    and the ROOTS of the channel graph on an R / L edge (a net with no channel edge into it sits at level 0, the
    supply's level, only because nothing in the channel graph feeds it: a PNP emitter or a diode-connected collector
    fed through a resistor); a root also hangs on its channel successors. Each free net takes the mean of its R / L
    neighbours (and a root of its successors too): a linear system per connected group; a group with no levelled
    neighbour gets none. Returns {net: level} for the free nets only."""
    sl = set(supply_like)
    finite = [v for k, v in lvl.items() if not is_ground(k)]
    deep = max(finite, default=0) + 1
    has_pred, succ = set(), {}
    for up, lo in oriented:
        if up != lo:
            has_pred.add(lo)
            succ.setdefault(up, []).append(lo)

    edges = []
    for d in c.devices:
        if d.kind in LEVEL_KINDS and "p" in d.pins and "n" in d.pins and d.pins["p"] != d.pins["n"]:
            edges.append((d.pins["p"], d.pins["n"]))
    on_rl = {n for e in edges for n in e}
    roots = {n for n in lvl if n in on_rl and n not in has_pred and n in succ and not (is_supply(n) or is_ground(n))
             and n not in sl}

    def known(n):
        if is_supply(n) or n in sl:
            return 0.0
        if is_ground(n):
            return float(deep)
        if n in roots:
            return None
        v = lvl.get(n)
        return None if v is None else float(v)

    unk = sorted({n for e in edges for n in e if known(n) is None})
    if not unk:
        return {}
    adj: dict = {n: [] for n in unk}
    for a, b in edges:
        if a in adj:
            adj[a].append(b)
        if b in adj:
            adj[b].append(a)
    for n in unk:                       # a root hangs on its channel successors
        if n in roots:
            adj[n].extend(succ.get(n, []))
    # groups of unknown nets joined by R / L edges; solve each group that touches a known net
    out = {}
    seen = set()
    for n0 in unk:
        if n0 in seen:
            continue
        grp, stack = [], [n0]
        seen.add(n0)
        while stack:
            n = stack.pop()
            grp.append(n)
            for m in adj[n]:
                if m in adj and m not in seen:
                    seen.add(m)
                    stack.append(m)
        if not any(known(m) is not None for n in grp for m in adj[n]):
            continue
        grp.sort()
        idx = {n: i for i, n in enumerate(grp)}
        k = len(grp)
        A = [[0.0] * k for _ in range(k)]
        b = [0.0] * k
        for n in grp:
            i = idx[n]
            for m in adj[n]:
                A[i][i] += 1.0
                if m in idx:
                    A[i][idx[m]] -= 1.0
                else:
                    b[i] += known(m)
        x = _solve(A, b)
        if x is None:
            continue
        for n in grp:
            out[n] = x[idx[n]]
    return out


def _solve(A, b):
    """Gaussian elimination with partial pivoting (small dense systems; None when singular)."""
    k = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for col in range(k):
        piv = max(range(col, k), key=lambda r: abs(M[r][col]))
        if abs(M[piv][col]) < 1e-12:
            return None
        M[col], M[piv] = M[piv], M[col]
        for r in range(k):
            if r != col and M[r][col] != 0.0:
                f = M[r][col] / M[col][col]
                for cc in range(col, k + 1):
                    M[r][cc] -= f * M[col][cc]
    return [M[i][k] / M[i][i] for i in range(k)]


# ----------------------------------------------------------------------------- the bridge rule after placement
def approx_pins(c: Circuit, pl) -> dict:
    """{dev: {role: (x, y)}} of every device as realize draws it at the first pitch (house symbols): transistors with
    their channel at the slot centre (upper terminal on top, the control pin on the gate side), two-terminal parts
    vertical (top / bottom) or horizontal (left / right at mid height), other parts at their centre."""
    out = {}
    for d in c.devices:
        inf = pl.info[d.name]
        xc, top = pl.col[d.name] * PX, pl.row[d.name] * PY
        k = d.kind
        pins = {}
        if k in ("nmos", "pmos", "npn", "pnp", "njfet", "pjfet"):
            ctrl = "g" if "g" in d.pins else "b"
            pins[ctrl] = (xc + 40 if pl.flipH.get(d.name) else xc - 40, top + 30)
            for r in d.pins:
                if r == ctrl:
                    continue
                if inf.upper is not None and d.pins[r] == inf.upper:
                    pins.setdefault(r, (xc, top))
                elif r == "b":
                    pins[r] = (xc, top + 30)
                else:
                    pins.setdefault(r, (xc, top + 60))
        elif len(d.pins) == 2 and k in ("res", "cap", "ind", "diode", "vsrc", "isrc", "cccs", "ccvs"):
            r0, r1 = list(d.pins)
            if inf.vertical:
                up = inf.upper if inf.upper is not None else d.pins[r0]
                on_top = d.pins[r0] == up
                pins[r0] = (xc, top) if on_top else (xc, top + 60)
                pins[r1] = (xc, top + 60) if on_top else (xc, top)
            else:
                pins[r0], pins[r1] = (xc - 30, top + 30), (xc + 30, top + 30)
        else:
            for r in d.pins:
                pins[r] = (xc, top + 30)
        out[d.name] = pins
    return out


def bridge_decisions(c: Circuit, pl, parts) -> dict:
    """{dev: ("V", net on top) | ("H", None)} for the non-rail parts in `parts` after placement `pl` (module doc).
    A part none of whose nets has another pin is left out. Two passes: the second reads the pins with the first
    pass's axes (as the measured rule did)."""
    import copy
    by = {d.name: d for d in c.devices}
    infos = {n: copy.copy(i) for n, i in pl.info.items()}
    view = _View(pl, infos)
    dec: dict = {}
    for _ in range(2):
        pins = approx_pins(c, view)
        for name in parts:
            d = by[name]
            r1, r2 = ("a", "k") if d.kind == "diode" else ("p", "n")
            if r1 not in d.pins or r2 not in d.pins:
                continue
            a, b = d.pins[r1], d.pins[r2]
            if rail(a) or rail(b):
                continue
            xc, yc = pl.col[name] * PX, pl.row[name] * PY + 30
            near = []
            for n in (a, b):
                cands = [(math.hypot(x - xc, y - yc), x, y) for o in c.devices if o.name != name
                         for r, (x, y) in pins[o.name].items() if o.pins.get(r) == n]
                near.append(min(cands) if cands else None)
            if near[0] is None and near[1] is None:
                continue
            if near[0] is None or near[1] is None:
                k_ = near[0] or near[1]
                dx, dy = k_[1] - xc, k_[2] - yc
                if abs(dy) > abs(dx) or abs(dy) > ROW_TOL:
                    n_known = a if near[0] else b
                    other = b if n_known == a else a
                    dec[name] = ("V", n_known if dy < 0 else other)
                else:
                    dec[name] = ("H", None)
                continue
            (_, xa, ya), (_, xb, yb) = near
            if abs(ya - yc) <= ROW_TOL and abs(yb - yc) <= ROW_TOL and (xa - xc) * (xb - xc) < 0:
                dec[name] = ("H", None)
            else:
                dec[name] = ("V", a if ya <= yb else b)
        for name, (ax, top) in dec.items():
            d = by[name]
            r1, r2 = ("a", "k") if d.kind == "diode" else ("p", "n")
            a, b = d.pins[r1], d.pins[r2]
            inf = infos[name]
            if ax == "V":
                inf.upper, inf.lower, inf.vertical = top, (b if top == a else a), True
            else:
                inf.upper, inf.lower, inf.vertical = None, None, False
    return dec


class _View:
    """A placement seen with other DevInfos (bridge_decisions' passes); the slots and flips are the placement's."""

    def __init__(self, pl, infos):
        self.row, self.col, self.flipH, self.info = pl.row, pl.col, pl.flipH, infos


def pose_plan(c: Circuit, plan: dict | None, dec: dict) -> dict:
    """`plan` with the bridge decisions added as `axis` / `first` (vertical parts: the role of the net on top;
    horizontal parts: no `first`, so realize puts the part's first pin toward its connections as before)."""
    p = dict(plan or {})
    axis = dict(p.get("axis") or {}) if isinstance(p.get("axis"), dict) else {}
    first = dict(p.get("first") or {}) if isinstance(p.get("first"), dict) else {}
    by = {d.name: d for d in c.devices}
    for name, (ax, top) in dec.items():
        axis[name] = ax
        if ax == "V":
            d = by[name]
            r1, r2 = ("a", "k") if d.kind == "diode" else ("p", "n")
            first[name] = r1 if d.pins[r1] == top else r2
    p["axis"], p["first"] = axis, first
    return p


def describe(dec: dict) -> dict:
    """{dev: "H" | "V:<net on top>"} for the record."""
    return {n: ("H" if ax == "H" else f"V:{top}") for n, (ax, top) in sorted(dec.items())}
