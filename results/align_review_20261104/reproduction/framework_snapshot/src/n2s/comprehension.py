"""Task ground truth for the VLM reader battery (WP-L; I4 §4.3; ROUND3_DECISIONS.md U2: answers are computed from the
netlist; there is no human study).

Imports: only n2s.netlist (enforced by tests/round3/test_I4_task_ground_truth*.py); never recognize or metrics, so no
answer depends on how any method -- ours included -- interprets the circuit.

Task types (I4 §4.3 table; ROUND3_DECISIONS U2 keeps T1, T2, T3, T5, T6 for the VLM battery)
  T1 trace_connection   "is pin A connected to pin B?"            same_net                      netlist
  T2 net_members        "every terminal on pin A's net"           net_members                   netlist
  T3 signal_path        "devices on the path src -> dst"          signal_paths / stable_answer  netlist (+ accepted set)
  T4 trace_feedback     loops                                     annotation only (feedback_items)
  T5 identify_diff_pair "which device pairs with X?"              annotation / ALIGN .const.json symmetry pairs,
                                                                  checked by diff_pair_consistent
  T6 locate_error       "which device is mis-wired?"              fault_locations / t6_item_valid (injected fault)

Transfer graph: rails removed (no edge enters or leaves a rail); independent V/I sources not traversable; MOS g->d,
g->s control edges ('ctl'), d<->s pass edges ('pass'); BJT b->c, b->e 'ctl', c<->e 'pass'; R, C, L, diode both
directions; VCVS/VCCS cp, cn -> p, n; CCCS/CCVS controlling source nets -> p, n; subcircuit instances are opaque (no
edges). model='sd'/'ds' direct the channel (s->d, e->c in the SPICE orientation; d->s, c->e swapped) only so
stable_answer can reject orientation-dependent answers.
Loops without enumeration: graph_loop_devices = transistors whose control edge lies on a directed cycle (reachability;
no cycle enumeration). T6 locate_error: fault_locations(ref, drawn) = devices for which one single-pin re-assignment
makes the drawing name-anchored and port-bound equivalent; t6_item_valid iff exactly one.
"""
from __future__ import annotations

import json
import re
from collections import Counter, deque
from typing import NamedTuple

from .netlist import Circuit, is_ground, is_supply

TASKS = ("T1", "T2", "T3", "T4", "T5", "T6")
TASK_NAMES = {"T1": "trace_connection", "T2": "net_members", "T3": "signal_path", "T4": "trace_feedback",
              "T5": "identify_diff_pair", "T6": "locate_error"}
CHANNEL_MODELS = ("free", "sd", "ds")

MOS = ("nmos", "pmos")
BJT = ("npn", "pnp")
PASSIVE = ("res", "cap", "ind", "diode")
ORIENTATION_FREE = ("res", "cap", "ind")
FRESH_NET = "__n2s_fresh_net__"


class Edge(NamedTuple):
    u: str
    v: str
    dev: str
    kind: str                     # 'ctl' | 'pass'


class PathAnswer(NamedTuple):
    length: int | None
    paths: list
    unique: bool


# ----------------------------------------------------------------------------------------------------- basics
def _rails(c: Circuit) -> set:
    rails = {n for n in c.nets() if is_ground(n) or is_supply(n)}
    iface = getattr(c, "interface", None)
    for net, decl in (getattr(iface, "rails", None) or {}).items():
        if getattr(decl, "kind", "") in ("ground", "supply", "negsupply"):
            rails.add(net)
    return rails


def _dev(c: Circuit, name: str):
    for d in c.devices:
        if d.name == name:
            return d
    low = str(name).lower()
    hits = [d for d in c.devices if d.name.lower() == low]
    if len(hits) == 1:
        return hits[0]
    raise KeyError(name)


def _is_bulk(d, role: str) -> bool:
    return d.kind in MOS and role == "b"


def _pin_net(c: Circuit, pin) -> str:
    dev, role = pin
    d = _dev(c, dev)
    if _is_bulk(d, role):
        raise ValueError(f"bulk pin {dev}.{role} is excluded from the task battery")
    if role not in d.pins:
        raise KeyError(f"{dev} has no pin {role!r} (pins {list(d.pins)})")
    return d.pins[role]


# ----------------------------------------------------------------------------------------------------- T1 / T2
def same_net(c: Circuit, a: tuple, b: tuple) -> bool:
    """(dev, pin) pairs on one net; bulk pins excluded (ValueError)."""
    return _pin_net(c, a) == _pin_net(c, b)


