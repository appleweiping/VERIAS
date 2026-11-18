"""Decision ledger (round 7, LLM_DESIGN.md section 1): every decision traced to the delivered drawing.

    decisions = record_decisions(session, final_idx)                    the decisions in effect in the final version
    decisions = record_decisions(session, final_idx, scope="all")       + every decision made in a version that was
                                                                          NOT selected (record_all_decisions)
        one record per decision: {source: rules | prior | llm | op (| random | oracle for control and evaluation
        arms), kind, subject, value, version (where it was introduced), actor, tool, in_final, prior_value (when it
        overrides the proposal), reason (the operation's reason, when one was given), targets (row / col: every
        target of the same kind in the plan the decision belongs to)}
    table = evaluate_ledger(decisions, delivered_drawing, reference_drawing)      (evaluation time only)
        per decision: honoured (the delivered drawing satisfies it) and correct (the official drawing satisfies it),
        by n2s.studio.ops.adherence when available, else by this module's own predicate - the same predicate for
        both bits; plus the 2x2 summary (honoured x correct) per source and per actor, with the number of decisions
        that were made in versions selection did not deliver (not_selected) and how many of those were correct.

Why scope="all": a decision the LLM made in a version that selection discarded never reaches the delivered drawing;
it must still be counted (honoured False when the delivered drawing does not satisfy it), or the 'engine or
selection gap' cell can never show selection losses (LLM_DESIGN explanation 3, lost in transmission).

Decision kinds and their predicates (device centres; tie = 0.35 x the drawing's own device pitch, as the DF metric):
  relation    subject "a|b|x" or "a|b|y" (a < b), value left_of / right_of / same_col or above / below / same_row
              (a's position relative to b, y down)
  row, col    subject device, value the soft slot index; judged RELATIVE to the other targets of the same plan
              (`targets`), as ops.annotate_adherence does: the device's row (column) rank must order the same way
              against every other targeted device; a lone target: its absolute rank
  pair        subject "a|b" (a < b), value True: a mirror pair (same row, apart, opposite gate sides)
  group       subject block name, value its devices; predicate: all present and no other device centre inside
              their centre box
  block_order subject "blocks", value {order, blocks}; predicate: block centres strictly left to right in that order
  label       subject net, value True (label_nets: drawn as labels) / False (wire_nets: one wire tree); predicate:
              n2s.drawing.label_nets
  orient      subject device, value {gate: L|R, flip_v}; predicate: n2s.drawing.orientation_descriptor (normal drain
              direction: NMOS/NPN up, PMOS/PNP down; flip_v reverses it)
  port_side   subject net, value L|R|T|B; predicate: the side of the net's port label on the device-centre extent
  edit        an editor operation (move, flip, ...): recorded, not checkable (honoured / correct None)
A decision whose devices or nets are missing from a drawing is not checkable there (None), never False.

The cells of the 2x2 and their remedies: honoured & correct = value; not honoured & correct = engine or selection
gap; honoured & wrong = understanding gap; not honoured & wrong = harmless.
"""
from __future__ import annotations

import json
from pathlib import Path

from .tools import PLAN_KEYS, proposal_plan

TIE = 0.35
SIDE_LO, SIDE_HI = 0.22, 0.78           # as n2s.fidelity (port side on the normalised device extent)
INV = {"left_of": "right_of", "right_of": "left_of", "above": "below", "below": "above",
       "same_row": "same_row", "same_col": "same_col"}
AXIS = {"left_of": "x", "right_of": "x", "same_col": "x", "above": "y", "below": "y", "same_row": "y"}
CELLS = {(True, True): "honoured_correct", (False, True): "unhonoured_correct",
         (True, False): "honoured_wrong", (False, False): "unhonoured_wrong"}
REMEDY = {"honoured_correct": "value", "unhonoured_correct": "engine_or_selection_gap",
          "honoured_wrong": "understanding_gap", "unhonoured_wrong": "harmless"}
DECIDING_TOOLS = ("apply_ops", "edit_tcl")


# ===================================================================================================== decisions
def _key(kind: str, subject) -> tuple:
    return (kind, subject)


def _rel_key(a, op, b) -> tuple | None:
    if op not in INV:
        return None
    a, b = str(a), str(b)
    if b < a:
        a, b, op = b, a, INV[op]
    return _key("relation", f"{a}|{b}|{AXIS[op]}"), op


