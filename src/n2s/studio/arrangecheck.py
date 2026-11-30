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
flagged pair: mirror_plan), (b) as the mirror_same_side finding of R3 (finding_text gives the message).

findings(drawing, circuit, prior / pred, conv, mode)  (R3) every reference-free arrangement finding with an id, its
    devices, a box, a message and suggested operations:
      label_only_device  devices that share a non-rail net with another device but reach every other device only
                         through net labels (label_only; official dev drawings: more than half in 1 of 2391, the
                         label-only grids 100%); more than LABEL_ONLY_MUST_FIX (0.5) is a must-fix: the draft repair
                         round of both drafting arms (repair_finding; llm_direct7.LABEL_ONLY_REPAIR) and a selection
                         penalty, never a gate failure;
      mirror_same_side   sym_report's findings (R2);
      prior_conflict     relations the hold-out prior predicts with p >= 0.85 that the drawing breaks (left / right
                         read mirror-free), worded as checks with the prior's rationale;
      strip              the drawing's aspect above the dev official p90 of its size class (learned_conventions
                         aspect@<class>, hold-out families excluded).
    The suggested operations follow what can act on the version (plan_mode): a pinned plan takes orient and place
    (it refuses soft relations), an engine plan orient and relate, a draft the editor's flip and move. findings_text
    is the look -> fix request's '# Arrangement checks' section; arrangement_term / label_only_term are the
    selection score's terms (n2s.studio.drivers.score_version).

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
from collections import Counter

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
    """Facing of a left / right pair from their gate sides: 'inward' (R, L), 'outward' (L, R), 'same_L', 'same_R', or None."""
    if gl not in ("L", "R") or gr not in ("L", "R"):
        return None
    if (gl, gr) == ("R", "L"):
        return "inward"
    if (gl, gr) == ("L", "R"):
        return "outward"
    return "same_L" if gl == "L" else "same_R"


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
            by_gate_row: dict[str, list[str]] = {}
            for n in ns:
                gn, _ = _nets(devs[n], cdev.get(n))
                if gn and gn not in rails and not (is_ground(gn) or is_supply(gn)):
                    by_gate_row.setdefault(gn, []).append(n)
            for a, b in zip(ns, ns[1:]):
                dx = cen[b][0] - cen[a][0]
                if dx <= TIE * p:
                    continue
                rel, sh = relation(devs[a], devs[b], cdev.get(a), cdev.get(b), rails)
                ga, gb = gate_side(devs[a]), gate_side(devs[b])
                want_rule = RULE[rel]
                if rel in ("gate+channel", "gate") and sh.get("gate"):
                    ns_g = by_gate_row.get(sh["gate"], [])
                    if len(ns_g) >= 3:
                        diodes = [n for n in ns_g if _nets(devs[n], cdev.get(n))[1].get("hi") == sh["gate"]]
                        if len(diodes) == 1 and diodes[0] == ns_g[0]:
                            want_rule = "inward" if a == ns_g[0] else "same_L"
                        elif len(diodes) == 1 and diodes[0] == ns_g[-1]:
                            want_rule = "inward" if b == ns_g[-1] else "same_R"
                        else:
                            want_rule = None
                out.append({"a": a, "b": b, "kind": kind, "row": int(min(allrows[a], allrows[b])), "relation": rel,
                            "shared": sh, "gates": [ga, gb], "drawn": style(ga, gb), "want": want_rule,
                            "dx": round(dx / p, 3)})
    out.sort(key=lambda e: (e["row"], cen[e["a"]][0], e["a"], e["b"]))
    return out


def _sides(want: str) -> tuple:
    if want == "inward":
        return ("R", "L")
    if want == "same_L":
        return ("L", "L")
    if want == "same_R":
        return ("R", "R")
    return ("L", "R")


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
         "outward": "as mirror images with the gates facing outward",
         "same_L": "with follower gates facing the left diode reference",
         "same_R": "with follower gates facing the right diode reference"}


# review r7-llm: a facing is claimed only where its dev-wide rate is at least FACING_MIN_RATE (as brief2's
# R8_MIN_PRECISION). Below it (shared gate only 56%; one clock gate, two clocked switches, 29%) the finding asks for
# mirror images without a facing: on the flagged dev90 pairs the official faced gate-only pairs as the rule asks in 9 of
# 24 row pairs and clock-gated pairs in 0 of 10, and DF-X cannot tell the two facings apart (pair_recall is
# facing-free), so a facing claim there would be advice no measurement supports.
FACING_MIN_RATE = 0.70
MIRRORED_KEY = {"gate+channel": "sym_mirrored@gate_channel", "gate": "sym_mirrored@gate_only",
                "channel": "sym_mirrored@shared_channel"}