def net_members(c: Circuit, net: str) -> set:
    """{(dev, pin)} on a net, bulk pins excluded."""
    return {(d.name, r) for d in c.devices for r, n in d.pins.items() if n == net and not _is_bulk(d, r)}


def channel_devices(c: Circuit, net: str) -> set:
    """Devices whose d/s/c/e/passive terminal is on the net."""
    out = set()
    for d in c.devices:
        roles = ("d", "s") if d.kind in MOS else ("c", "e") if d.kind in BJT else tuple(d.pins) if d.kind in PASSIVE else ()
        if any(d.pins.get(r) == net for r in roles):
            out.add(d.name)
    return out


# ----------------------------------------------------------------------------------------------------- transfer graph
def _ctrl_name(d) -> str:
    ref = (getattr(d, "refs", None) or {}).get("ctrl")
    name = getattr(ref, "name", None) or (ref if isinstance(ref, str) else None)
    return str(name or d.params.get("ctrl", ""))


def transfer_edges(c: Circuit, model: str = "free") -> list:
    if model not in CHANNEL_MODELS:
        raise ValueError(f"model must be one of {CHANNEL_MODELS}")
    rails = _rails(c)
    vsrc = {d.name.lower(): d for d in c.devices if d.kind == "vsrc"}
    out, seen = [], set()

    def add(u, v, dev, kind):
        if u == v or u in rails or v in rails:
            return
        e = Edge(u, v, dev, kind)
        if e not in seen:
            seen.add(e)
            out.append(e)

    def channel(a, b, dev):          # a = source/emitter side, b = drain/collector side
        if model in ("free", "sd"):
            add(a, b, dev, "pass")
        if model in ("free", "ds"):
            add(b, a, dev, "pass")

    for d in c.devices:
        p = d.pins
        if d.kind in MOS:
            add(p["g"], p["d"], d.name, "ctl")
            add(p["g"], p["s"], d.name, "ctl")
            channel(p["s"], p["d"], d.name)
        elif d.kind in BJT:
            add(p["b"], p["c"], d.name, "ctl")
            add(p["b"], p["e"], d.name, "ctl")
            channel(p["e"], p["c"], d.name)
        elif d.kind in PASSIVE:
            a, b = list(p.values())[:2]
            add(a, b, d.name, "pass")
            add(b, a, d.name, "pass")
        elif d.kind in ("vcvs", "vccs"):
            for u in (p["cp"], p["cn"]):
                for v in (p["p"], p["n"]):
                    add(u, v, d.name, "ctl")
        elif d.kind in ("cccs", "ccvs"):
            src = vsrc.get(_ctrl_name(d).lower())
            if src is not None:
                for u in src.pins.values():
                    for v in (p["p"], p["n"]):
                        add(u, v, d.name, "ctl")
        # independent sources (stimuli) and subcircuit instances (opaque) are not traversable
    return out


def _adj(c: Circuit, model: str = "free") -> dict:
    a = {}
    for e in transfer_edges(c, model):
        a.setdefault(e.u, []).append((e.v, e.dev))
    return a


def _targets(targets) -> set:
    return {targets} if isinstance(targets, str) else set(targets)


def _reach(adj: dict, src: str, targets: set) -> bool:
    if src in targets:
        return True
    seen, q = {src}, deque([src])
    while q:
        u = q.popleft()
        for v, _ in adj.get(u, ()):
            if v in targets:
                return True
            if v not in seen:
                seen.add(v)
                q.append(v)
    return False


def reaches(c: Circuit, src_net: str, targets, model: str = "free") -> bool:
    """BFS on transfer_edges."""
    return _reach(_adj(c, model), src_net, _targets(targets))


def has_feedback(c: Circuit, out_net: str, in_nets, model: str = "free") -> bool:
    """reaches(out_net, in_nets): the output reaches the control side of the input devices."""
    return reaches(c, out_net, in_nets, model)


def graph_loop_devices(c: Circuit) -> set:
    """Candidate loops, polynomial: transistors whose control edge g->{d,s} (b->{c,e}) lies on a directed cycle, i.e.
    reaches(d, {g}) or reaches(s, {g}); diode-connected self-edges are skipped. O(#devices x (V + E))."""
    adj = _adj(c, "free")
    rails = _rails(c)
    out = set()
    for d in c.devices:
        if d.kind not in MOS + BJT:
            continue
        gn = d.pins["g"] if d.kind in MOS else d.pins["b"]
        if gn in rails:
            continue
        for k in (("d", "s") if d.kind in MOS else ("c", "e")):
            o = d.pins[k]
            if o != gn and o not in rails and _reach(adj, o, {gn}):
                out.add(d.name)
                break
    return out


