"""Drivers of the studio (round 7): who calls the workbench tools, and how a version is selected.

All drivers use the same Workbench (n2s.studio.tools), the same prompts (n2s.studio.prompts), the same gate and the
same selection, so arms differ only in who decides:

  run_fixed(session, client, arm, budget)       the framework calls the model at fixed steps
      rules         the engine's defaults (empty plan)                                    no model
      prior         the learned prior's proposal                                         no model
      prior_bon[k]  the proposal realised k times, best by the selection score            no model
                    (seeds; once a seed repeats an earlier drawing - CP-SAT solved to optimality ignores the
                    seed - the remaining candidates use jittered relation weights, dropping more low-weight
                    relations after every further repeat; every candidate's seed, jitter, sha and duplicate status
                    is recorded, and every run record has n_distinct, the number of distinct drawings)
      llm_plan      prior + one model call returning plan edits (as plan operations)
      llm_loop      llm_plan + up to 2 look -> fix rounds (picture + findings -> operations)
      random_edits  control: prior + the same number of random plan edits as llm_plan (n_edits)
      (oracle is evaluation-only and run by the harness, never here)
  run_agent_api(session, client, budget)        a model with native tool calling drives the tools itself
  run_agent_claude_code(deck, out, budget, profile)
                                                Claude Code (`claude -p`) drives the tools of the MCP server
                                                (n2s.studio.mcp_server) through n2s.model's ClaudeCodeClient

Model replies of the fixed driver are JSON objects parsed strictly: exact keys, known operations, arguments valid
against the operation schemas. An unusable reply gets one retry with the problems listed; a second failure falls
back to the proposal (no edits) and is recorded in the run record ("fallbacks").

Selection (reference-free; every version's score is recorded in <out>/selection.jsonl):
  score = drawcheck penalty (-(10 errors + warnings + 0.1 info))
        + compactness term (-mean min(|robust z|, 4) of U and strip against the dev official-drawing distributions
          in studio/knowledge/learned_conventions.json, when present, after rescaling the version to the dev median
          device pitch: engine drawings and official drawings use different symbol scales, so absolute U / NN
          numbers are not comparable; see compactness_term)
        + prior log-likelihood (mean log p of the drawing's pairwise relations under the learned prior, when loaded)
  Only deliverable versions are selectable; ties go to the earlier version.
"""
from __future__ import annotations

import copy
import json
import math
import random
import re
import sys
import tempfile
import time
from pathlib import Path

from ..model.base import Message, ModelRequest, ToolResult
from .prompts import LOOK_REQUEST, PLAN_REQUEST, RETRY, agent_task, engineer_system
from .tools import (
    REL_OPS,
    TEXT_CAP,
    Budget,
    ModuleUnavailable,
    Workbench,
    _mod,
    _spec_get,
    open_job,
    proposal_rationale,
    validate,
)

ARMS = ("rules", "prior", "prior_bon", "llm_plan", "llm_loop", "random_edits")
MODEL_ARMS = ("llm_plan", "llm_loop")
CONVENTIONS = Path(__file__).resolve().parent / "knowledge" / "learned_conventions.json"
WEIGHTS = {"drawcheck": 1.0, "compactness": 1.0, "prior_ll": 1.0}
METRIC_KEYS = {"util": "util", "strip": "strip"}       # scale-normalised version metric -> conventions entry
PITCH_KEY = "nn_med_grid"                              # the dev distribution of the device pitch (median NN, grid)
PART_PITCH_GRID = 6.0                                  # n2s.fidelity.compactness's fixed part pitch (grid units)
Z_CAP = 4.0
LOOK_ROUNDS = 2


# ===================================================================================================== selection
_CONV_CACHE: dict = {}


def load_conventions(path=None) -> dict | None:
    p = Path(path) if path else CONVENTIONS
    if not p.exists():
        return None
    key = (str(p), p.stat().st_mtime)
    if key not in _CONV_CACHE:
        try:
            _CONV_CACHE[key] = json.loads(p.read_text(encoding="utf-8"))
        except ValueError:
            _CONV_CACHE[key] = None
    return _CONV_CACHE[key]