def plan_decisions(plan: dict | None) -> dict:
    """{(kind, subject): value} of an engine plan (see the module docstring)."""
    out: dict = {}
    p = plan or {}
    for r in p.get("relations") or []:
        if len(r) < 3:
            continue
        kv = _rel_key(r[0], r[1], r[2])
        if kv:
            out[kv[0]] = kv[1]
    for kind, key in (("row", "rows"), ("col", "cols")):
        for d, v in (p.get(key) or {}).items():
            out[_key(kind, d)] = int(v)
    blocks = {}
    for b in p.get("blocks") or []:
        blocks[b["name"]] = sorted(b.get("devices") or [])
        out[_key("group", b["name"])] = blocks[b["name"]]
    if p.get("block_order"):
        out[_key("block_order", "blocks")] = {"order": list(p["block_order"]),
                                              "blocks": {n: blocks.get(n, []) for n in p["block_order"]}}
    for n in p.get("label_nets") or []:
        out[_key("label", n)] = True
    for n in p.get("wire_nets") or []:
        out[_key("label", n)] = False                     # wire_net: the net is decided NOT to be labels
    for pr in p.get("pairs") or []:
        try:
            a, b = sorted((str(pr[0]), str(pr[1])))
        except (TypeError, IndexError, KeyError):
            continue
        out[_key("pair", f"{a}|{b}")] = True
    for d, o in (p.get("orient") or {}).items():
        out[_key("orient", d)] = {k: o[k] for k in ("gate", "flip_v") if k in o}
    for n, s in (p.get("port_side") or {}).items():
        out[_key("port_side", n)] = s
    return out


def lineage(session, idx: int) -> list:
    """The versions from the root to `idx` (parent links)."""
    chain, seen = [], set()
    cur = idx
    while cur is not None and cur not in seen:
        seen.add(cur)
        v = session.versions[cur]
        chain.append(v)
        cur = v.parent
    return chain[::-1]


def _read_jsonl(p: Path) -> list:
    if not p.exists():
        return []
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def _edit_subject(op: dict) -> str:
    for k in ("dev", "device", "a", "net", "devs", "devices", "base"):
        if k in op:
            v = op[k]
            return "|".join(map(str, v)) if isinstance(v, list) else str(v)
    return str(op.get("op"))


def _resolver(session):
    """Netlist name of a device or net as an operation may give it (exact, 'X'-prefixed, or case-insensitive)."""
    names: set = set()
    try:
        names |= {d.name for d in session.circuit.devices} | set(session.circuit.nets())
    except AttributeError:
        pass
    low = {n.lower(): n for n in names}

    def res(n):
        n = str(n)
        if n in names or not names:
            return n
        if f"X{n}" in names:
            return f"X{n}"
        return low.get(n.lower(), n)
    return res


def op_keys(op: dict, res=lambda n: str(n)) -> list:
    """The ledger keys a plan operation decides (for attaching the operation's reason to its decisions)."""
    name = op.get("op")
    try:
        if name == "relate":
            kv = _rel_key(res(op["a"]), op.get("rel") or op.get("relation"), res(op["b"]))
            return [kv[0]] if kv else []
        if name == "place":
            return [_key("row", res(op["dev"])), _key("col", res(op["dev"]))]
        if name == "group":
            return [_key("group", str(op["name"]).strip())]
        if name == "order_groups":
            return [_key("block_order", "blocks")]
        if name == "mirror_pair":
            a, b = sorted((res(op["a"]), res(op["b"])))
            return [_key("pair", f"{a}|{b}"), _key("relation", f"{a}|{b}|y")]
        if name == "stack":
            a, b = sorted((res(op["upper"]), res(op["lower"])))
            return [_key("relation", f"{a}|{b}|x"), _key("relation", f"{a}|{b}|y")]
        if name == "orient":
            return [_key("orient", res(op["dev"]))]
        if name in ("label_net", "wire_net"):
            return [_key("label", res(op["net"]))]
        if name == "port_side":
            return [_key("port_side", res(op["net"]))]
    except (KeyError, TypeError):
        return []
    return []