def rate_keys(f: dict) -> tuple:
    """(facing rate key, mirrored rate key) of a finding's relation in learned_conventions.json; a shared gate that is
    a clock net (n2s.studio.brief.is_clock) has its own pair of rates."""
    from .brief import is_clock

    if f["relation"] in ("gate+channel", "gate") and is_clock((f.get("shared") or {}).get("gate")):
        return "sym_inward@clock_gate", "sym_mirrored@clock_gate"
    return RATE_KEY.get(f["relation"]), MIRRORED_KEY.get(f["relation"])


def _rate(conv: dict | None, key: str | None) -> tuple:
    r = ((conv or {}).get("rates") or {}).get(key) or {} if key else {}
    return (r.get("rate"), r.get("n")) if r.get("rate") is not None else (None, None)


def weak_facing(f: dict, conv: dict | None) -> bool:
    """True when the dev rate of the facing the rule asks for this pair is known and below FACING_MIN_RATE."""
    fr, _n = _rate(conv, rate_keys(f)[0])
    return fr is not None and fr < FACING_MIN_RATE


def finding_text(f: dict, conv: dict | None = None, mode: str = "plan") -> str:
    """The look -> fix message of one finding (LLM_SPEC R3 mirror_same_side), with the dev rate behind its rule when
    the learned conventions are given. Example: "M3 and M4 share gate net NB and source net VSS and stand side by side
    in row 2, both gates left; designers draw such a pair as mirror images with the gates facing each other (72% of
    dev cases): flip M4 (orient M4 gate R)." Where the facing's dev rate is below FACING_MIN_RATE (weak_facing) the
    message claims no facing: a pair drawn on one side is asked to become mirror images by flipping either device,
    with the mirrored rate and the facing rate quoted; a pair already mirrored the other way is told the facing is
    optional."""
    bjt = f["kind"] in ("npn", "pnp")
    gname, chname, dname = ("base", "emitter/collector", "collector") if bjt else ("gate", "source/drain", "drain")
    sh = f.get("shared") or {}
    c = ", ".join(sh.get("channel") or []) or "-"
    rel = _SAY[f["relation"]].format(g=sh.get("gate"), ch=chname, c=c, d=dname).replace("gate", gname)
    if f["relation"] in ("gate+channel", "gate") and rate_keys(f)[0] == "sym_inward@clock_gate":
        rel += f" (a clock {gname})"
    ga, gb = f["gates"]
    if f["drawn"] == "same":
        drawn = f"both {gname}s {'left' if ga == 'L' else 'right'}"
    else:
        drawn = f"{gname}s facing {'each other' if f['drawn'] == 'inward' else 'outward'}"

    def ops_of(devs, sides):
        if mode == "draft":                  # a drawing plan ops cannot redraw (a draft): the editor's flip
            return ", ".join(f"editor op flip {n}" for n in devs)
        return ", ".join(f"orient {n} gate {sides[n]}" for n in devs)

    head = f"{f['a']} and {f['b']} {rel} and stand side by side in row {f['row']}, {drawn}"
    fl = " and ".join(f["flip"])
    if weak_facing(f, conv):
        fr, fn = _rate(conv, rate_keys(f)[0])
        mr, mn = _rate(conv, rate_keys(f)[1])
        mir = f" ({100 * mr:.0f}% of {mn} dev cases)" if mr is not None else ""
        facing = f"{gname}s facing each other in {100 * fr:.0f}% of {fn}"
        if f["drawn"] == "same":
            other = [n for n in (f["a"], f["b"]) if n not in f["flip"]]
            flip_side = {n: ("R" if g == "L" else "L") for n, g in zip((f["a"], f["b"]), f["gates"])}
            alt = f" or flip {other[0]} ({ops_of(other[:1], flip_side)})" if other else ""
            return (f"{head}; designers draw such a pair as mirror images{mir}, facing either way ({facing}): flip "
                    f"{fl} ({ops_of(f['flip'], f['orient'])}){alt}.")
        return (f"{head}: already mirror images; the facing of such a pair is not a strong convention ({facing} dev "
                f"cases), so change it only if the circuit reads better that way: flip {fl} "
                f"({ops_of(f['flip'], f['orient'])}).")
    rate = ""
    fr, fn = _rate(conv, rate_keys(f)[0])
    if fr is not None:
        rate = f" ({100 * fr:.0f}% of {fn} dev cases)"
    what = _WHAT[f["want"]].replace("gate", gname)
    return f"{head}; designers draw such a pair {what}{rate}: flip {fl} ({ops_of(f['flip'], f['orient'])})."