def _robust(entry) -> tuple | None:
    """(centre, scale) of a distribution entry: {p50|median|mean, p25/p75|q25/q75|iqr|std} or a list of values."""
    if isinstance(entry, list) and entry:
        s = sorted(float(x) for x in entry)
        q = lambda f: s[min(len(s) - 1, max(0, round(f * (len(s) - 1))))]
        return q(0.5), max((q(0.75) - q(0.25)) / 1.349, 1e-6)
    if not isinstance(entry, dict):
        return None
    med = next((entry[k] for k in ("p50", "median", "q50", "mean") if isinstance(entry.get(k), (int, float))), None)
    if med is None:
        return None
    lo = next((entry[k] for k in ("p25", "q25") if isinstance(entry.get(k), (int, float))), None)
    hi = next((entry[k] for k in ("p75", "q75") if isinstance(entry.get(k), (int, float))), None)
    if lo is not None and hi is not None and hi > lo:
        sc = (hi - lo) / 1.349
    elif isinstance(entry.get("iqr"), (int, float)) and entry["iqr"] > 0:
        sc = entry["iqr"] / 1.349
    elif isinstance(entry.get("std"), (int, float)) and entry["std"] > 0:
        sc = entry["std"]
    else:
        sc = abs(med) * 0.25 or 1.0
    return float(med), float(max(sc, 1e-6))


def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def normalised_compactness(metrics: dict, conv: dict | None) -> dict | None:
    """The version's compactness after rescaling it to the dev median device pitch.

    n2s.fidelity.compactness measures U and the strip ratio with a FIXED part pitch (6 grid), and NN in grid units,
    so they depend on the symbol scale: engine drawings have a device pitch of ~14 grid, the dev official drawings
    ~6.6, and the raw numbers always sit at the far end of the dev distributions. Here the device-centre extent
    (dx, dy) is multiplied by k = (dev median NN) / (the version's NN median), i.e. the drawing is shrunk or grown
    until its own device pitch equals the typical official one, and U and the strip ratio are recomputed with the
    same fixed part pitch and padding as fidelity.compactness. What remains is scale-free: how densely the devices
    fill their box in units of their own spacing, and its aspect. NN itself equals the dev median after rescaling and
    is not scored. None without the metrics (n, dx, dy, pitch) or the dev pitch distribution."""
    m = metrics or {}
    dists = (conv or {}).get("distributions") or (conv or {}).get("compactness") or {}
    ref = _robust(dists.get(PITCH_KEY) or dists.get("pitch_grid"))
    n, dx, dy, part = m.get("n"), m.get("dx"), m.get("dy"), m.get("pitch")
    if ref is None or not all(_num(x) for x in (n, dx, dy, part)) or n < 1 or part <= 0:
        return None
    nn = m.get("nn_med")
    k = ref[0] / nn if n >= 2 and _num(nn) and nn > 0 else 1.0
    W = dx * k + 4.0 / 3.0 * part
    H = dy * k + 4.0 / 3.0 * part
    return {"scale": round(k, 4), "util": n * part * part / (W * H), "strip": max(W, H) / min(W, H),
            "nn_med": (nn * k) if _num(nn) else None}


def compactness_term(metrics: dict, conv: dict | None, detail: dict | None = None) -> float | None:
    """-mean(min(|z|, 4)) of the version's scale-normalised U and strip ratio (normalised_compactness) against the
    dev distributions; None without them. `detail` (a dict) receives the normalised values and their z."""
    if not conv:
        return None
    dists = conv.get("distributions") or conv.get("compactness") or {}
    nc = normalised_compactness(metrics, conv)
    if nc is None:
        return None
    zs = []
    for mk, ck in METRIC_KEYS.items():
        x = nc.get(mk)
        st = _robust(dists.get(ck, dists.get(mk)))
        if _num(x) and st is not None:
            z = min(abs(x - st[0]) / st[1], Z_CAP)
            zs.append(z)
            if detail is not None:
                detail[mk] = round(x, 4)
                detail["z_" + mk] = round(z, 3)
    if detail is not None:
        detail["scale"] = nc["scale"]
    return -sum(zs) / len(zs) if zs else None


def prior_ll(session, idx: int, prior) -> float | None:
    """Mean log-likelihood of the drawing's pairwise relations (x and y class per candidate pair) under the prior."""
    if prior is None or not hasattr(prior, "predict_pairs"):
        return None
    from ..prior import reference_slots, rel_labels

    cache = session.__dict__.setdefault("_studio_prior_pred", {})
    if id(prior) not in cache:
        cache[id(prior)] = prior.predict_pairs(session.circuit, session.st)
    pred = cache[id(prior)]
    if not pred:
        return None
    dr = session.drawing(idx)
    pos = reference_slots(dr, list(dr.devices))
    tot, n = 0.0, 0
    for a, b, px, py in pred:
        if a in pos and b in pos:
            xc, yc = rel_labels(pos[a], pos[b])
            tot += math.log(max(float(px[xc]), 1e-6)) + math.log(max(float(py[yc]), 1e-6))
            n += 1
    return tot / n if n else None