def _own_ops(v, prov: dict) -> list:
    """The operations a version carries: v.ops (the ops module's applied ops), else the provenance's ops filtered
    by an 'applied' result. Each with its reason (None when none was given)."""
    ops = [o for o in (v.ops or []) if isinstance(o, dict)]
    if ops:
        return [({k: x for k, x in o.items() if k != "reason"}, o.get("reason") or None) for o in ops]
    p = prov.get(v.idx, {})
    res = p.get("results") or []
    reasons = p.get("reasons") or []
    out = []
    for i, o in enumerate(p.get("ops") or []):
        if not isinstance(o, dict):
            continue
        ok = [r for r in res if isinstance(r, dict) and
              {k: x for k, x in (r.get("op") or {}).items() if k != "reason"} == o] if res else None
        if ok is not None and not any(r.get("status") == "applied" for r in ok):
            continue                                       # refused / failed: not in this version
        out.append((o, (reasons[i] if i < len(reasons) else "") or None))
    return out


def _source(key, val, prop: dict, tool, actor, tag) -> str:
    if tool in DECIDING_TOOLS:
        return "op"
    if key in prop and prop[key] == val and actor != "rules":
        return "prior"
    if actor == "rules" or tag == "rules":
        return "rules"
    if actor in ("llm", "agent", "cli", "unknown"):
        return "llm"
    return actor                                           # prior / random / oracle / selection ...


def _states(session, prov: dict, prop: dict, upto: int) -> dict:
    """For every version 0..upto: (decisions in effect {key: record}, editor operations since the last redraw)."""
    res = _resolver(session)
    states: dict = {}
    for v in session.versions[:upto + 1]:
        p = prov.get(v.idx, {})
        tool = p.get("tool")
        actor = p.get("actor") or ("rules" if v.tag == "rules" else "unknown")
        cur, edits = states.get(v.parent, ({}, [])) if v.parent is not None else ({}, [])
        own = _own_ops(v, prov)
        if v.source == "engine" and v.plan is not None:
            why = {}
            for o, r in own:
                if r:
                    for k in op_keys(o, res):
                        why.setdefault(k, r)
            new = {}
            for key, val in plan_decisions(v.plan).items():
                if key in cur and cur[key]["value"] == val:
                    new[key] = cur[key]
                    continue
                d = {"source": _source(key, val, prop, tool, actor, v.tag), "kind": key[0], "subject": key[1],
                     "value": val, "version": v.idx, "actor": actor, "tool": tool}
                if key in prop and prop[key] != val:
                    d["prior_value"] = prop[key]
                if key in why:
                    d["reason"] = why[key]
                new[key] = d
            states[v.idx] = (new, [])                      # a redraw replaces every earlier drawing edit
        else:
            new_edits = list(edits)
            for o, r in own:
                d = {"source": "op", "kind": "edit", "subject": _edit_subject(o), "value": o, "version": v.idx,
                     "actor": actor, "tool": tool}
                if r:
                    d["reason"] = r
                new_edits.append(d)
            states[v.idx] = (dict(cur), new_edits)
    return states


def _effective_plan(session, idx: int) -> dict:
    """The engine plan in effect at version idx (an edited version keeps its last redraw's plan)."""
    for v in reversed(lineage(session, idx)):
        if v.source == "engine" and v.plan is not None:
            return v.plan
    return {}


def _with_context(d: dict, plan: dict, in_final: bool) -> dict:
    out = {**d, "in_final": in_final}
    if out["kind"] in ("row", "col"):
        out["targets"] = {str(k): int(x) for k, x in ((plan or {}).get(out["kind"] + "s") or {}).items()}
    return out


def _vkey(d: dict) -> tuple:
    return (d["kind"], str(d["subject"]), json.dumps(d["value"], sort_keys=True, default=str))