# ----------------------------------------------------------------------------------------------------- T3
def signal_paths(c: Circuit, src: str, dst: str, model: str = "free", max_paths: int = 50) -> PathAnswer:
    """All shortest device paths src -> dst (by device count) in the transfer graph, up to max_paths distinct device
    sequences. unique = exactly one sequence."""
    if src == dst:
        return PathAnswer(0, [[]], True)
    adj = _adj(c, model)
    dist, pred, q = {src: 0}, {}, deque([src])
    while q:
        u = q.popleft()
        for v, dev in adj.get(u, ()):
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)
            if dist[v] == dist[u] + 1:
                lst = pred.setdefault(v, [])
                if (u, dev) not in lst:
                    lst.append((u, dev))
    if dst not in dist:
        return PathAnswer(None, [], False)
    found = set()

    def back(v, acc):
        if len(found) >= max_paths:
            return
        if v == src:
            found.add(tuple(reversed(acc)))
            return
        for u, dev in sorted(pred.get(v, ())):
            back(u, acc + [dev])

    back(dst, [])
    paths = [list(p) for p in sorted(found)]
    return PathAnswer(dist[dst], paths, len(paths) == 1)


def signal_path(c: Circuit, src: str, dst: str) -> list:
    """Unique free-model shortest path (devices), [] otherwise."""
    a = signal_paths(c, src, dst)
    return list(a.paths[0]) if a.unique else []


# ----------------------------------------------------------------------------------------------------- T5
def diff_pair_consistent(c: Circuit, a: str, b: str) -> bool:
    """An annotated differential pair must be two transistors of one kind that share a non-rail channel net and have
    distinct control nets (I4 §4.3 annotation consistency rule)."""
    try:
        da, db = _dev(c, a), _dev(c, b)
    except KeyError:
        return False
    if da.name == db.name or da.kind != db.kind or da.kind not in MOS + BJT:
        return False
    ch = ("d", "s") if da.kind in MOS else ("c", "e")
    ctl = "g" if da.kind in MOS else "b"
    shared = {da.pins[k] for k in ch} & {db.pins[k] for k in ch}
    return bool(shared - _rails(c)) and da.pins[ctl] != db.pins[ctl]


def pairs_from_annotation(annotation) -> list:
    """Device pairs from an annotation record ({'diff_pairs': [[a, b], ...]}, 'input_pairs', 'pairs') or from an ALIGN
    `.const.json` (SymmetricBlocks 'pairs'); singletons (self-symmetric devices) are dropped."""
    if annotation is None:
        return []
    if isinstance(annotation, str):
        annotation = json.loads(annotation)
    out = []

    def take(pairs):
        for p in pairs or ():
            if isinstance(p, (list, tuple)) and len(p) == 2 and p[0] != p[1]:
                out.append((str(p[0]), str(p[1])))

    if isinstance(annotation, dict):
        for k in ("diff_pairs", "input_pairs", "pairs"):
            take(annotation.get(k))
        cons = annotation.get("constraints")
    else:
        cons = annotation
    for con in cons or ():
        if isinstance(con, dict) and str(con.get("constraint", "")).lower().replace("_", "") == "symmetricblocks":
            take(con.get("pairs"))
    seen, uniq = set(), []
    for a, b in out:
        k = frozenset((a.lower(), b.lower()))
        if k not in seen:
            seen.add(k)
            uniq.append((a, b))
    return uniq


def diff_pair_items(c: Circuit, annotation) -> list:
    """T5 records from annotation / ALIGN symmetry constraints only (never from a recognizer); pairs that fail
    diff_pair_consistent are kept with valid=False (annotation errors to adjudicate, never items)."""
    items = []
    for a, b in pairs_from_annotation(annotation):
        names = []
        for x in (a, b):
            try:
                names.append(_dev(c, x).name)
            except KeyError:
                names.append(x)
        items.append({"task": "identify_diff_pair", "pair": names, "valid": diff_pair_consistent(c, a, b),
                      "answer_source": "annotation"})
    return items


# ----------------------------------------------------------------------------------------------------- answers
def _norm(task: str, x):
    if task == "signal_path":
        return tuple(str(d).lower() for d in x)
    if task == "net_members":
        return frozenset((str(d).lower(), str(r).lower()) for d, r in x)
    if task == "identify_diff_pair":
        return frozenset(str(d).lower() for d in x) if isinstance(x, (list, tuple, set, frozenset)) else str(x).lower()
    if task == "locate_error":
        return str(x).lower()
    return x