def score_version(session, v, prior=None, conventions=None, weights=None) -> dict:
    """The reference-free selection score of one version and its parts (None = term not available)."""
    w = {**WEIGHTS, **(weights or {})}
    f = (v.checks or {}).get("findings") or {}
    cdet: dict = {}
    parts = {"drawcheck": -(10.0 * f.get("errors", 0) + 1.0 * f.get("warnings", 0) + 0.1 * f.get("info", 0))
             if f else None,
             "compactness": compactness_term(v.metrics, conventions if conventions is not None
                                             else load_conventions(), cdet),
             "prior_ll": None}
    note = ""
    if v.deliverable and prior is not None:
        try:
            parts["prior_ll"] = prior_ll(session, v.idx, prior)
        except Exception as e:  # noqa: BLE001 - a failing term is recorded, never a crash
            note = f"prior_ll: {type(e).__name__}: {str(e)[:120]}"
    score = None
    if v.deliverable:
        score = round(sum(w[k] * p for k, p in parts.items() if p is not None), 6)
    rec = {"version": v.idx, "tag": v.tag, "deliverable": v.deliverable, "score": score,
           "parts": {k: (round(p, 6) if p is not None else None) for k, p in parts.items()}}
    if cdet:
        rec["compactness"] = cdet
    if note:
        rec["note"] = note
    return rec


def score_versions(session, prior=None, conventions=None, weights=None) -> list[dict]:
    return [score_version(session, v, prior, conventions, weights) for v in session.versions]


def record_selection(session, scores: list, selected, how: str = "selection", weights=None) -> None:
    """Append every version's score and the chosen version to <out>/selection.jsonl."""
    with (Path(session.out) / "selection.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"time": round(time.time(), 3), "selected": selected, "how": how,
                             "weights": {**WEIGHTS, **(weights or {})}, "scores": scores}, default=str) + "\n")


def select_version(session, prior=None, conventions=None, weights=None, record: bool = True):
    """The deliverable version with the best selection score (ties: the earlier one); None if none is deliverable.
    With record=True every version's score is appended to <out>/selection.jsonl."""
    scores = score_versions(session, prior, conventions, weights)
    ok = [r for r in scores if r["deliverable"] and r["score"] is not None]
    best = max(ok, key=lambda r: (r["score"], -r["version"])) if ok else None
    if record:
        record_selection(session, scores, best["version"] if best else None, "selection", weights)
    return session.versions[best["version"]] if best else None


# ===================================================================================================== model calls
def _usage_add(tot: dict, r) -> None:
    for k, v in (r.usage or {}).items():
        if isinstance(v, (int, float)):
            tot[k] = tot.get(k, 0) + v
    if r.cost_usd is not None:
        tot["cost_usd"] = round(tot.get("cost_usd", 0.0) + float(r.cost_usd), 6)


def _call_record(r, tag: str, attempt: int) -> dict:
    return {"tag": tag, "attempt": attempt, "ok": r.ok, "error": r.error, "usage": r.usage, "cost_usd": r.cost_usd,
            "latency_s": round(r.latency_s or 0.0, 3), "provider": r.provider, "model": r.model,
            "cached": r.cached, "text": (r.text or "")[:2000]}


def ask_json(client, system: str, messages: list, check, tag: str, rec: dict, retries: int = 1) -> dict | None:
    """One JSON reply: `check(data) -> problems`; an unusable reply gets `retries` retries with its problems listed.
    Every call goes into rec['model_calls'] and rec['usage']; returns the data or None."""
    msgs = list(messages)
    for attempt in range(1 + retries):
        r = client.complete(ModelRequest(system=system, messages=msgs, json_output=True, tag=tag,
                                         meta={"attempt": attempt}))
        rec.setdefault("model_calls", []).append(_call_record(r, tag, attempt))
        _usage_add(rec.setdefault("usage", {}), r)
        if r.ok and isinstance(r.data, dict):
            errs = check(r.data)
        else:
            errs = [r.error or "no JSON object in the reply"]
        if not errs:
            return r.data
        rec["model_calls"][-1]["problems"] = errs[:20]
        msgs = msgs + [Message("assistant", r.text or ""),
                       Message("user", RETRY.format(errors="\n- ".join(str(e) for e in errs[:20])))]
    return None


def _reply_problems(wb: Workbench, data: dict, key: str, kinds, extra=("notes",)) -> list[str]:
    errs = [f"unknown key '{k}' (allowed: {', '.join([key, *extra])})" for k in data if k not in (key, *extra)]
    ops = data.get(key)
    if not isinstance(ops, list):
        return errs + [f"'{key}' must be a list of operations"]
    if "done" in extra and "done" in data and not isinstance(data["done"], bool):
        errs.append("'done' must be true or false")
    if "notes" in data and not isinstance(data["notes"], str):
        errs.append("'notes' must be a string")
    try:
        errs += wb.op_problems(ops, kinds) if ops else []
    except ModuleUnavailable as e:
        errs.append(str(e))
    return errs