def record_decisions(session, final_idx: int, scope: str = "lineage") -> list[dict]:
    """The decisions of the job, attributed to their source (module docstring). Reads the workbench's provenance
    (<out>/provenance.jsonl) and the proposal (<out>/proposal.json).

    scope="lineage": the decisions in effect in version `final_idx` (from the plans and operations along its
    lineage; in_final True). scope="all": also every decision introduced by a version outside that lineage (made but
    not delivered; in_final False), deduplicated by (kind, subject, value) - the complete ledger for measuring
    selection losses."""
    if scope not in ("lineage", "all"):
        raise ValueError(f"scope must be 'lineage' or 'all', got {scope!r}")
    out = Path(session.out)
    prov = {r["version"]: r for r in _read_jsonl(out / "provenance.jsonl") if isinstance(r.get("version"), int)}
    proposal = None
    if (out / "proposal.json").exists():
        try:
            proposal = json.loads((out / "proposal.json").read_text(encoding="utf-8"))
        except ValueError:
            proposal = None
    prop = plan_decisions(proposal_plan(proposal)) if proposal else {}
    last = len(session.versions) - 1 if scope == "all" else final_idx
    states = _states(session, prov, prop, max(last, final_idx))
    cur, edits = states[final_idx]
    fplan = _effective_plan(session, final_idx)
    final = [_with_context(d, fplan, True) for d in sorted(cur.values(), key=lambda d: (d["kind"], str(d["subject"])))]
    final += [_with_context(d, fplan, True) for d in edits]
    if scope == "lineage":
        return final
    seen = {_vkey(d) for d in final}
    line = {v.idx for v in lineage(session, final_idx)}
    extra = []
    for v in session.versions:
        if v.idx in line:
            continue
        c, e = states[v.idx]
        vplan = _effective_plan(session, v.idx)
        for d in sorted(c.values(), key=lambda d: (d["kind"], str(d["subject"]))) + list(e):
            if d["version"] != v.idx or _vkey(d) in seen:
                continue                                   # made earlier (counted there) or already recorded
            seen.add(_vkey(d))
            extra.append(_with_context(d, vplan, False))
    return final + extra


def record_all_decisions(session, final_idx: int) -> list[dict]:
    """record_decisions(session, final_idx, scope="all"): the complete ledger (selected and not selected)."""
    return record_decisions(session, final_idx, scope="all")


# ===================================================================================================== predicates
def _centres(dr) -> dict:
    return {n: d.center() for n, d in dr.devices.items()}


def _pitch(cen: dict, unit: float) -> float:
    from ..fidelity import pitch

    return pitch(cen, fallback=6.0 * (unit or 10.0))


def _ranks(cen: dict, axis: int, tol: float) -> dict:
    from ..fidelity import cluster_ranks

    return cluster_ranks({n: c[axis] for n, c in cen.items()}, tol)


def _sign(x) -> int:
    return (x > 0) - (x < 0)


def _targets(dec: dict) -> dict:
    """The row / col targets a row / col decision is judged against (its own target included)."""
    t = {str(k): int(v) for k, v in (dec.get("targets") or {}).items()}
    t[str(dec.get("subject"))] = int(dec.get("value"))
    return t


def _names(dec: dict) -> tuple:
    """(devices, nets) a decision refers to (netlist names)."""
    kind, subj, val = dec.get("kind"), dec.get("subject"), dec.get("value")
    if kind == "relation":
        a, b, _ = str(subj).split("|")
        return [a, b], []
    if kind == "pair":
        return str(subj).split("|"), []
    if kind in ("row", "col", "orient"):
        return [str(subj)], []
    if kind == "group":
        return list(val or []), []
    if kind == "block_order":
        return [d for b in (val.get("blocks") or {}).values() for d in b], []
    if kind in ("label", "port_side"):
        return [], [str(subj)]
    return [], []


def _present(dec: dict, dr, dm, nm) -> bool:
    devs, nets = _names(dec)
    if any(dm(d) not in dr.devices for d in devs):
        return False
    if dec.get("kind") == "label":
        return all(nm(n) in dr.nets() or nm(n) in {lab.net for lab in dr.labels} for n in nets)
    if dec.get("kind") == "port_side":
        return all(any(lab.kind == "port" and lab.net == nm(n) for lab in dr.labels) for n in nets)
    if dec.get("kind") == "block_order" and not devs:
        return False
    return True


