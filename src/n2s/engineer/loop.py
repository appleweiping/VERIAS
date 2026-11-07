"""The engineering loop and its arms (round 6). One loop, one engine, one checker for every arm; arms differ only in
where the first plan comes from and what the reviewer may see or do, so their differences are attributable.

  rules        rule-based designer search (round-4 production), no model                       [engineering]
  rules_x2     the same search with twice the candidate budget                                  [more search]
  rules_fix    rules + deterministic house-rule repair rounds (no model)                        [engineering repair]
  plan         model floor plan from the analysis brief, drawn once                             [model planning]
  plan_loop    plan + review rounds (model sees the saved drawing and the checks, revises)      [model + closed loop]
  review       rules draft + model review rounds (model edits the engine's plan)                [model review only]
Ablations of plan_loop: plan_loop_noimg (no picture), plan_loop_norules (no house rules), plan_loop_nobrief (raw
netlist only, no analysis brief), plan_loop_last (deliver the model's last version instead of the best-scored one),
plan_loop_tcl (editor-script edits allowed besides plan revisions).
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, replace
from pathlib import Path


@dataclass
class Arm:
    name: str
    start: str = "rules"              # rules | model
    rounds: int = 0                   # review rounds after the first drawing
    reviewer: str = "none"            # none | model | autofix
    image: bool = True
    rules: bool = True
    brief: bool = True
    tcl: bool = False
    selection: str = "best"
    budget_scale: float = 1.0
    draft_hint: bool = False          # model plan request also sees the engine draft


ARMS = {
    "rules": Arm("rules"),
    "rules_x2": Arm("rules_x2", budget_scale=2.0),
    "rules_fix": Arm("rules_fix", rounds=3, reviewer="autofix"),
    "plan": Arm("plan", start="model"),
    "plan_loop": Arm("plan_loop", start="model", rounds=3, reviewer="model"),
    "review": Arm("review", start="rules", rounds=3, reviewer="model"),
    "plan_loop_noimg": Arm("plan_loop_noimg", start="model", rounds=3, reviewer="model", image=False),
    "plan_loop_norules": Arm("plan_loop_norules", start="model", rounds=3, reviewer="model", rules=False),
    "plan_loop_nobrief": Arm("plan_loop_nobrief", start="model", rounds=3, reviewer="model", brief=False),
    "plan_loop_last": Arm("plan_loop_last", start="model", rounds=3, reviewer="model", selection="last"),
    "plan_loop_tcl": Arm("plan_loop_tcl", start="model", rounds=3, reviewer="model", tcl=True),
}


def _budget(scale: float):
    from .engine import R3B_BUDGET
    if scale == 1.0:
        return None
    b = dict(R3B_BUDGET)
    b["target"] = int(round(b["target"] * scale))
    b["max_attempts"] = int(round(b["max_attempts"] * scale))
    b["max_seconds"] = int(round(b["max_seconds"] * scale))
    return b


def _plan_of_draft(d):
    from .plan import from_placement
    return from_placement(d.pl, d.labels, {n: ("left" if s == "L" else "right") for n, s in d.port_sides.items()},
                          source="rules")


def geometry_text(sch_path, limit: int = 400) -> str:
    from ..xs.read import read_sch
    doc = read_sch(sch_path)
    L = ["instances: name symbol origin(x,y) flip bbox pins"]
    for i in doc.insts:
        if i.type in ("annotation",):
            continue
        b = i.bbox()
        pins = " ".join(f"{k}=({p[0]:g},{p[1]:g})" for k, p in i.pins().items())
        L.append(f"{i.name} {i.sym} ({i.x:g},{i.y:g}) flip={i.flip} bbox=({b[0]:g},{b[1]:g},{b[2]:g},{b[3]:g}) {pins}"
                 + (f" lab={i.props['lab']}" if "lab" in i.props else ""))
    L.append("wires: x1 y1 x2 y2")
    for w in doc.wires:
        L.append(f"{w.x1:g} {w.y1:g} {w.x2:g} {w.y2:g}")
    return "\n".join(L[:limit])


def _call(s, client, req, kind):
    t0 = time.perf_counter()
    r = client.complete(req)
    rec = {"kind": kind, "tag": req.tag, "ok": r.ok, "error": r.error, "usage": r.usage, "cost_usd": r.cost_usd,
           "latency_s": round(r.latency_s, 2), "cached": r.cached, "wall_s": round(time.perf_counter() - t0, 2)}
    s.model_calls.append(rec)
    k = len(s.model_calls)
    cd = s.out / "model"
    cd.mkdir(exist_ok=True)
    (cd / f"{k:02d}_{kind}_request.md").write_text(req.messages[-1].text, encoding="utf-8")
    (cd / f"{k:02d}_{kind}_reply.txt").write_text(r.text or "", encoding="utf-8")
    if k == 1:
        (cd / "system.md").write_text(req.system, encoding="utf-8")
    return r


# ---------------------------------------------------------------------------------------------- autofix (no model)
def autofix(plan, v, facts, c):
    """Deterministic house-rule repairs of a plan from the findings of version v. Returns (plan, actions)."""
    from .plan import validate
    p = plan.copy()
    acts = []
    by = {d.name.lower(): d.name for d in c.devices}
    F = v.review.get("findings", [])
    for f in F:
        if f["rule"] == "R3" and "mirror images" in f["msg"] and len(f["where"]) == 2:
            a, b = (by.get(x, x) for x in f["where"])
            ea, eb = p.devices.get(a), p.devices.get(b)
            if ea and eb:
                left, right = (a, b) if ea["col"] <= eb["col"] else (b, a)
                g = p.devices[left].get("gate", "left")
                p.devices[right]["gate"] = "left" if g == "right" else "right"
                acts.append(f"mirror {right} against {left}")
        elif f["rule"] == "R3" and "same height" in f["msg"] and len(f["where"]) == 2:
            a, b = (by.get(x, x) for x in f["where"])
            if a in p.devices and b in p.devices:
                r = min(p.devices[a]["row"], p.devices[b]["row"])
                for x in (a, b):
                    p.devices[x]["row"] = r
                acts.append(f"put {a},{b} in row {r}")
        elif f["rule"] == "R4" and len(f["where"]) == 2:
            lo, up = f["where"]
            lo, up = by.get(lo, lo), by.get(up, up)
            if lo in p.devices and up in p.devices:
                col = p.devices[lo]["col"]
                occ = {(e["col"], e["row"]) for d, e in p.devices.items() if d != up}
                if (col, p.devices[up]["row"]) not in occ:
                    p.devices[up]["col"] = col
                    acts.append(f"align cascode {up} over {lo} (col {col})")
        elif f["rule"] == "R2" and "inside the drawing" in f["msg"] and f["where"]:
            n = f["where"][0]
            xs = [e["col"] for e in p.devices.values()]
            mid = (min(xs) + max(xs)) / 2 if xs else 0
            ds = [d.name for d in c.devices if n in d.pins.values() and d.name in p.devices]
            cx = sum(p.devices[d]["col"] for d in ds) / len(ds) if ds else mid
            side = "left" if cx <= mid else "right"
            if p.ports.get(n) != side:
                p.ports[n] = side
                acts.append(f"port {n} to the {side} edge")
        elif f["rule"] == "R6" and f["where"]:
            n = f["where"][0]
            if n in p.labels:
                p.labels.remove(n)
                acts.append(f"draw {n} as a wire")
    q = validate(p.to_dict(), c, rails=facts.get("supply", []) + facts.get("ground", []), source="autofix")
    return q, acts


# ---------------------------------------------------------------------------------------------- the loop
def run(deck, out_dir, arm: str | Arm, client=None, cid: str | None = None, seed: int = 0, log=print,
        engine=None, workdir=None, c_ref=None, cell: str | None = None) -> dict:
    from ..model.base import Message, ModelRequest
    from .plan import grid_text, validate
    from .prompts import plan_request, review_request, system_prompt
    from .session import Session
    a = ARMS[arm] if isinstance(arm, str) else arm
    if (a.start == "model" or a.reviewer == "model") and client is None:
        raise ValueError(f"arm {a.name} needs a model client")
    s = Session(deck, out_dir, cid, a.name, seed=seed, engine=engine, workdir=workdir, c_ref=c_ref, cell=cell)
    sysp = system_prompt(rules=a.rules, tcl=a.tcl)
    rails = s.facts.get("supply", []) + s.facts.get("ground", [])
    understanding = None
    cur_plan = None
    draft0 = None
    try:
        if a.start == "rules" or a.draft_hint:
            draft0 = s.eng.rules_draft(budget=_budget(a.budget_scale))
            cur_plan = _plan_of_draft(draft0)
            if a.start == "rules":
                v = s.from_draft(draft0, "rules", plan=cur_plan)
                log(f"[{s.cid}/{a.name}] rules: ok={v.electrical_ok} score={v.score}")
        if a.start == "model":
            req = ModelRequest(system=sysp, messages=[Message("user", plan_request(
                s.cid, s.brief_text, draft_grid=grid_text(cur_plan, s.eng.c) if (a.draft_hint and cur_plan) else None,
                with_brief=a.brief, netlist_text=s.netlist_text))], tag=f"plan:{s.cid}:{a.name}")
            r = _call(s, client, req, "plan")
            if not r.ok or not isinstance((r.data or {}).get("plan"), dict):
                log(f"[{s.cid}/{a.name}] plan call failed: {r.error}")
                s.events.append({"plan_failed": r.error})
                draft0 = draft0 or s.eng.rules_draft()
                cur_plan = _plan_of_draft(draft0)
                v = s.from_draft(draft0, "rules_fallback", plan=cur_plan)
            else:
                understanding = r.data.get("understanding")
                (s.out / "understanding.json").write_text(json.dumps(understanding, indent=1), encoding="utf-8")
                cur_plan = validate(r.data["plan"], s.eng.c, rails=rails, source="model")
                d = s.eng.draw_plan(cur_plan)
                v = s.from_draft(d, "plan", plan=cur_plan)
                log(f"[{s.cid}/{a.name}] plan: ok={v.electrical_ok} score={v.score} repairs={len(cur_plan.repairs)} "
                    f"fidelity={d.fidelity.get('honoured')}")
        cur = s.versions[-1]
        for k in range(1, a.rounds + 1):
            if a.reviewer == "autofix":
                newp, acts = autofix(cur.plan or cur_plan, cur, s.facts, s.eng.c)
                if not acts:
                    s.events.append({"autofix_round": k, "actions": []})
                    break
                d = s.eng.draw_plan(newp)
                cur = s.from_draft(d, f"fix{k}", plan=newp)
                s.events.append({"autofix_round": k, "actions": acts})
                log(f"[{s.cid}/{a.name}] fix{k}: {len(acts)} actions ok={cur.electrical_ok} score={cur.score}")
                continue
            from .checks import findings_text
            hist = [f"v{x.idx} {x.tag}: score {x.score}, electrical {'exact' if x.electrical_ok else 'FAIL'}"
                    for x in s.versions]
            p = cur.plan or cur_plan
            txt = review_request(s.cid, k, a.rounds, cur.lvs.get("summary", "?"), findings_text(cur.review)
                                 if cur.review else cur.error, grid_text(p, s.eng.c), p.to_json(), cur.fidelity,
                                 hist, image=a.image, tcl=a.tcl,
                                 geometry=geometry_text(cur.sch) if a.tcl else "",
                                 brief_text=("## Circuit (for reference)\n" + s.brief_text) if k == 1 else "")
            req = ModelRequest(system=sysp, messages=[Message("user", txt, images=[str(cur.png)] if a.image else [])],
                               tag=f"review{k}:{s.cid}:{a.name}")
            r = _call(s, client, req, f"review{k}")
            if not r.ok:
                log(f"[{s.cid}/{a.name}] review {k} failed: {r.error}")
                break
            act = (r.data or {}).get("action")
            s.events.append({"review_round": k, "action": act, "problems": (r.data or {}).get("problems", [])[:12]})
            if act == "accept":
                log(f"[{s.cid}/{a.name}] review {k}: accept")
                break
            if act == "edit" and a.tcl and (r.data or {}).get("tcl"):
                cur = s.from_tcl(r.data["tcl"], f"edit{k}", base=cur)
            elif act in ("revise", "edit") and isinstance((r.data or {}).get("plan"), dict):
                newp = validate(r.data["plan"], s.eng.c, rails=rails, source="model")
                d = s.eng.draw_plan(newp)
                cur = s.from_draft(d, f"rev{k}", plan=newp)
            else:
                log(f"[{s.cid}/{a.name}] review {k}: unusable action {act!r}")
                break
            log(f"[{s.cid}/{a.name}] review {k}: {act} ok={cur.electrical_ok} score={cur.score}")
        rec = s.finalize(a.selection, extra={"arm_cfg": a.__dict__, "understanding": understanding})
    finally:
        s.close()
    return rec


__all__ = ["Arm", "ARMS", "run", "autofix", "geometry_text"]