def _ops_help(kinds) -> str:
    try:
        specs = getattr(_mod("ops"), "OPS", {}) or {}
    except ModuleUnavailable:
        return "(operation catalogue not available)"
    L = []
    for n in sorted(specs):
        sp = specs[n]
        if _spec_get(sp, "kind") in kinds:
            sch = _spec_get(sp, "schema") or {}
            props = (sch.get("properties") or {}) if isinstance(sch, dict) else {}
            params = list(_spec_get(sp, "params") or ()) or [p for p in props if p not in ("op", "reason")]
            L.append(f"  {n}({', '.join(params)}): {_spec_get(sp, 'help') or ''}".rstrip())
    return "\n".join(L) or "(no operations)"


def _house_rules(wb: Workbench, rec: dict) -> str:
    o = wb.call("house_rules")
    if o.is_error:
        rec.setdefault("notes", []).append(f"house rules not available: {o.text[:200]}")
        return ""
    return o.text


# ===================================================================================================== fixed driver
def _parse_arm(arm: str, k: int | None):
    m = re.fullmatch(r"prior_bon(\d+)?", arm)
    if m:
        return "prior_bon", int(m.group(1) or k or 4)
    return arm, k


def random_edit_ops(session, n: int, seed: int = 0, specs=None) -> list[dict]:
    """n random plan operations with valid arguments (the matched control of llm_plan), deterministic per
    (session name, seed). Arguments are drawn from each operation's schema: device-, net- and port-named
    properties get names of this circuit, enums a member, integers a small slot index, booleans a coin."""
    from ..netlist import is_ground, is_supply

    specs = specs if specs is not None else (getattr(_mod("ops"), "OPS", {}) or {})
    rng = random.Random(f"{session.name}:{seed}")
    devs = sorted(d.name for d in session.circuit.devices)
    trans = sorted(d.name for d in session.circuit.devices if d.kind in ("nmos", "pmos", "npn", "pnp"))
    nets = sorted(x for x in session.circuit.nets() if not (is_ground(x) or is_supply(x)))
    ports = sorted(p for p in (session.circuit.ports or []) if p in nets) or nets
    pool = [x for x in ("relate", "place", "orient", "label_net", "wire_net", "port_side", "mirror_pair", "stack")
            if x in specs and _spec_get(specs[x], "kind") == "plan"]
    if not pool or len(devs) < 1:
        return []
    out, tries = [], 0
    while len(out) < n and tries < 60 * max(1, n):
        tries += 1
        name = rng.choice(pool)
        sch = _spec_get(specs[name], "schema") or {}
        props = sch.get("properties") or {} if isinstance(sch, dict) else {}
        req = list(sch.get("required") or props) if isinstance(sch, dict) else []
        # optional choices (an orient's gate side and flip) are drawn too, so the operation decides something
        req += [p for p, ps in props.items() if p not in req and p != "reason" and isinstance(ps, dict)
                and ("enum" in ps or ps.get("type") == "boolean")]
        args, used = {}, set()
        ok = True
        for p in req:
            if p == "op":
                continue
            ps = props.get(p, {})
            low = p.lower()
            if "enum" in ps:
                args[p] = rng.choice(ps["enum"])
            elif ps.get("type") == "boolean":
                args[p] = rng.random() < 0.5
            elif ps.get("type") == "integer":
                args[p] = rng.randint(0, 3)
            elif ps.get("type") == "array":
                pick = [d for d in devs if d not in used]
                if len(pick) < 2:
                    ok = False
                    break
                args[p] = rng.sample(pick, min(len(pick), rng.randint(2, 3)))
            elif low in ("net",) or low.endswith("net"):
                args[p] = rng.choice(ports if name == "port_side" else nets) if nets else None
            elif low in ("gate",):
                args[p] = rng.choice(["L", "R"])
            elif low in ("side",):
                args[p] = rng.choice(["L", "R", "T", "B"])
            elif low in ("rel", "relation", "how", "kind", "op_", "relop"):
                args[p] = rng.choice(REL_OPS)
            elif low in ("name", "group"):
                args[p] = f"g{rng.randint(1, 9)}"
            else:                                      # a device (a, b, dev, device, upper, lower, ...)
                pick = [d for d in (trans if name in ("orient", "mirror_pair") and trans else devs) if d not in used]
                if not pick:
                    ok = False
                    break
                args[p] = rng.choice(pick)
                used.add(args[p])
            if args.get(p) is None:
                ok = False
                break
        if not ok:
            continue
        op = {"op": name, **args}
        check = {k: v for k, v in op.items() if k != "op" or "op" in props}
        if isinstance(sch, dict) and sch and validate(check, sch):
            continue
        if op not in out:
            out.append(op)
    return out