# ===================================================================================================== R3 findings
# LLM_SPEC R3: reference-free arrangement findings of a drawing (ids, devices, boxes, a suggested operation), for
# the look -> fix request, the draft repair (label_only_device > LABEL_ONLY_MUST_FIX) and the selection score.
LABEL_ONLY_MUST_FIX = 0.5            # share of wireable devices reached only through labels: above it, a must-fix
PRIOR_MIN_P = 0.85                   # prior_conflict: only relations the hold-out prior predicts with p >= 0.85
SIZE_CLASSES = ((10, "simple"), (25, "medium"))   # by device count, the benchmark's tiers; larger: complex
STRIP_KEY = "aspect@{cls}"           # learned_conventions distributions: dev official aspect per size class
LABEL_ONLY_KEY = "label_only_share"  # learned_conventions distributions: dev official label-only share
LABEL_ONLY_RATE = "label_only_over_half"   # learned_conventions rates: dev official drawings above the must-fix
CODES = ("label_only_device", "mirror_same_side", "prior_conflict", "strip")
MODES = ("pinned", "engine", "draft")  # what the suggested ops address: a pinned plan, an engine plan, a drawing
XOPS = ("left_of", "same_col", "right_of")
YOPS = ("above", "same_row", "below")
_PHRASE = {"left_of": "left of", "right_of": "right of", "same_col": "in one column with", "above": "above",
           "below": "below", "same_row": "in one row with"}


def size_class(n: int) -> str:
    """'simple' (<= 10 devices) | 'medium' (11-25) | 'complex' (26 or more): the benchmark's tier boundaries."""
    for top, name in SIZE_CLASSES:
        if n <= top:
            return name
    return "complex"


def _cdevs(dr: Drawing, circuit=None) -> list:
    names = {d.name for d in circuit.devices} if circuit is not None else None
    return [n for n in dr.devices if names is None or n in names]


def aspect(dr: Drawing, circuit=None) -> float | None:
    """Width / height of the device-centre box in device pitches, each plus one pitch (LLM_LENSES visual; the
    measure of learn_conventions' aspect@<size class>). None with fewer than two devices."""
    from ..fidelity import pitch

    cen = {n: dr.devices[n].center() for n in _cdevs(dr, circuit)}
    if len(cen) < 2:
        return None
    p = pitch(cen)
    xs, ys = [c[0] for c in cen.values()], [c[1] for c in cen.values()]
    return ((max(xs) - min(xs)) / p + 1.0) / ((max(ys) - min(ys)) / p + 1.0)


def _resolved(dr: Drawing) -> Drawing:
    if any(not w.net for w in dr.wires) or any(not lab.net for lab in dr.labels):
        from ..drawcheck import resolve_nets

        return resolve_nets(dr)[0]
    return dr


def wired_partners(dr: Drawing, rails: set | None = None, tol: float | None = None) -> dict:
    """{device: the other devices it is wired to}: pins of one non-rail net on one wire tree (a pin, junction or wire
    point on a wire segment of that net, or two such points coinciding), as n2s.drawing.net_components joins pieces.
    Rails (supply / ground names and nets drawn with power / ground markers) never join devices."""
    from ..drawing import _on_segment

    dr = _resolved(dr)
    rails = _rails(dr) if rails is None else rails
    tol = (dr.unit or 10.0) * 0.25 if tol is None else tol
    by_net: dict = {}
    for d in dr.devices.values():
        for r, p in d.pins.items():
            if p.net and p.net not in rails:
                by_net.setdefault(p.net, []).append((("pin", d.name, r), (p.x, p.y)))
    segs: dict = {}
    for i, w in enumerate(dr.wires):
        if w.net not in by_net:
            continue
        for k in range(len(w.pts) - 1):
            segs.setdefault(w.net, []).append((("wire", i), w.pts[k], w.pts[k + 1]))
        for pt in w.pts:
            by_net[w.net].append((("wire", i), tuple(pt)))
    for j, (x, y, n) in enumerate(dr.junctions):
        if n in by_net:
            by_net[n].append((("junc", j), (x, y)))
    parent: dict = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    out: dict = {n: set() for n in dr.devices}
    for net, pts in by_net.items():
        if sum(1 for k, _ in pts if k[0] == "pin") < 2:
            continue
        for key, pt in pts:
            find((net, key))
            for skey, a, b in segs.get(net, []):
                if skey != key and _on_segment(pt, a, b, tol):
                    parent[find((net, key))] = find((net, skey))
        for i in range(len(pts)):
            (ka, pa) = pts[i]
            for j in range(i + 1, len(pts)):
                (kb, pb) = pts[j]
                if abs(pa[0] - pb[0]) <= tol and abs(pa[1] - pb[1]) <= tol:
                    parent[find((net, ka))] = find((net, kb))
        groups: dict = {}
        for k, _ in pts:
            if k[0] == "pin":
                groups.setdefault(find((net, k)), set()).add(k[1])
        for g in groups.values():
            for n in g:
                out[n] |= g - {n}
    return out