def check_decision(dec: dict, dr, dev_map: dict | None = None, net_map: dict | None = None):
    """Does drawing `dr` satisfy the decision? True / False, or None when it cannot be checked (a name missing from
    the drawing, an edit operation, an unknown kind). Names are translated by dev_map / net_map first."""
    from ..drawing import label_nets, orientation_descriptor

    dm = (lambda n: (dev_map or {}).get(n, n))
    nm = (lambda n: (net_map or {}).get(n, n))
    kind, subj, val = dec.get("kind"), dec.get("subject"), dec.get("value")
    cen = _centres(dr)
    if not cen:
        return None
    p = _pitch(cen, dr.unit)
    tol = TIE * p
    if kind == "relation":
        a, b, _axis = str(subj).split("|")
        a, b = dm(a), dm(b)
        if a not in cen or b not in cen:
            return None
        (xa, ya), (xb, yb) = cen[a], cen[b]
        dx, dy = xb - xa, yb - ya
        return {"left_of": dx > tol, "right_of": dx < -tol, "same_col": abs(dx) <= tol,
                "above": dy > tol, "below": dy < -tol, "same_row": abs(dy) <= tol}.get(val)
    if kind in ("row", "col"):
        d = dm(subj)
        if d not in cen:
            return None
        rk = _ranks(cen, 1 if kind == "row" else 0, tol)
        tg = {dm(k): v for k, v in _targets(dec).items() if dm(k) in cen}
        want = int(val)
        others = [e for e in tg if e != d]
        if others:          # relative to the other targets, as ops.adherence / annotate_adherence
            return all(_sign(rk[d] - rk[e]) == _sign(want - tg[e]) for e in others)
        return rk[d] == want
    if kind == "pair":
        a, b = (dm(x) for x in str(subj).split("|"))
        if a not in cen or b not in cen:
            return None
        dx, dy = cen[b][0] - cen[a][0], cen[b][1] - cen[a][1]
        ga = orientation_descriptor(dr.devices[a]).get("gate")
        gb = orientation_descriptor(dr.devices[b]).get("gate")
        ok = abs(dy) <= tol and abs(dx) > tol and (ga is None or gb is None or ga != gb)
        return ok == bool(val)
    if kind == "group":
        devs = [dm(x) for x in (val or [])]
        if not devs or any(x not in cen for x in devs):
            return None
        xs, ys = [cen[x][0] for x in devs], [cen[x][1] for x in devs]
        x0, x1, y0, y1 = min(xs) - 0.25 * p, max(xs) + 0.25 * p, min(ys) - 0.25 * p, max(ys) + 0.25 * p
        return not any(x0 <= c[0] <= x1 and y0 <= c[1] <= y1 for n, c in cen.items() if n not in devs)
    if kind == "block_order":
        order, blocks = val.get("order") or [], val.get("blocks") or {}
        mx = []
        for b in order:
            devs = [dm(x) for x in blocks.get(b) or [] if dm(x) in cen]
            if not devs:
                return None
            mx.append(sum(cen[x][0] for x in devs) / len(devs))
        return all(mx[i] < mx[i + 1] for i in range(len(mx) - 1))
    if kind == "label":
        n = nm(subj)
        if n not in dr.nets() and n not in {lab.net for lab in dr.labels}:
            return None
        return (n in label_nets(dr)) == bool(val)
    if kind == "orient":
        d = dr.devices.get(dm(subj))
        if d is None:
            return None
        od = orientation_descriptor(d)
        res = []
        if "gate" in val:
            if od.get("gate") not in ("L", "R"):
                return None
            res.append(od["gate"] == val["gate"])
        if "flip_v" in val:
            normal = "D" if d.kind in ("pmos", "pnp") else "U"
            if od.get("drain") not in ("U", "D"):
                return None
            res.append((od["drain"] != normal) == bool(val["flip_v"]))
        return all(res) if res else None
    if kind == "port_side":
        n = nm(subj)
        labs = [lab for lab in dr.labels if lab.kind == "port" and lab.net == n]
        if not labs:
            return None
        xs, ys = [c[0] for c in cen.values()], [c[1] for c in cen.values()]
        X0, X1, Y0, Y1 = min(xs), max(xs), min(ys), max(ys)
        w, h = X1 - X0, Y1 - Y0
        if w < p:
            X0, w = (X0 + X1) / 2 - p / 2, p
        if h < p:
            Y0, h = (Y0 + Y1) / 2 - p / 2, p
        sides = set()
        for lab in labs:
            u, v = (lab.x - X0) / w, (lab.y - Y0) / h
            cand = [(SIDE_LO - u, "L")] if u <= SIDE_LO else []
            cand += [(u - SIDE_HI, "R")] if u >= SIDE_HI else []
            cand += [(SIDE_LO - v, "T")] if v <= SIDE_LO else []
            cand += [(v - SIDE_HI, "B")] if v >= SIDE_HI else []
            sides.add(max(cand)[1] if cand else "I")
        return val in sides
    return None