def accepted_answers(c: Circuit, task: str, *args) -> set:
    """Every correct answer of an item.
      signal_path (src, dst)                  -> {tuple(devices)}: all free-model shortest paths
      trace_connection (pin_a, pin_b)         -> {bool}
      net_members (pin) | (net)               -> {frozenset((dev, pin))}
      reaches (src, targets)                  -> {bool}
      identify_diff_pair (device, annotation) -> {partner};  (annotation,) -> {frozenset(pair)} of consistent pairs
      locate_error (drawn,)                   -> {device} when the item is valid, else set()"""
    t = TASK_NAMES.get(task, task)
    if t == "signal_path":
        return {tuple(p) for p in signal_paths(c, args[0], args[1]).paths}
    if t == "trace_connection":
        return {same_net(c, args[0], args[1])}
    if t == "net_members":
        x = args[0]
        net = _pin_net(c, x) if isinstance(x, (list, tuple)) else x
        return {frozenset(net_members(c, net))}
    if t in ("reaches", "has_feedback"):
        return {reaches(c, args[0], args[1])}
    if t == "identify_diff_pair":
        if len(args) == 2:
            dev, ann = args
            out = set()
            for a, b in pairs_from_annotation(ann):
                if diff_pair_consistent(c, a, b):
                    if a.lower() == str(dev).lower():
                        out.add(_dev(c, b).name)
                    elif b.lower() == str(dev).lower():
                        out.add(_dev(c, a).name)
            return out
        return {frozenset((_dev(c, a).name, _dev(c, b).name)) for a, b in pairs_from_annotation(args[0])
                if diff_pair_consistent(c, a, b)}
    if t == "locate_error":
        locs = fault_locations(c, args[0])
        return locs if len(locs) == 1 else set()
    raise ValueError(f"unknown task {task!r}")


def is_correct(c: Circuit, task: str, args, response) -> bool:
    """response in accepted_answers (device and pin names compared case-insensitively)."""
    t = TASK_NAMES.get(task, task)
    acc = accepted_answers(c, t, *args)
    if t in ("trace_connection", "reaches", "has_feedback"):
        if isinstance(response, str):
            response = response.strip().lower() in ("yes", "true", "connected", "1")
        return bool(response) in acc
    r = _norm(t, response)
    return any(_norm(t, a) == r for a in acc)


def stable_answer(c: Circuit, task: str, *args):
    """The answer if it is identical (and, for paths, unique) under the free and both directed channel models, else
    None."""
    t = TASK_NAMES.get(task, task)
    if t == "signal_path":
        res = [signal_paths(c, args[0], args[1], model=m) for m in CHANNEL_MODELS]
        if all(r.unique for r in res) and len({tuple(r.paths[0]) for r in res}) == 1:
            return list(res[0].paths[0])
        return None
    if t in ("reaches", "has_feedback"):
        res = {reaches(c, args[0], args[1], model=m) for m in CHANNEL_MODELS}
        return res.pop() if len(res) == 1 else None
    acc = accepted_answers(c, t, *args)          # T1 / T2 are orientation-free by construction
    return next(iter(acc)) if len(acc) == 1 else None


# ----------------------------------------------------------------------------------------------------- T4
def check_loop_annotation(c: Circuit, annotation) -> list:
    """Each annotated loop with a graph_consistent flag (its 'from' net reaches one of its 'to' nets) and whether the
    closing device exists. Inconsistent loops are annotation errors to adjudicate, never items."""
    out = []
    names = {d.name.lower() for d in c.devices}
    for lp in (annotation or {}).get("loops", []):
        rec = dict(lp)
        rec["graph_consistent"] = bool(lp.get("from")) and reaches(c, lp["from"], lp.get("to") or ())
        cd = lp.get("closing_device")
        rec["closing_device_found"] = cd is None or str(cd).lower() in names
        out.append(rec)
    return out


def feedback_items(c: Circuit, annotation) -> list:
    """T4 items from annotation only; [] when annotation is None (no item is ever derived from the graph alone)."""
    if annotation is None:
        return []
    items = []
    for k, rec in enumerate(check_loop_annotation(c, annotation)):
        if rec["graph_consistent"] and rec["closing_device_found"]:
            items.append({"task": "trace_feedback", "loop": k, "type": rec.get("type"),
                          "question": {"from": rec["from"], "to": list(rec.get("to") or [])},
                          "answer": {"loop": True, "closing_device": rec.get("closing_device")},
                          "answer_source": "annotation"})
    return items