def label_only(dr: Drawing, circuit=None) -> dict:
    """The devices that reach every other device only through net labels (LLM_SPEC R3 label_only_device):
    {'devices': [names], 'eligible': devices that share a non-rail net with another device (the ones that could be
    wired), 'n': devices, 'share': len(devices) / eligible (0 without eligible devices), 'nets': the non-rail nets
    of those devices that join them to other devices}. Nets from the circuit when given, else the drawn pins; rails
    are supply / ground names and nets drawn with power / ground markers (they never count as a wire)."""
    dr = _resolved(dr)
    names = _cdevs(dr, circuit)
    rails = _rails(dr)
    cdev = {d.name: d for d in (circuit.devices if circuit is not None else [])}
    pins = {n: ({r: x for r, x in cdev[n].pins.items()} if n in cdev else
                {r: p.net for r, p in dr.devices[n].pins.items()}) for n in names}

    def rail(x):
        return not x or x in rails or is_ground(x) or is_supply(x)

    on: dict = {}
    for n, ps in pins.items():
        for x in set(ps.values()):
            if not rail(x):
                on.setdefault(x, set()).add(n)
    nets_of = {n: sorted({x for x in set(ps.values()) if not rail(x) and len(on.get(x, ())) > 1})
               for n, ps in pins.items()}
    eligible = [n for n in names if nets_of[n]]
    part = wired_partners(dr, rails)
    iso = sorted(n for n in eligible if not (part.get(n, set()) & set(names)))
    return {"devices": iso, "eligible": len(eligible), "n": len(names),
            "share": round(len(iso) / len(eligible), 4) if eligible else 0.0,
            "nets": sorted({x for n in iso for x in nets_of[n]})}


def label_only_message(lo: dict, conv: dict | None = None) -> str:
    """The label_only_device message (LLM_SPEC R3) of a label_only() result, with the dev official maximum when the
    learned conventions carry it."""
    ref = ((conv or {}).get("distributions") or {}).get(LABEL_ONLY_KEY) or {}
    half = ((conv or {}).get("rates") or {}).get(LABEL_ONLY_RATE) or {}
    names = ", ".join(lo["devices"][:8]) + (", ..." if len(lo["devices"]) > 8 else "")
    dev_note = ""
    if isinstance(ref.get("mean"), (int, float)) and half.get("n"):
        dev_note = (f" (official dev drawings: {100 * ref['mean']:.1f}% of such devices on average, more than half in "
                    f"{half['k']} of {half['n']} drawings)")
    verb = "reaches" if len(lo["devices"]) == 1 else "reach"         # a must-fix always has two or more
    msg = (f"{len(lo['devices'])} of {lo['eligible']} devices ({names}) {verb} every other device only through net "
           f"labels{dev_note}; draw {'its' if verb == 'reaches' else 'their'} signal nets as wires (H6.4)")
    if lo["share"] > LABEL_ONLY_MUST_FIX:
        msg += (f". That is more than {100 * LABEL_ONLY_MUST_FIX:.0f}% of the devices: the drawing is not yet a "
                "schematic; fix this before anything else")
    return msg + "."


def repair_finding(dr: Drawing, circuit=None, conv: dict | None = None) -> str | None:
    """The draft repair's must-fix (LLM_SPEC R3; the draft arms and LLM-direct alike): the label_only_device message
    when more than LABEL_ONLY_MUST_FIX of the wireable devices reach the others only through labels, else None."""
    lo = label_only(dr, circuit)
    return label_only_message(lo, conv) if lo["share"] > LABEL_ONLY_MUST_FIX else None