def decision_plan(dec: dict) -> dict | None:
    """The engine plan that states a decision (for ops.adherence): one decision, except row / col, whose plan holds
    every target it is judged against (the readback judges slot targets relative to each other). None when a plan
    cannot express it."""
    kind, subj, val = dec.get("kind"), dec.get("subject"), dec.get("value")
    if kind == "relation":
        a, b, _ = str(subj).split("|")
        return {"relations": [[a, val, b]]}
    if kind == "row":
        return {"rows": _targets(dec)}
    if kind == "col":
        return {"cols": _targets(dec)}
    if kind == "pair" and val is True:
        return {"pairs": [str(subj).split("|")]}
    if kind == "group":
        return {"blocks": [{"name": subj, "devices": list(val)}]}
    if kind == "block_order":
        return {"blocks": [{"name": n, "devices": list(d)} for n, d in (val.get("blocks") or {}).items()],
                "block_order": list(val.get("order") or [])}
    if kind == "label" and val is True:
        return {"label_nets": [subj]}
    if kind == "label" and val is False:
        return {"wire_nets": [subj]}
    if kind == "orient":
        return {"orient": {subj: dict(val)}}
    if kind == "port_side":
        return {"port_side": {subj: val}}
    return None


def _translate_plan(plan: dict, dev_map: dict | None, net_map: dict | None) -> dict:
    if not dev_map and not net_map:
        return plan
    dm = (lambda n: (dev_map or {}).get(n, n))
    nm = (lambda n: (net_map or {}).get(n, n))
    out = {}
    for k, v in plan.items():
        if k == "relations":
            out[k] = [[dm(r[0]), r[1], dm(r[2]), *r[3:]] for r in v]
        elif k in ("rows", "cols", "orient"):
            out[k] = {dm(d): x for d, x in v.items()}
        elif k == "blocks":
            out[k] = [{"name": b["name"], "devices": [dm(d) for d in b["devices"]]} for b in v]
        elif k == "pairs":
            out[k] = [[dm(d) for d in pr] for pr in v]
        elif k in ("label_nets", "wire_nets"):
            out[k] = [nm(n) for n in v]
        elif k == "port_side":
            out[k] = {nm(n): s for n, s in v.items()}
        else:
            out[k] = v
    return out


def _adherence_fn():
    try:
        import importlib

        return getattr(importlib.import_module(f"{__package__}.ops"), "adherence", None)
    except ImportError:
        return None


def _entry_bit(rows, dec: dict, dm) -> object:
    """The readback's verdict for `dec` among the entries of its plan: for row / col the entry of the subject
    device; otherwise all entries together."""
    def bit(r):
        return r.get("honoured") if isinstance(r, dict) else getattr(r, "honoured", None)

    def decision(r):
        return (r.get("decision") if isinstance(r, dict) else getattr(r, "decision", None)) or {}
    rows = list(rows or [])
    if dec.get("kind") in ("row", "col"):
        d = dm(str(dec.get("subject")))
        mine = [r for r in rows if isinstance(decision(r), dict) and decision(r).get("dev") == d
                and decision(r).get("type", dec["kind"]) == dec["kind"]]
        if len(rows) == 1 and not mine:
            mine = rows
        bits = [bit(r) for r in mine]
    else:
        bits = [bit(r) for r in rows]
    if bits and all(isinstance(b, bool) for b in bits):
        return all(bits)
    return None


def judge(dec: dict, dr, dev_map=None, net_map=None, adherence=None) -> tuple:
    """(bit, checker) for one decision on one drawing: None when the decision's names are not in the drawing;
    otherwise ops.adherence on the decision's plan when it gives a boolean verdict, else this module's predicate."""
    dm = (lambda n: (dev_map or {}).get(n, n))
    nm = (lambda n: (net_map or {}).get(n, n))
    if dec.get("kind") == "edit" or not _present(dec, dr, dm, nm):
        return None, "own"
    if adherence is not None:
        plan = decision_plan(dec)
        if plan is not None:
            try:
                b = _entry_bit(adherence(_translate_plan(plan, dev_map, net_map), dr), dec, dm)
            except Exception:  # noqa: BLE001 - a failing readback falls back to the own predicate
                b = None
            if b is not None:
                return b, "ops.adherence"
    return check_decision(dec, dr, dev_map, net_map), "own"