# ----------------------------------------------------------------------------------------------------- T6
# port-like names (a copy of the round-2 name rule, kept here so this module imports nothing but the netlist IR)
_INTERNAL = re.compile(r"^(net|n|node|_n|_u|x)\d+$", re.I)
_PORTLIKE = re.compile(r"clk|phi|ck\d|clock|out|vo\b|^vo|^o\d|bias|^vb|^ib|^vcm|^vref|^iref|casc|^vc\d|in|^vi|^vp$|^vn$"
                       r"|^ip$|^im$", re.I)


def named_nets(c: Circuit) -> set:
    """Nets whose identity is fixed by name in a T6 item: rails (by class) and ports (declared, else the top-level port
    list, else port-like names). Every other net is an anonymous n1..nk in the reference shown to the reader."""
    iface = getattr(c, "interface", None)
    ports = [getattr(p, "name", p) for p in (getattr(iface, "ports", None) or [])] or list(c.ports or [])
    if ports:
        return set(ports) | _rails(c)
    return {n for n in c.nets() if not _INTERNAL.match(n) and _PORTLIKE.search(n)} | _rails(c)


def _pin_class(d, role):
    if d.kind in MOS and role in ("d", "s"):
        return "ds"
    if d.kind in ORIENTATION_FREE:
        return "t"
    return role


def bound_signature(c: Circuit, named: set | None = None):
    """Name-anchored, port-bound signature: devices by (lower-case) name and kind; rails by class (ground) or name
    (supplies); named nets by name; internal nets as an unlabelled multiset of their incidence sets. MOS d/s symmetric,
    R/C/L orientation-free, MOS bulk excluded. Equal signatures = equivalent with device names and ports bound."""
    rails = _rails(c)
    named = named_nets(c) if named is None else set(named)
    named_l = {n.lower() for n in named}
    inc = {}
    for d in c.devices:
        for r, n in d.pins.items():
            if _is_bulk(d, r):
                continue
            inc.setdefault(n, []).append((d.name.lower(), _pin_class(d, r)))
    nm, anon = {}, Counter()
    for n, lst in inc.items():
        if n in rails:
            key = ("rail", "gnd" if is_ground(n) else n.lower())
        elif n.lower() in named_l:
            key = ("name", n.lower())
        else:
            anon[tuple(sorted(lst))] += 1
            continue
        nm.setdefault(key, []).extend(lst)
    devs = tuple(sorted((d.name.lower(), d.kind) for d in c.devices))
    return devs, tuple(sorted((k, tuple(sorted(v))) for k, v in nm.items())), tuple(sorted(anon.items()))


def fault_locations(ref: Circuit, drawn: Circuit) -> set:
    """Devices of `drawn` for which some single-pin re-assignment (to any net of the drawing or of the reference, or to
    a fresh net) makes the drawing name-anchored and port-bound equivalent to `ref`. Empty when already equivalent."""
    named = named_nets(ref)
    target = bound_signature(ref, named)
    if bound_signature(drawn, named) == target:
        return set()
    cands = sorted(set(drawn.nets()) | set(ref.nets())) + [FRESH_NET]
    out = set()
    for d in drawn.devices:
        hit = False
        for r in list(d.pins):
            if _is_bulk(d, r) or hit:
                continue
            cur = d.pins[r]
            for n in cands:
                if n.lower() == cur.lower():
                    continue
                d.pins[r] = n
                try:
                    hit = bound_signature(drawn, named) == target
                finally:
                    d.pins[r] = cur
                if hit:
                    out.add(d.name)
                    break
    return out


def t6_item_valid(ref: Circuit, drawn: Circuit) -> bool:
    """A locate_error item is valid iff the drawing is not equivalent and exactly one device location admits a
    restoring single-pin edit."""
    return len(fault_locations(ref, drawn)) == 1


__all__ = ["TASKS", "TASK_NAMES", "CHANNEL_MODELS", "Edge", "PathAnswer", "transfer_edges", "same_net", "net_members",
           "channel_devices", "reaches", "has_feedback", "graph_loop_devices", "signal_paths", "signal_path",
           "diff_pair_consistent", "pairs_from_annotation", "diff_pair_items", "accepted_answers", "is_correct",
           "stable_answer", "check_loop_annotation", "feedback_items", "named_nets", "bound_signature",
           "fault_locations", "t6_item_valid"]