def prior_relations(circuit, prior, st=None, pred=None) -> list:
    """The prior's argmax relation per candidate pair: [(a, b, x op, p_x, y op, p_y)] (n2s.prior predict_pairs;
    `pred` = its output when already computed, e.g. the selection's cache)."""
    if pred is None:
        if prior is None or not callable(getattr(prior, "predict_pairs", None)):
            return []
        pred = prior.predict_pairs(circuit, st)
    out = []
    for a, b, px, py in pred or []:
        kx = max(range(3), key=lambda i: float(px[i]))
        ky = max(range(3), key=lambda i: float(py[i]))
        out.append((a, b, XOPS[kx], float(px[kx]), YOPS[ky], float(py[ky])))
    return out


def _flip_x(op: str) -> str:
    return {"left_of": "right_of", "right_of": "left_of"}.get(op, op)


def prior_conflicts(dr: Drawing, circuit, prior=None, st=None, p_min: float = PRIOR_MIN_P, pred=None,
                    rationale: bool = True) -> dict:
    """Relations the hold-out prior predicts with p >= p_min that the drawing breaks (LLM_SPEC R3 prior_conflict).

    The drawing's relation of a pair is read as the prior's training labels are (n2s.prior.reference_slots /
    rel_labels: pitch-normalised centres, tie 0.35 pitch). Left / right is read mirror-free, as DF-X does: when the
    drawing's x relations, mirrored, agree with the prior's argmax on more pairs, the drawing counts as drawn
    mirrored and the prior's x relations are mirrored before comparing (and quoted mirrored). Returns
    {'confident': relations with p >= p_min the drawing places, 'mirrored', 'conflicts': [{a, b, axis, drawn, want
    (in the drawing's left-right sense), p, why}]}, conflicts by p (highest first)."""
    from ..prior import reference_slots, rel_labels

    rel = prior_relations(circuit, prior, st, pred)
    pos = reference_slots(dr, [d.name for d in circuit.devices]) if rel else {}
    items = []
    for a, b, ox, px, oy, py in rel:
        if a in pos and b in pos:
            xc, yc = rel_labels(pos[a], pos[b])
            items.append((a, b, XOPS[xc], ox, px, YOPS[yc], oy, py))
    agree = sum(1 for it in items if it[2] == it[3])
    mirrored = sum(1 for it in items if it[2] == _flip_x(it[3])) > agree
    out, conf = [], 0
    for a, b, dx, ox, px, dy, oy, py in items:
        for axis, drawn, want, p in (("y", dy, oy, py), ("x", dx, _flip_x(ox) if mirrored else ox, px)):
            if p < p_min:
                continue
            conf += 1
            if drawn != want:
                out.append({"a": a, "b": b, "axis": axis, "drawn": drawn, "want": want, "p": round(p, 3)})
    out.sort(key=lambda c: (-c["p"], c["a"], c["b"], c["axis"]))
    if rationale and out:
        why = _rationales(circuit, st, [(c["a"], c["want"], c["b"], c["p"]) for c in out])
        for c, w in zip(out, why):
            c["why"] = w
    return {"confident": conf, "mirrored": mirrored, "conflicts": out}


def _rationales(circuit, st, rels: list) -> list:
    """The proposal's one-line rationale of each relation (n2s.studio.brief._rel_why), without its 'prior p=..'
    prefix; '' where the brief cannot give one."""
    try:
        from ..recognize import recognize
        from .brief import _Ctx, _rel_why, conventions, structures

        st = st or recognize(circuit)
        ctx = _Ctx(circuit, st)
        structs = structures(circuit, st, ctx)
        sid: dict = {}
        for s in structs:
            for d in s["devices"]:
                sid.setdefault(d, set()).add(s["id"])
        stype = {s["id"]: s for s in structs}
        rates = (conventions() or {}).get("rates", {})
        rate = lambda name: (rates.get(name) or {}).get("rate")
        out = []
        for a, op, b, p in rels:
            w = _rel_why(a, op, b, p, ctx, _Dflt(sid), stype, rate)
            out.append(w.split("; ", 1)[1] if w.startswith("prior p=") and "; " in w else w)
        return out
    except Exception:  # noqa: BLE001 - a rationale is a courtesy, never a crash
        return ["" for _ in rels]


