"""Reference-free arrangement checks of a drawing (LLM_SPEC R2 / R3): conventions a drawing departs from, judged on
the drawing and its circuit only (never an official drawing).

sym_neighbours(drawing, circuit)  (R2) same-kind transistors that stand side by side in one row and are related by
    what they share are drawn as mirror images, facing by that relation:
      shared gate (control) net, with or without a shared channel net (a mirror, two devices on one bias line), or a
      cross-coupled pair (each gate on the other's drain)                       -> gates face each other ('inward');
      a shared non-rail source / drain (emitter / collector) net and no shared gate (a differential pair, two devices
      on one output node)                                                        -> gates face outward ('outward');
      only a rail shared, or nothing                                             -> no rule (official drawings face
      such pairs either way; LLM_SPEC R2: outward 39%).
    Returns the pairs whose drawn gate sides break the rule, each with the suggested flip (the devices whose gate side
    changes and the gate side each gets). The rates behind the rule are learned dev-wide by
    scripts/r7/learn_conventions.py (rates sym_inward@shared_gate, sym_outward@shared_channel, ...; the hold-out
    families excluded) and quoted in house rule H3.7.

Used (a) by n2s.studio.drivers as the mechanical post-pass B' (candidate B's pinned plan with the gate side set per
flagged pair: mirror_plan), (b) later as a look -> fix finding (finding_text gives the message).

Neighbours (as the evidence was measured, LLM_SPEC R2 / LLM_LENSES structures 2): the device pitch is the median
nearest-neighbour distance of all device centres (n2s.fidelity.pitch); per transistor kind the devices are clustered
into rows by centre y (single linkage, tie 0.35 pitch, as DF-X); within a row, consecutive devices of that kind (by x,
more than 0.35 pitch apart) are neighbours. A transistor drawn sideways (channel horizontal) has no gate side and is
left out, as the pinned plan leaves its orientation to the engine.

Conflicts: a device in two neighbour pairs gets one gate side. Pairs the drawing already satisfies fix their devices'
sides first; then the breaking pairs are taken in rule order (shared gate and channel, cross-coupled, shared channel,
shared gate only; then rows top to bottom, left to right), each only when its wanted sides agree with every side
fixed so far (otherwise it is reported in `conflicts` of sym_report, never flipped).
"""
from __future__ import annotations

import copy

from ..drawing import Drawing, orientation_descriptor
from ..netlist import is_ground, is_supply

TIE = 0.35
TRANSISTORS = ("nmos", "pmos", "npn", "pnp")
CTRL = {"nmos": "g", "pmos": "g", "npn": "b", "pnp": "b"}
CHANNEL = {"nmos": ("d", "s"), "pmos": ("d", "s"), "npn": ("c", "e"), "pnp": ("c", "e")}
# relation -> the facing the rule asks for (None: no rule); rule order = the order breaking pairs are resolved in
RULE = {"gate+channel": "inward", "cross_coupled": "inward", "channel": "outward", "gate": "inward",
        "series": None, "rail": None, "none": None}
RULE_ORDER = ("gate+channel", "cross_coupled", "channel", "gate")
# the learned-conventions rate (scripts/r7/learn_conventions.py) behind each rule relation: (key, facing it counts)
RATE_KEY = {"gate+channel": "sym_inward@gate_channel", "gate": "sym_inward@gate_only",
            "cross_coupled": "sym_inward@cross_coupled", "channel": "sym_outward@shared_channel"}


def _rails(dr: Drawing) -> set:
    """Nets named as supply / ground, plus nets the drawing marks with a power or ground symbol."""
    nets = {p.net for d in dr.devices.values() for p in d.pins.values() if p.net}
    rs = {n for n in nets if is_ground(n) or is_supply(n)}
    rs |= {lab.net for lab in dr.labels if lab.net and lab.kind in ("power", "ground")}
    return rs


def sideways(dev) -> bool:
    """A transistor drawn rotated by 90 degrees (its channel pins differ more in x than in y)."""
    hi, lo = CHANNEL[dev.kind]
    a, b = dev.pins.get(hi), dev.pins.get(lo)
    return a is not None and b is not None and abs(a.y - b.y) < abs(a.x - b.x)


def gate_side(dev) -> str | None:
    """'L' / 'R': the side of the transistor's control pin (None: sideways or no control pin)."""
    if dev.kind not in CTRL or sideways(dev) or CTRL[dev.kind] not in dev.pins:
        return None
    g = orientation_descriptor(dev).get("gate")
    return g if g in ("L", "R") else None


def _nets(dev, cdev) -> tuple:
    """(control net, channel nets as {role: net}) from the circuit's device when given, else the drawn pins."""
    k = dev.kind
    if cdev is not None:
        pins = dict(cdev.pins)
    else:
        pins = {r: p.net for r, p in dev.pins.items()}
    hi, lo = CHANNEL[k]
    return pins.get(CTRL[k]), {"hi": pins.get(hi), "lo": pins.get(lo)}