def jitter_plan(plan: dict, key: str, spread: float = 0.5, drop: float = 0.25) -> dict:
    """A perturbed copy of a plan, for best-of-k search when seeds do not diversify the engine's result: every
    weighted relation's weight is multiplied by a factor in [1 - spread, 1 + spread] (rounded, at least 1), and each
    relation among the lowest-weight third is dropped with probability `drop`. Deterministic per `key`."""
    rng = random.Random(key)
    p = copy.deepcopy(plan or {})
    rels = p.get("relations") or []
    wt = lambda r: r[3] if len(r) > 3 and _num(r[3]) else None
    ws = sorted(float(wt(r)) for r in rels if wt(r) is not None)
    cut = ws[(len(ws) - 1) // 3] if ws else None
    out = []
    for r in rels:
        w = wt(r)
        if w is not None and cut is not None and w <= cut and rng.random() < drop:
            continue
        if w is not None:
            r = [r[0], r[1], r[2], max(1, int(round(float(w) * rng.uniform(1 - spread, 1 + spread))))]
        out.append(list(r))
    if rels:
        p["relations"] = out
    return p


def _new_record(session, arm: str, driver: str, budget: Budget) -> dict:
    return {"name": session.name, "arm": arm, "driver": driver, "budget": budget.to_dict(), "model_calls": [],
            "usage": {}, "fallbacks": [], "notes": [], "edits": [], "rounds": []}


def _finish(wb: Workbench, rec: dict, t0: float) -> dict:
    s = wb.s
    if wb.finalized is None:
        actor = wb.actor
        wb.actor = "selection"
        o = wb.call("finalize", {})
        wb.actor = actor
        if o.is_error:
            rec["error"] = o.text
    fv = wb.finalized
    rec["selected"] = fv.idx if fv is not None else None
    rec["sha"] = fv.sha if fv is not None else None
    rec["deliverable"] = fv is not None
    rec["scores"] = score_versions(s, prior=wb.loaded_prior())
    rec["versions"] = [{k: v.summary().get(k) for k in ("idx", "tag", "parent", "source", "sha", "deliverable",
                                                        "rung", "t_stage")} for v in s.versions]
    rec["budget_used"] = {"actions": wb.actions, "calls": wb.calls}
    rec["n_versions"] = len(s.versions)
    rec["n_distinct"] = len({v.sha for v in s.versions if v.sha})          # distinct drawings (by sha)
    rec["n_distinct_deliverable"] = len({v.sha for v in s.versions if v.sha and v.deliverable})
    rec["n_model_calls"] = len(rec["model_calls"])
    rec["wall_s"] = round(time.time() - t0, 2)
    (Path(s.out) / "run.json").write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
    return rec


def run_fixed(session, client, arm: str, budget: Budget | None = None, *, prior=None, seed: int = 0,
              k: int | None = None, n_edits: int | None = None, rounds: int = LOOK_ROUNDS, exemplars: int = 0,
              log=None) -> dict:
    """The framework drives the tools at fixed steps (see the module docstring). Returns the run record (also
    written to <out>/run.json)."""
    t0 = time.time()
    name, k = _parse_arm(arm, k)
    if name == "oracle":
        raise ValueError("the oracle arm is evaluation-only: the harness realises the reference's plan")
    if name not in ARMS:
        raise ValueError(f"unknown arm '{arm}'; arms: {', '.join(ARMS)}")
    if name in MODEL_ARMS and client is None:
        raise ValueError(f"arm '{arm}' needs a model client")
    budget = budget or Budget()
    wb = Workbench(session, budget, prior=prior, actor="rules" if name == "rules" else "prior")
    rec = _new_record(session, arm, "fixed", budget)
    say = log or (lambda *_: None)

    if name == "rules":
        wb.call("draw_plan", {"plan": {}, "tag": "rules", "seed": seed})
        return _finish(wb, rec, t0)

    o = wb.call("propose")
    if o.is_error:
        rec["fallbacks"].append({"step": "propose", "error": o.text[:400], "used": "empty plan (engine rules)"})
        plan = {}
    else:
        plan = o.data.get("plan") or {}
    if name == "prior_bon":
        if k > budget.max_actions:
            rec["notes"].append(f"prior_bon{k} capped at the drawing budget ({budget.max_actions})")
        seen: dict = {}
        repeats = 0
        rec["candidates"] = []
        for s_ in range(min(k, budget.max_actions)):
            jit = s_ if repeats else 0            # the seed alone repeated a drawing: jitter the plan from now on,
            drop = min(0.75, 0.25 * repeats)      # dropping more low-weight relations after every further repeat
            pl = jitter_plan(plan, f"{session.name}:{seed}:{s_}", drop=drop) if jit else plan
            o = wb.call("draw_plan", {"plan": pl, "tag": f"prior_s{seed + s_}" + (f"_j{jit}" if jit else ""),
                                      "seed": seed + s_})
            v = session.versions[o.version] if o.version is not None else None
            sha = v.sha if v is not None and v.sha else None
            c = {"seed": seed + s_, "jitter": jit, "drop": drop if jit else 0.0, "version": o.version, "sha": sha,
                 "duplicate_of": seen.get(sha) if sha else None, "error": o.text[:200] if o.is_error else None}
            rec["candidates"].append(c)
            if sha in seen:
                if not repeats:
                    rec["notes"].append(f"seed {seed + s_} repeated v{seen[sha]}'s drawing: the remaining candidates "
                                        "use jittered relation weights")
                repeats += 1
            elif sha:
                seen[sha] = o.version
        return _finish(wb, rec, t0)
    ov = wb.call("draw_plan", {"plan": plan, "tag": "prior", "seed": seed})
    if ov.is_error:
        rec["error"] = f"the proposal could not be drawn: {ov.text[:400]}"
        return _finish(wb, rec, t0)
    base = ov.version
    if name == "prior":
        return _finish(wb, rec, t0)

    if name == "random_edits":
        if n_edits is None:
            n_edits = 3
            rec["notes"].append("n_edits not given (the matched llm_plan count); default 3")
        try:
            ops = random_edit_ops(session, n_edits, seed)
        except ModuleUnavailable as e:
            ops = []
            rec["fallbacks"].append({"step": "random_edits", "error": str(e), "used": "proposal"})
        rec["edits"] = ops
        rec["n_edits"] = len(ops)
        if ops:
            wb.actor = "random"
            wb.call("apply_ops", {"base": base, "ops": ops})
        return _finish(wb, rec, t0)

    # ---------------------------------------------------------------- llm_plan / llm_loop
    rules = _house_rules(wb, rec)
    system = engineer_system(budget, rules=rules)
    b = wb.call("brief")
    brief_text = b.text if not b.is_error else f"(brief not available: {b.text[:200]})"
    rationale = proposal_rationale(wb.proposal)
    ex_text = ""
    if exemplars:
        e = wb.call("exemplars", {"k": int(exemplars)})
        ex_text = "" if e.is_error else "\n# Exemplars\n" + e.text + "\n"
    user = PLAN_REQUEST.format(
        name=session.name, deck=session.deck_text.strip(), brief=brief_text, base=base,
        plan=json.dumps(plan, indent=1),
        rationale=("Rationale and confidences of the proposal's decisions:\n" + rationale + "\n"
                   if rationale else "") + ex_text,
        drawn=wb.version_text(session.versions[base], plan=False), ops=_ops_help(("plan",)))
    data = ask_json(client, system, [Message("user", user)],
                    lambda d: _reply_problems(wb, d, "edits", ("plan",)), f"plan_edits:{session.name}", rec)
    cur = base
    if data is None:
        rec["fallbacks"].append({"step": "plan_edits", "error": "no usable reply after one retry",
                                 "used": "proposal"})
        say(f"[{session.name}] plan edits unusable: proposal kept")
    else:
        rec["edits"] = data["edits"]
        rec["n_edits"] = len(data["edits"])
        rec["plan_notes"] = data.get("notes", "")
        if data["edits"]:
            wb.actor = "llm"
            o = wb.call("apply_ops", {"base": base, "ops": data["edits"]})
            if o.version is not None and not o.is_error:
                cur = o.version
            else:
                rec["notes"].append(f"plan edits not applied: {o.text[:300]}")
    if name == "llm_loop":
        for r in range(1, rounds + 1):
            if wb.actions >= budget.max_actions:
                rec["notes"].append(f"look-fix round {r} skipped: drawing budget spent")
                break
            sh = wb.call("show", {"version": cur})
            parts = [("text", LOOK_REQUEST.format(round=r, rounds=rounds, version=cur, shown=sh.text[:TEXT_CAP],
                                                  ops=_ops_help(("plan", "edit"))))]
            parts += [("image", p) for p in sh.images]
            fix = ask_json(client, system, [Message("user", parts=parts)],
                           lambda d: _reply_problems(wb, d, "ops", ("plan", "edit"), extra=("done", "notes")),
                           f"look{r}:{session.name}", rec)
            if fix is None:
                rec["fallbacks"].append({"step": f"look{r}", "error": "no usable reply after one retry",
                                         "used": f"v{cur}"})
                break
            rnd = {"round": r, "base": cur, "ops": fix.get("ops"), "done": fix.get("done", False),
                   "notes": fix.get("notes", ""), "version": None}
            rec["rounds"].append(rnd)
            if fix.get("ops"):                     # the last fix comes with done = true: apply it, then stop
                wb.actor = "llm"
                o = wb.call("apply_ops", {"base": cur, "ops": fix["ops"]})
                if o.version is not None and not o.is_error:
                    cur = rnd["version"] = o.version
                else:
                    rnd["error"] = o.text[:300]
                    rec["notes"].append(f"look-fix round {r}: no new version: {o.text[:300]}")
            if fix.get("done") or not fix.get("ops"):
                break
    return _finish(wb, rec, t0)


# ===================================================================================================== API agent
def _view(msgs: list) -> list:
    """The conversation as sent: only the latest tool result keeps its pictures (older ones keep the text, which
    names the picture's path), so the context does not grow by one image per version."""
    from dataclasses import replace

    last = max((i for i, m in enumerate(msgs) if m.tool_results), default=-1)
    return [m if i == last or not m.tool_results else
            replace(m, tool_results=[replace(tr, images=[]) for tr in m.tool_results]) for i, m in enumerate(msgs)]


def run_agent_api(session, client, budget: Budget | None = None, *, prior=None, max_turns: int | None = None,
                  task: str | None = None, log=None) -> dict:
    """Native tool-calling loop: the model calls the workbench tools until it finalizes (or stops, or runs out of
    turns); a session it leaves unfinalized is finalized by the selection score (recorded)."""
    t0 = time.time()
    budget = budget or Budget()
    wb = Workbench(session, budget, prior=prior, actor="llm")
    rec = _new_record(session, "agent_api", "agent_api", budget)
    rules = ""
    try:
        rules = str(_mod("brief").house_rules())
    except Exception as e:  # noqa: BLE001
        rec["notes"].append(f"house rules not available: {type(e).__name__}")
    system = engineer_system(budget, rules=rules)
    msgs = [Message("user", task or agent_task(session.name, session.deck_text))]
    tools = wb.specs()
    turns = max_turns or (budget.max_calls + 2)
    turn = 0
    for turn in range(1, turns + 1):
        r = client.complete(ModelRequest(system=system, messages=_view(msgs), tools=tools, json_output=False,
                                         tag=f"agent{turn}:{session.name}"))
        rec["model_calls"].append(_call_record(r, f"agent{turn}", 0))
        _usage_add(rec["usage"], r)
        if not r.ok:
            rec["error"] = f"model call failed: {r.error}"
            break
        msgs.append(Message("assistant", r.text or "", tool_calls=list(r.tool_calls)))
        if not r.tool_calls:
            break
        results = []
        for tc in r.tool_calls:
            o = wb.call(tc.name, tc.input if isinstance(tc.input, dict) else {})
            text = o.text if len(o.text) <= TEXT_CAP else o.text[:TEXT_CAP] + "\n...[truncated]"
            results.append(ToolResult(tc.id, text, list(o.images), o.is_error))
        msgs.append(Message("user", "", tool_results=results))
        if wb.finalized is not None:
            break
    rec["turns"] = turn
    rec["finalized_by"] = "agent" if wb.finalized is not None else "driver"
    return _finish(wb, rec, t0)


# ===================================================================================================== Claude Code
def mcp_config(deck, out, budget: Budget | None = None, python: str | None = None, name: str | None = None) -> dict:
    """The MCP configuration of one job: server 'n2s' = n2s.studio.mcp_server over the deck and the job directory."""
    budget = budget or Budget()
    src = Path(__file__).resolve().parents[2]
    args = ["-m", "n2s.studio.mcp_server", "--deck", str(Path(deck).resolve()), "--out", str(Path(out).resolve()),
            "--budget", str(budget.max_actions), "--max-calls", str(budget.max_calls)]
    if name:
        args += ["--name", name]
    env = {"PYTHONPATH": str(src)}
    import os

    for key in ("N2S_XSCHEM", "N2S_NETGEN", "XSCHEM_SHAREDIR", "N2S_CPSAT_WORKERS", "N2S_CPSAT_DET",
                "PYTHONHASHSEED"):
        if os.environ.get(key):
            env[key] = os.environ[key]
    return {"mcpServers": {"n2s": {"type": "stdio", "command": python or sys.executable, "args": args, "env": env}}}


def _claude_code_client(profile: str | None, client=None):
    from ..model.providers import ClaudeCodeClient

    if client is None:
        from ..model.client import client_for_profile, resolve_profile

        client = client_for_profile(resolve_profile(profile or "claude-code-agent"))
    inner = client
    while not isinstance(inner, ClaudeCodeClient) and hasattr(inner, "inner"):
        inner = inner.inner
    if not isinstance(inner, ClaudeCodeClient):
        raise TypeError(f"profile {profile!r} is not a Claude Code profile (provider {getattr(inner, 'provider', '?')})")
    return inner


def claude_code_command(deck, out, budget: Budget | None = None, profile: str | None = "claude-code-agent", *,
                        client=None, max_turns: int | None = None, mcp_config_path=None) -> dict:
    """What run_agent_claude_code runs, without running it: {cmd, mcp_config, system, prompt, allowed_tools}."""
    budget = budget or Budget()
    cc = _claude_code_client(profile, client)
    out = Path(out).resolve()
    cfg = mcp_config(deck, out, budget)
    allowed = ["mcp__n2s__*", f"Read({out}/**)"]
    notes = []
    try:
        rules = str(_mod("brief").house_rules())
    except Exception as e:  # noqa: BLE001 - the agent can still read them with the house_rules tool
        rules = ""
        notes.append(f"house rules not in the system prompt: {type(e).__name__}: {str(e)[:160]}")
    system = engineer_system(budget, rules=rules)
    deck_text = Path(deck).read_text(encoding="utf-8", errors="replace")
    name = Path(deck).parent.name if Path(deck).name == "input.sp" else Path(deck).stem
    prompt = agent_task(name, deck_text, mcp=True)
    turns = max_turns or (budget.max_calls + 5)
    cmd = cc.build_command(system, max_turns=turns, mcp_config_path=mcp_config_path or (out / "mcp_config.json"),
                           strict_mcp_config=True, allowed_tools=allowed, tools=["Read"])
    return {"cmd": cmd, "mcp_config": cfg, "system": system, "prompt": prompt, "allowed_tools": allowed,
            "max_turns": turns, "client": cc, "notes": notes}


def run_agent_claude_code(deck, out, budget: Budget | None = None, profile: str | None = "claude-code-agent", *,
                          client=None, max_turns: int | None = None, timeout: float | None = None,
                          dry_run: bool = False) -> dict:
    """Claude Code (subscription) draws the job through the MCP server: one headless `claude -p` run whose tools
    are the n2s workbench tools (and reading the job's pictures). The job directory is the record; a job the agent
    leaves unfinalized is finalized by the selection score (recorded). dry_run returns the command only."""
    t0 = time.time()
    budget = budget or Budget()
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    spec = claude_code_command(deck, out, budget, profile, client=client, max_turns=max_turns)
    (out / "mcp_config.json").write_text(json.dumps(spec["mcp_config"], indent=1), encoding="utf-8")
    if dry_run:
        return {k: v for k, v in spec.items() if k != "client"}
    cc = spec["client"]
    with tempfile.TemporaryDirectory(prefix="n2s_cc_") as cwd:       # no project CLAUDE.md in the agent's context
        r = cc.run_agent(spec["prompt"], spec["system"], out / "mcp_config.json", spec["allowed_tools"], cwd=cwd,
                         max_turns=spec["max_turns"], timeout=timeout or max(900, 60 * spec["max_turns"]),
                         tools=["Read"])
    rec = {"name": out.name, "arm": "agent_claude_code", "driver": "claude_code", "budget": budget.to_dict(),
           "ok": r.ok, "error": r.error, "usage": r.usage, "cost_usd": r.cost_usd, "result": (r.text or "")[:2000],
           "model_calls": [_call_record(r, "claude_code", 0)], "fallbacks": [], "notes": list(spec["notes"])}
    try:
        s = open_job(out)
    except Exception as e:  # noqa: BLE001
        rec["error"] = f"{rec.get('error') or ''}; job not readable: {type(e).__name__}: {e}".strip("; ")
        (out / "agent_run.json").write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
        return rec
    wb = Workbench(s, budget, actor="llm", resume=True)
    rec["finalized_by"] = "agent" if wb.finalized is not None else "driver"
    out_rec = _finish(wb, rec, t0)
    (out / "agent_run.json").write_text(json.dumps(out_rec, indent=1, default=str), encoding="utf-8")
    return out_rec


__all__ = [
    "ARMS",
    "ask_json",
    "claude_code_command",
    "compactness_term",
    "jitter_plan",
    "load_conventions",
    "normalised_compactness",
    "mcp_config",
    "prior_ll",
    "random_edit_ops",
    "record_selection",
    "run_agent_api",
    "run_agent_claude_code",
    "run_fixed",
    "score_version",
    "score_versions",
    "select_version",
]
