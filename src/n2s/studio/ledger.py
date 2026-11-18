"""Decision ledger (round 7, LLM_DESIGN.md section 1): every decision traced to the delivered drawing.

    decisions = record_decisions(session, final_idx)
        one record per decision in effect in the final version, from the plans and operations along its lineage:
        {source: rules | prior | llm | op (| random | oracle for control and evaluation arms), kind, subject, value,
         version (where it was introduced), actor, tool, prior_value (when it overrides the proposal)}
    table = evaluate_ledger(decisions, delivered_drawing, reference_drawing)      (evaluation time only)
        per decision: honoured (the delivered drawing satisfies it) and correct (the official drawing satisfies it),
        by n2s.studio.ops.adherence when available, else by this module's own predicate - the same predicate for
        both bits; plus the 2x2 summary (honoured x correct) per source and per actor.

Decision kinds and their predicates (device centres; tie = 0.35 x the drawing's own device pitch, as the DF metric):
  relation    subject "a|b|x" or "a|b|y" (a < b), value left_of / right_of / same_col or above / below / same_row
              (a's position relative to b, y down)
  row, col    subject device, value the soft slot index; predicate: the device's row / column rank (clustered)
  group       subject block name, value its devices; predicate: all present and no other device centre inside
              their centre box
  block_order subject "blocks", value {order, blocks}; predicate: block centres strictly left to right in that order
  label       subject net, value True (drawn as labels) / False (one wire tree); predicate: n2s.drawing.label_nets
  orient      subject device, value {gate: L|R, flip_v}; predicate: n2s.drawing.orientation_descriptor (normal drain
              direction: NMOS/NPN up, PMOS/PNP down; flip_v reverses it)
  port_side   subject net, value L|R|T|B; predicate: the side of the net's port label on the device-centre extent
  edit        an editor operation (move, flip, ...): recorded, not checkable (honoured / correct None)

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


# ===================================================================================================== decisions
def _key(kind: str, subject) -> tuple:
    return (kind, subject)


def plan_decisions(plan: dict | None) -> dict:
    """{(kind, subject): value} of an engine plan (see the module docstring)."""
    out: dict = {}
    p = plan or {}
    for r in p.get("relations") or []:
        if len(r) < 3 or r[1] not in INV:
            continue
        a, op, b = str(r[0]), r[1], str(r[2])
        if b < a:
            a, b, op = b, a, INV[op]
        out[_key("relation", f"{a}|{b}|{AXIS[op]}")] = op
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


def record_decisions(session, final_idx: int) -> list[dict]:
    """The decisions in effect in version `final_idx`, attributed to their source (module docstring). Reads the
    workbench's provenance (<out>/provenance.jsonl) and the proposal (<out>/proposal.json)."""
    out = Path(session.out)
    prov = {r["version"]: r for r in _read_jsonl(out / "provenance.jsonl") if isinstance(r.get("version"), int)}
    proposal = None
    if (out / "proposal.json").exists():
        try:
            proposal = json.loads((out / "proposal.json").read_text(encoding="utf-8"))
        except ValueError:
            proposal = None
    prop = plan_decisions(proposal_plan(proposal)) if proposal else {}
    current: dict = {}
    edits: list = []
    for v in lineage(session, final_idx):
        p = prov.get(v.idx, {})
        tool = p.get("tool")
        actor = p.get("actor") or ("rules" if v.tag == "rules" else "unknown")
        if v.source == "engine" and v.plan is not None:
            new = {}
            for key, val in plan_decisions(v.plan).items():
                if key in current and current[key]["value"] == val:
                    new[key] = current[key]
                    continue
                if tool in ("apply_ops", "edit_tcl"):
                    src = "op"
                elif key in prop and prop[key] == val and actor != "rules":
                    src = "prior"
                elif actor == "rules" or v.tag == "rules":
                    src = "rules"
                elif actor in ("llm", "agent", "cli", "unknown"):
                    src = "llm"
                else:
                    src = actor                          # prior / random / oracle / selection ...
                d = {"source": src, "kind": key[0], "subject": key[1], "value": val, "version": v.idx,
                     "actor": actor, "tool": tool}
                if key in prop and prop[key] != val:
                    d["prior_value"] = prop[key]
                new[key] = d
            current, edits = new, []                     # a redraw replaces every earlier drawing edit
        else:
            for o in (p.get("ops") or v.ops or []):
                if isinstance(o, dict):
                    edits.append({"source": "op", "kind": "edit", "subject": _edit_subject(o), "value": o,
                                  "version": v.idx, "actor": actor, "tool": tool})
    return sorted(current.values(), key=lambda d: (d["kind"], str(d["subject"]))) + edits