class _Dflt(dict):
    def __missing__(self, k):
        return set()


def strip_check(dr: Drawing, conv: dict | None, circuit=None) -> dict:
    """The drawing's aspect (aspect()) against the dev official p90 of its size class (learned_conventions
    distributions aspect@<class>, hold-out families excluded): {'aspect', 'class', 'p50', 'p90', 'n_dev',
    'flagged'} (flagged: wider than the p90; None without the table)."""
    a = aspect(dr, circuit)
    n = len(_cdevs(dr, circuit))
    cls = size_class(n)
    ent = ((conv or {}).get("distributions") or {}).get(STRIP_KEY.format(cls=cls)) or {}
    p90, p50 = ent.get("p90"), ent.get("p50")
    flagged = None if a is None or not isinstance(p90, (int, float)) else bool(a > p90)
    return {"aspect": None if a is None else round(a, 3), "class": cls, "p50": p50, "p90": p90,
            "n_dev": ent.get("n"), "flagged": flagged}


def _box(dr: Drawing, names) -> list:
    xs, ys = [], []
    for n in names:
        d = dr.devices.get(n)
        if d is None:
            continue
        if d.bbox:
            xs += [d.bbox[0], d.bbox[2]]
            ys += [d.bbox[1], d.bbox[3]]
        for p in d.pins.values():
            xs.append(p.x)
            ys.append(p.y)
    return [round(min(xs), 1), round(min(ys), 1), round(max(xs), 1), round(max(ys), 1)] if xs else []


def _grid(dr: Drawing, circuit=None) -> dict:
    """{device: (row, col)} of the drawing's own grid (centre clusters, tie 0.35 pitch, as DF-X and pinplace read a
    drawing)."""
    from ..fidelity import cluster_ranks, pitch

    cen = {n: dr.devices[n].center() for n in _cdevs(dr, circuit)}
    if not cen:
        return {}
    p = pitch(cen)
    rows = cluster_ranks({n: c[1] / p for n, c in cen.items()}, TIE)
    cols = cluster_ranks({n: c[0] / p for n, c in cen.items()}, TIE)
    return {n: (rows[n], cols[n]) for n in cen}


def _conflict_op(c: dict, mode: str, dr: Drawing, grid: dict, unit_pitch: float) -> dict | None:
    """The suggested operation of a prior conflict: 'place' on a pinned plan (its drawn grid: soft relations are
    refused there), 'relate' on an engine plan, an editor 'move' on a drawing plan ops cannot redraw."""
    a, b, want = c["a"], c["b"], c["want"]
    if mode == "engine":
        return {"op": "relate", "a": a, "rel": want, "b": b}
    if mode == "pinned":
        if a not in grid or b not in grid:
            return None
        (ra, ca), (rb, cb) = grid[a], grid[b]
        tgt = {"above": (rb - 1, ca), "below": (rb + 1, ca), "same_row": (rb, ca),
               "left_of": (ra, cb - 1), "right_of": (ra, cb + 1), "same_col": (ra, cb)}[want]
        if min(tgt) < 0:                     # no row / column before the first: move b after a instead
            back = {"above": (ra + 1, cb), "left_of": (rb, ca + 1)}.get(want)
            return {"op": "place", "dev": b, "row": back[0], "col": back[1]} if back else None
        return {"op": "place", "dev": a, "row": int(tgt[0]), "col": int(tgt[1])}
    da, db = dr.devices.get(a), dr.devices.get(b)
    if da is None or db is None:
        return None
    (xa, ya), (xb, yb) = da.center(), db.center()
    step = max(10.0, round(unit_pitch / 10.0) * 10.0)
    tx = {"left_of": xb - step, "right_of": xb + step, "same_col": xb}.get(want, xa)
    ty = {"above": yb - step, "below": yb + step, "same_row": yb}.get(want, ya)
    dx, dy = int(round((tx - xa) / 10.0) * 10), int(round((ty - ya) / 10.0) * 10)
    return {"op": "move", "dev": a, "dx": dx, "dy": dy} if (dx or dy) else None


def _op_text(op: dict | None) -> str:
    if not op:
        return ""
    args = ", ".join(f"{k} {v}" for k, v in op.items() if k != "op")
    return f"{op['op']} {{{args}}}" if args else op["op"]