def relation(da, db, ca=None, cb=None, rails: set = frozenset()) -> tuple[str, dict]:
    """(relation, shared nets) of two same-kind transistors (drawn devices da, db; circuit devices ca, cb or None):
    'gate+channel' | 'gate' (a shared control net that is not a rail, with / without a shared channel net of any kind),
    'cross_coupled' (each control net is the other's drain / collector), 'channel' (a shared non-rail net on the same
    channel role: source-source or drain-drain), 'series' (a non-rail net joining one's drain to the other's source
    only), 'rail' (only rail nets shared on the channel), 'none'."""
    ga, cha = _nets(da, ca)
    gb, chb = _nets(db, cb)

    def rail(n):
        return bool(n) and (n in rails or is_ground(n) or is_supply(n))

    nets_a = {n for n in cha.values() if n}
    nets_b = {n for n in chb.values() if n}
    shared_ch = nets_a & nets_b
    sh = {"gate": None, "channel": sorted(shared_ch)}
    if ga and ga == gb and not rail(ga):
        sh["gate"] = ga
        return ("gate+channel" if shared_ch else "gate"), sh
    if ga and gb and ga != gb and ga == chb["hi"] and gb == cha["hi"]:
        sh["cross"] = [ga, gb]
        return "cross_coupled", sh
    same_role = {cha[r] for r in ("hi", "lo") if cha[r] and cha[r] == chb[r] and not rail(cha[r])}
    if same_role:
        sh["channel"] = sorted(same_role)
        return "channel", sh
    if any(not rail(n) for n in shared_ch):
        return "series", sh
    if shared_ch:
        return "rail", sh
    return "none", sh


def style(gl: str | None, gr: str | None) -> str | None:
    """Facing of a left / right pair from their gate sides: 'inward' (R, L), 'outward' (L, R), 'same', or None."""
    if gl not in ("L", "R") or gr not in ("L", "R"):
        return None
    return "inward" if (gl, gr) == ("R", "L") else "outward" if (gl, gr) == ("L", "R") else "same"


def neighbour_pairs(dr: Drawing, circuit=None) -> list[dict]:
    """Every pair of same-kind transistors that are neighbours in one row (module doc), left device first:
    {a, b, kind, row (the overall row cluster of the drawing, 0 = top), relation, shared, gates (drawn sides of a, b),
    drawn (style), want (the rule's facing or None), dx (centre distance in device pitches)}."""
    from ..fidelity import cluster_ranks, pitch

    cdev = {d.name: d for d in (circuit.devices if circuit is not None else [])}
    devs = {n: d for n, d in dr.devices.items() if circuit is None or n in cdev}
    cen = {n: d.center() for n, d in devs.items()}
    if len(cen) < 2:
        return []
    p = pitch(cen)
    allrows = cluster_ranks({n: y / p for n, (x, y) in cen.items()}, TIE)
    rails = _rails(dr)
    out = []
    for kind in TRANSISTORS:
        names = [n for n, d in devs.items() if d.kind == kind and (n not in cdev or cdev[n].kind == kind)]
        names = [n for n in names if not sideways(devs[n])]
        rows = cluster_ranks({n: cen[n][1] / p for n in names}, TIE)
        byrow: dict = {}
        for n in names:
            byrow.setdefault(rows[n], []).append(n)
        for _r, ns in sorted(byrow.items()):
            ns.sort(key=lambda n: (cen[n][0], n))
            for a, b in zip(ns, ns[1:]):
                dx = cen[b][0] - cen[a][0]
                if dx <= TIE * p:
                    continue
                rel, sh = relation(devs[a], devs[b], cdev.get(a), cdev.get(b), rails)
                ga, gb = gate_side(devs[a]), gate_side(devs[b])
                out.append({"a": a, "b": b, "kind": kind, "row": int(min(allrows[a], allrows[b])), "relation": rel,
                            "shared": sh, "gates": [ga, gb], "drawn": style(ga, gb), "want": RULE[rel],
                            "dx": round(dx / p, 3)})
    out.sort(key=lambda e: (e["row"], cen[e["a"]][0], e["a"], e["b"]))
    return out


def _sides(want: str) -> tuple:
    return ("R", "L") if want == "inward" else ("L", "R")