# ===================================================================================================== predicates
def _centres(dr) -> dict:
    return {n: d.center() for n, d in dr.devices.items()}


def _pitch(cen: dict, unit: float) -> float:
    from ..fidelity import pitch

    return pitch(cen, fallback=6.0 * (unit or 10.0))


def _ranks(cen: dict, axis: int, tol: float) -> dict:
    from ..fidelity import cluster_ranks

    return cluster_ranks({n: c[axis] for n, c in cen.items()}, tol)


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
        return _ranks(cen, 1 if kind == "row" else 0, tol).get(d) == val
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
    """The one-decision engine plan of a decision (for ops.adherence); None when a plan cannot express it."""
    kind, subj, val = dec.get("kind"), dec.get("subject"), dec.get("value")
    if kind == "relation":
        a, b, _ = str(subj).split("|")
        return {"relations": [[a, val, b]]}
    if kind == "row":
        return {"rows": {subj: val}}
    if kind == "col":
        return {"cols": {subj: val}}
    if kind == "group":
        return {"blocks": [{"name": subj, "devices": list(val)}]}
    if kind == "block_order":
        return {"blocks": [{"name": n, "devices": list(d)} for n, d in (val.get("blocks") or {}).items()],
                "block_order": list(val.get("order") or [])}
    if kind == "label" and val is True:
        return {"label_nets": [subj]}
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
        elif k == "label_nets":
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


def judge(dec: dict, dr, dev_map=None, net_map=None, adherence=None) -> tuple:
    """(bit, checker) for one decision on one drawing: ops.adherence on the one-decision plan when it gives a
    boolean verdict, else this module's predicate."""
    if adherence is not None:
        plan = decision_plan(dec)
        if plan is not None:
            try:
                rows = adherence(_translate_plan(plan, dev_map, net_map), dr)
                bits = [r.get("honoured") if isinstance(r, dict) else getattr(r, "honoured", None) for r in rows or []]
            except Exception:  # noqa: BLE001 - a failing readback falls back to the own predicate
                bits = []
            if bits and all(isinstance(b, bool) for b in bits):
                return all(bits), "ops.adherence"
    return check_decision(dec, dr, dev_map, net_map), "own"


def evaluate_ledger(decisions: list, delivered, reference, *, dev_map: dict | None = None,
                    net_map: dict | None = None, baselines: dict | None = None, use_adherence: bool = True) -> dict:
    """Per decision: honoured (on the delivered drawing) and correct (the same predicate on the reference drawing,
    names translated by dev_map / net_map); the 2x2 summary per source and per actor; for decisions that override
    the proposal, whether the proposal's value was correct (LLM value relative to the prior); and, with `baselines`
    ({name: Drawing}, e.g. the rules and prior drawings), whether each baseline drawing also satisfies the decision.
    Evaluation time only: the reference never reaches a generator."""
    adh = _adherence_fn() if use_adherence else None
    rows = []
    for dec in decisions:
        h, hc = judge(dec, delivered, adherence=adh)
        c, cc = judge(dec, reference, dev_map, net_map, adherence=adh)
        row = {**dec, "honoured": h, "correct": c, "checker": hc if hc == cc else f"{hc}/{cc}"}
        if h is not None and c is not None:
            row["cell"] = CELLS[(bool(h), bool(c))]
            row["remedy"] = REMEDY[row["cell"]]
        if "prior_value" in dec:
            alt = {**dec, "value": dec["prior_value"]}
            row["prior_correct"], _ = judge(alt, reference, dev_map, net_map, adherence=adh)
        if baselines:
            row["baseline_honoured"] = {n: judge(dec, d, adherence=adh)[0] for n, d in baselines.items()}
        rows.append(row)

    def table(key) -> dict:
        out: dict = {}
        for r in rows:
            t = out.setdefault(r.get(key) or "?", {**{c: 0 for c in REMEDY}, "unchecked": 0, "n": 0})
            t["n"] += 1
            t[r.get("cell", "unchecked")] += 1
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
    "plan_decisions",
    "record_decisions",
]