def findings(dr: Drawing, circuit=None, *, prior=None, st=None, conv: dict | None = None, mode: str = "pinned",
             grid: dict | None = None, pred=None, relations=RULE_ORDER, rationale: bool = True) -> dict:
    """Every reference-free arrangement finding of a drawing (LLM_SPEC R3), in order: label_only_device (a must-fix
    above LABEL_ONLY_MUST_FIX), mirror_same_side (R2's sym_report findings), prior_conflict (hold-out prior relations
    with p >= PRIOR_MIN_P the drawing breaks; needs a prior), strip (aspect above the dev p90 of the size class).

    Each finding: {id 'a<k>', code, severity ('must_fix' | 'check'), devices, box (x0, y0, x1, y1 over the devices'
    pins and boxes), message, ops (suggested operations, possibly empty), evidence (what the finding rests on:
    label-only share; the mirror pair's relation, drawn and wanted facing; the conflict's axis, drawn and wanted
    relation and p; the aspect against the size class's p50 / p90)}. `mode` says what the suggested operations
    address (MODES): 'pinned' - a pinned engine plan (orient for mirror pairs, place in the drawn grid `grid` for
    prior conflicts: soft relations are refused on pinned plans), 'engine' - an engine plan (orient, relate),
    'draft' - a drawing plan ops cannot redraw (editor flip and move). Returns {'findings', 'summary'}; summary =
    {label_only_share, label_only_devices, eligible, must_fix, mirror, ruled, conflicts, prior_confident,
    prior_conflicts, mirrored, aspect, strip, strip_p90, size_class}: what the selection term reads. rationale=False
    leaves the prior's rationale out of the messages (the selection score reads only the summary)."""
    if mode not in MODES:
        raise ValueError(f"mode must be one of {', '.join(MODES)}, got {mode!r}")
    from ..fidelity import pitch

    dr = _resolved(dr)
    out: list = []

    def add(code, devices, message, ops, must=False, **evidence):
        out.append({"id": f"a{len(out) + 1}", "code": code, "severity": "must_fix" if must else "check",
                    "devices": list(devices), "box": _box(dr, devices), "message": message, "ops": ops,
                    "evidence": evidence})

    lo = label_only(dr, circuit)
    must = lo["share"] > LABEL_ONLY_MUST_FIX
    if lo["devices"]:
        ops = [] if mode == "draft" else [{"op": "wire_net", "net": x} for x in lo["nets"][:8]]
        add("label_only_device", lo["devices"], label_only_message(lo, conv), ops, must, share=lo["share"],
            eligible=lo["eligible"], nets=lo["nets"])

    rep = sym_report(dr, circuit, relations)
    for f in rep["findings"]:
        ops = ([{"op": "flip", "dev": n} for n in f["flip"]] if mode == "draft" else
               [{"op": "orient", "dev": n, "gate": f["orient"][n]} for n in f["flip"]])
        add("mirror_same_side", (f["a"], f["b"]), finding_text(f, conv, "draft" if mode == "draft" else "plan"), ops,
            relation=f["relation"], drawn=f["drawn"], want=f["want"], flip=f["flip"])

    pc = {"confident": 0, "mirrored": False, "conflicts": []}
    if circuit is not None and (prior is not None or pred is not None):
        pc = prior_conflicts(dr, circuit, prior, st, pred=pred, rationale=rationale)
        cen = {n: dr.devices[n].center() for n in _cdevs(dr, circuit)}
        up = pitch(cen) if len(cen) >= 2 else 60.0
        g = grid if grid is not None else (_grid(dr, circuit) if mode == "pinned" else {})
        for c in pc["conflicts"]:
            op = _conflict_op(c, mode, dr, g, up)
            why = f": {c['why']}" if c.get("why") else ""
            mir = " (left and right as this drawing reads, which is mirrored against the prior)" \
                if c["axis"] == "x" and pc["mirrored"] else ""
            msg = (f"Check {c['a']} against {c['b']}: it is drawn {_PHRASE[c['drawn']]} {c['b']}, the layout prior "
                   f"learned from official dev drawings puts it {_PHRASE[c['want']]} {c['b']}{mir} (p = {c['p']:.2f}"
                   f"{why}); move it unless the circuit says otherwise" + (f": {_op_text(op)}" if op else "") + ".")
            add("prior_conflict", (c["a"], c["b"]), msg, [op] if op else [], axis=c["axis"], drawn=c["drawn"],
                want=c["want"], p=c["p"])

    sc = strip_check(dr, conv, circuit)
    if sc["flagged"]:
        hint = {"pinned": "place the later stages in rows below the first (place)",
                "engine": "group the stages and stack the later ones below the first (group, order_groups)",
                "draft": "move the later stages into a second band below the first (move)"}[mode]
        add("strip", _cdevs(dr, circuit),
            f"The drawing is {sc['aspect']:.1f} times as wide as tall (dev {sc['class']} drawings: median "
            f"{sc['p50']:.1f}, 90% at most {sc['p90']:.1f}): fold it into two bands; {hint}.", [],
            aspect=sc["aspect"], p50=sc["p50"], p90=sc["p90"], size_class=sc["class"])
    summary = {"label_only_share": lo["share"], "label_only_devices": len(lo["devices"]), "eligible": lo["eligible"],
               "must_fix": bool(must), "mirror": len(rep["findings"]),
               "ruled": sum(1 for e in rep["pairs"] if e["want"] and e["relation"] in relations and e["drawn"]),
               "conflicts": len(rep["conflicts"]), "prior_confident": pc["confident"],
               "prior_conflicts": len(pc["conflicts"]), "mirrored": pc["mirrored"], "aspect": sc["aspect"],
               "strip": bool(sc["flagged"]), "strip_p90": sc["p90"], "size_class": sc["class"]}
    return {"findings": out, "summary": summary}