def sym_report(dr: Drawing, circuit=None, relations=RULE_ORDER) -> dict:
    """{'pairs': every neighbour pair (neighbour_pairs), 'findings': the breaking pairs that can be fixed (each with
    'flip': [devices whose gate side changes] and 'orient': {device: gate side}), 'conflicts': breaking pairs whose
    wanted sides contradict a side fixed by another pair, 'orient': {device: gate side} over every finding}.
    `relations`: the rule relations applied (default all of RULE_ORDER)."""
    pairs = neighbour_pairs(dr, circuit)
    fixed: dict = {}
    rank = {r: i for i, r in enumerate(RULE_ORDER)}
    ruled = [e for e in pairs if e["want"] and e["relation"] in relations and e["drawn"] is not None]
    for e in ruled:                                  # pairs drawn as the rule asks fix their sides first
        if e["drawn"] == e["want"]:
            for n, s in zip((e["a"], e["b"]), e["gates"]):
                fixed.setdefault(n, s)
    findings, conflicts = [], []
    for e in sorted((e for e in ruled if e["drawn"] != e["want"]), key=lambda e: rank[e["relation"]]):
        want = dict(zip((e["a"], e["b"]), _sides(e["want"])))
        clash = {n: fixed[n] for n, s in want.items() if n in fixed and fixed[n] != s}
        if clash:
            conflicts.append({**e, "clash": clash})
            continue
        f = {**e, "orient": want, "flip": [n for n, g in zip((e["a"], e["b"]), e["gates"]) if want[n] != g]}
        for n, s in want.items():
            fixed[n] = s
        findings.append(f)
    orient = {n: s for f in findings for n, s in f["orient"].items() if n in f["flip"]}
    return {"pairs": pairs, "findings": findings, "conflicts": conflicts, "orient": orient}


def sym_neighbours(dr: Drawing, circuit=None, relations=RULE_ORDER) -> list[dict]:
    """The neighbour pairs whose drawn gate sides break the mirror rule, each with the suggested flip (sym_report's
    findings: a, b, kind, row, relation, shared, gates, drawn, want, flip, orient)."""
    return sym_report(dr, circuit, relations)["findings"]


def mirror_plan(plan: dict, findings: list) -> tuple[dict, dict]:
    """(plan', applied): a copy of an engine plan (e.g. candidate B's pinned plan) with the gate side of every flipped
    device set as the findings ask (orient[dev]['gate']; flip_v kept, a new entry {'gate': side} when the plan had
    none). applied = {device: gate side} actually changed in the plan."""
    p = copy.deepcopy(plan or {})
    orient = p.setdefault("orient", {})
    applied = {}
    for f in findings:
        for n in f.get("flip") or []:
            s = f["orient"][n]
            o = orient.get(n)
            if isinstance(o, dict):
                if o.get("gate") != s:
                    o["gate"] = s
                    applied[n] = s
            else:
                orient[n] = {"gate": s}
                applied[n] = s
    return p, applied


_SAY = {"gate+channel": "share gate net {g} and {ch} net {c}", "gate": "share gate net {g}",
        "cross_coupled": "are cross-coupled (each gate on the other's {d})",
        "channel": "share {ch} net {c} (not a rail)"}
_WHAT = {"inward": "as mirror images with the gates facing each other",
         "outward": "as mirror images with the gates facing outward"}


def finding_text(f: dict, conv: dict | None = None) -> str:
    """The look -> fix message of one finding (LLM_SPEC R3 mirror_same_side), with the dev rate behind its rule when
    the learned conventions are given. Example: "M3 and M4 share gate net NB and source net VSS and stand side by side
    in row 2, both gates left; designers draw such a pair as mirror images with the gates facing each other (72% of
    dev cases): flip M4 (orient M4 gate R)." """
    bjt = f["kind"] in ("npn", "pnp")
    gname, chname, dname = ("base", "emitter/collector", "collector") if bjt else ("gate", "source/drain", "drain")
    sh = f.get("shared") or {}
    c = ", ".join(sh.get("channel") or []) or "-"
    rel = _SAY[f["relation"]].format(g=sh.get("gate"), ch=chname, c=c, d=dname).replace("gate", gname)
    ga, gb = f["gates"]
    if f["drawn"] == "same":
        drawn = f"both {gname}s {'left' if ga == 'L' else 'right'}"
    else:
        drawn = f"{gname}s facing {'each other' if f['drawn'] == 'inward' else 'outward'}"
    rate = ""
    if conv:
        key = RATE_KEY.get(f["relation"])
        r = ((conv.get("rates") or {}).get(key) or {}) if key else {}
        if r.get("rate") is not None:
            rate = f" ({100 * r['rate']:.0f}% of {r.get('n')} dev cases)"
    what = _WHAT[f["want"]].replace("gate", gname)
    fl = " and ".join(f["flip"])
    ops = ", ".join(f"orient {n} gate {f['orient'][n]}" for n in f["flip"])
    return (f"{f['a']} and {f['b']} {rel} and stand side by side in row {f['row']}, {drawn}; designers draw such a "
            f"pair {what}{rate}: flip {fl} ({ops}).")