def evaluate_ledger(decisions: list, delivered, reference, *, dev_map: dict | None = None,
                    net_map: dict | None = None, baselines: dict | None = None, use_adherence: bool = True) -> dict:
    """Per decision: honoured (on the delivered drawing) and correct (the same predicate on the reference drawing,
    names translated by dev_map / net_map); the 2x2 summary per source and per actor (with not_selected: decisions
    made in versions that were not delivered, and how many of them were correct); for decisions that override the
    proposal, whether the proposal's value was correct (LLM value relative to the prior); and, with `baselines`
    ({name: Drawing}, e.g. the rules and prior drawings), whether each baseline drawing also satisfies the decision.
    Row / col decisions without `targets` are judged against the other row (col) decisions of the list that have
    none either (one plan, as the readback). Evaluation time only: the reference never reaches a generator."""
    adh = _adherence_fn() if use_adherence else None
    pooled = {}                                    # kind -> {subject: value} of row / col decisions without targets
    for dec in decisions:
        if dec.get("kind") in ("row", "col") and "targets" not in dec:
            pooled.setdefault(dec["kind"], {}).setdefault(str(dec["subject"]), int(dec["value"]))
    rows = []
    for dec in decisions:
        dj = dec
        if dec.get("kind") in ("row", "col") and "targets" not in dec:
            dj = {**dec, "targets": pooled.get(dec["kind"], {})}
        h, hc = judge(dj, delivered, adherence=adh)
        c, cc = judge(dj, reference, dev_map, net_map, adherence=adh)
        row = {**dec, "honoured": h, "correct": c, "checker": hc if hc == cc else f"{hc}/{cc}"}
        if h is not None and c is not None:
            row["cell"] = CELLS[(bool(h), bool(c))]
            row["remedy"] = REMEDY[row["cell"]]
        if "prior_value" in dec:
            alt = {**dj, "value": dec["prior_value"]}
            row["prior_correct"], _ = judge(alt, reference, dev_map, net_map, adherence=adh)
        if baselines:
            row["baseline_honoured"] = {n: judge(dj, d, adherence=adh)[0] for n, d in baselines.items()}
        rows.append(row)

    def table(key) -> dict:
        out: dict = {}
        for r in rows:
            t = out.setdefault(r.get(key) or "?", {**{c: 0 for c in REMEDY}, "unchecked": 0, "n": 0,
                                                    "not_selected": 0, "not_selected_correct": 0})
            t["n"] += 1
            t[r.get("cell", "unchecked")] += 1
            if r.get("in_final") is False:
                t["not_selected"] += 1
                t["not_selected_correct"] += 1 if r.get("correct") is True else 0
        for t in out.values():
            checked = t["n"] - t["unchecked"]
            t["honoured_rate"] = round((t["honoured_correct"] + t["honoured_wrong"]) / checked, 4) if checked else None
            t["correct_rate"] = round((t["honoured_correct"] + t["unhonoured_correct"]) / checked, 4) \
                if checked else None
        return out

    over = [r for r in rows if "prior_value" in r and r.get("correct") is not None
            and r.get("prior_correct") is not None]
    overrides = {"n": len(over),
                 "better": sum(1 for r in over if r["correct"] and not r["prior_correct"]),
                 "worse": sum(1 for r in over if not r["correct"] and r["prior_correct"]),
                 "both_correct": sum(1 for r in over if r["correct"] and r["prior_correct"]),
                 "both_wrong": sum(1 for r in over if not r["correct"] and not r["prior_correct"])}
    return {"decisions": rows, "by_source": table("source"), "by_actor": table("actor"), "overrides": overrides,
            "remedies": dict(REMEDY)}


__all__ = [
    "CELLS",
    "PLAN_KEYS",
    "REMEDY",
    "check_decision",
    "decision_plan",
    "evaluate_ledger",
    "judge",
    "lineage",
    "op_keys",
    "plan_decisions",
    "record_all_decisions",
    "record_decisions",
]