def findings_text(fs: list, per_code: int = 6) -> str:
    """The '# Arrangement checks' lines of the look -> fix request: one line per finding, must-fix first, then by
    kind (CODES order; prior conflicts by p, highest first), at most `per_code` of each kind (the rest counted), so
    one kind never crowds out the others."""
    order = sorted(fs, key=lambda f: (f["severity"] != "must_fix", CODES.index(f["code"]), int(f["id"][1:])))
    L, seen, left = [], Counter(), Counter()
    for f in order:
        if seen[f["code"]] >= per_code:
            left[f["code"]] += 1
            continue
        seen[f["code"]] += 1
        box = ",".join(f"{x:g}" for x in f.get("box") or ())
        tag = " MUST FIX" if f["severity"] == "must_fix" else ""
        L.append(f"{f['id']} [{f['code']}{tag}] devices={','.join(f['devices'][:12])}"
                 f"{',...' if len(f['devices']) > 12 else ''} box=({box}) {f['message']}")
    for code, k in left.items():
        L.append(f"(+{k} more {code} findings of lower weight)")
    return "\n".join(L)


def arrangement_term(summary: dict | None) -> float | None:
    """The soft arrangement checks as one selection term, -(mirror share + prior-conflict share + strip), each in
    [0, 1]: breaking mirror pairs / ruled neighbour pairs, prior conflicts / confident prior relations, 1 for a strip.
    The label-only must-fix is its own term (label_only_term). None without a summary."""
    if not summary:
        return None
    m = summary["mirror"] / summary["ruled"] if summary.get("ruled") else 0.0
    p = summary["prior_conflicts"] / summary["prior_confident"] if summary.get("prior_confident") else 0.0
    return -(min(1.0, m) + min(1.0, p) + (1.0 if summary.get("strip") else 0.0))


def label_only_term(summary: dict | None, penalty: float) -> float | None:
    """-penalty when more than LABEL_ONLY_MUST_FIX of the wireable devices are reached only through labels, else 0."""
    if not summary:
        return None
    return -float(penalty) if summary.get("must_fix") else 0.0


def plan_mode(session, idx: int, kinds=("plan", "edit")) -> tuple:
    """(mode, drawn grid or None): what operations on version idx can address - 'pinned' (plan ops redraw a pinned
    engine plan; grid = its drawn rows / cols, as n2s.studio.ops.plan_base gives them), 'engine' (an engine plan),
    'draft' (plan ops are refused or not allowed: editor ops only)."""
    v = session.versions[idx]
    if "plan" in kinds:
        try:
            from . import ops as O

            pb = O.plan_base(session, idx)
            if not pb["refuse"]:
                p = pb["plan"] or {}
                if p.get("pin"):
                    rows, cols = p.get("rows") or {}, p.get("cols") or {}
                    return "pinned", {d: (rows[d], cols[d]) for d in rows if d in cols}
                return "engine", None
        except Exception:  # noqa: BLE001 - without the ops module: read the version itself
            if v.source == "engine":
                return ("pinned" if (v.plan or {}).get("pin") else "engine"), None
    return "draft", None
