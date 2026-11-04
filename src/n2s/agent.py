"""LLM-in-the-loop schematic agent.

    netlist --(rules)--> structure hints --(LLM planner)--> Schematic Intent (JSON)
            --(validate)--> soft constraints --(CP-SAT + router)--> schematic --(LVS check)-->
            --(metrics + rendered image)--> LLM/VLM critic --> revised intent ... (accept only if better)

The LLM never emits geometry that is used verbatim: it makes discrete semantic decisions
(roles, grouping, ordering, relations); the solver/router guarantee legality and the
extractor guarantees connectivity, so every returned schematic is LVS-clean.
"""
from __future__ import annotations

import copy
import json
import time

from .drawio import read_drawio, to_drawio
from .extract import extract
from .graph import equivalent
from .llm import chat, extract_json, image_part
from .metrics import convention_score, conventions, readability
from .netlist import Circuit, is_ground, is_supply, rail_context
from .pipeline import evaluate
from .place import place
from .realize import realize
from .recognize import Structures, classify_port, recognize

RELS = {"left_of", "right_of", "above", "below", "same_row", "same_col"}

SYSTEM = (
    "You are a senior analog IC designer who draws textbook-quality transistor-level schematics "
    "(Razavi / Gray-Meyer style). You reason about circuit function to decide how a schematic should be "
    "arranged, and you answer ONLY with the requested JSON."
)

CONVENTIONS = """Drawing conventions you must follow:
- Supply rails at the top, ground at the bottom; current flows downward; PMOS above NMOS in a branch.
- Signal flows left to right: inputs on the left, outputs on the right; stages ordered left to right.
- Matched devices (differential pairs, current-mirror loads, cascode pairs, cross-coupled pairs) are mirror-symmetric about a vertical axis on the same row; the tail source sits on the axis.
- Devices in series (cascodes, stacks) share a column. Bias generators are drawn as a separate block (usually on the left).
- Prefer short wires and few crossings; nets that fan out widely (bias lines, clocks) may be drawn with net labels instead of wires.
- Identify the real supply and ground rails from the circuit's function, not only from their names (e.g. the VIN of an LDO
  or regulator is its supply input; a negative supply is a ground-side rail). List them under "rails".
- Independent sub-circuits (e.g. separate test benches or stages that only share a source/supply) are drawn as separate
  groups; a named signal that links them (e.g. a shared input source) should be a net label rather than a long wire."""

SCHEMA = """Return a JSON object with these keys (omit nothing; use [] or {} when empty):
{
 "circuit_type": "<short functional name>",
 "ports": {"inputs": [nets], "outputs": [nets], "bias": [nets], "clocks": [nets]},
 "rails": {"supply": [nets acting as positive supplies], "ground": [nets acting as ground / negative supply]},
 "blocks": [{"name": "<id>", "devices": [device names], "function": "<role>"}],
 "block_order": ["<block names from left to right>"],
 "symmetry_pairs": [["<dev>", "<dev>"]],
 "axis_devices": ["<dev on the symmetry axis>"],
 "rows": {"<dev>": <row int, 0 = top>},
 "cols": {"<dev>": <col int, 0 = left>},
 "relations": [["<dev>", "left_of|right_of|above|below|same_row|same_col", "<dev>"]],
 "label_nets": ["<externally named nets (bias, clock, port) to draw with labels instead of wires>"]
}
Every device must appear in exactly one block. rows/cols are a coarse sketch on an integer grid (one device per cell)."""


def _hints(c: Circuit, st: Structures) -> str:
    lines = []
    if st.diff_pairs:
        lines.append("differential pairs: " + ", ".join(f"({a},{b}) common source {s}" for a, b, s in st.diff_pairs))
    if st.mirrors:
        lines.append("current mirrors: " + ", ".join(f"{m[0]} (diode {m[2]})" for m in st.mirrors))
    if st.cascodes:
        lines.append("cascode stacks (lower,upper): " + ", ".join(f"({a},{b})" for a, b in st.cascodes[:30]))
    if st.cross_coupled:
        lines.append("cross-coupled pairs: " + ", ".join(f"({a},{b})" for a, b in st.cross_coupled))
    if st.inverters:
        lines.append("inverters (n,p): " + ", ".join(f"({a},{b})" for a, b in st.inverters))
    if st.sym_pairs:
        lines.append("candidate symmetric pairs: " + ", ".join(f"({a},{b})" for a, b in st.sym_pairs))
    rails = sorted({n for n in c.nets() if is_supply(n)}) + sorted({n for n in c.nets() if is_ground(n)})
    lines.append("rails: " + ", ".join(rails))
    return "\n".join(lines) if lines else "(no structures detected)"


def planner_messages(c: Circuit, st: Structures, caption: str | None = None, sketch: bool = True, hints: bool = True):
    n = len(c.devices)
    ask_sketch = sketch and n <= 30
    hint_txt = f"Automatically detected structures (may be incomplete or wrong):\n{_hints(c, st)}\n\n" if hints else "\n"
    user = (
        f"Netlist ({n} devices):\n```\n{c.to_spice()}\n```\n"
        + (f"Description: {caption}\n" if caption else "")
        + hint_txt
        + CONVENTIONS + "\n\n" + SCHEMA
        + ("" if ask_sketch else "\nThis circuit is large: you may leave rows/cols empty and rely on blocks, block_order and relations.")
    )
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]


# ----------------------------------------------------------------------------- intent -> constraints
def validate_intent(intent: dict, c: Circuit) -> dict:
    """Drop anything that refers to unknown devices/nets or is type-inconsistent."""
    devs = {d.name: d for d in c.devices}
    nets = set(c.nets())
    out = {"circuit_type": str(intent.get("circuit_type", ""))[:80]}
    ports = intent.get("ports") or {}
    rails = intent.get("rails") or {}
    sup = [n for n in (rails.get("supply") or []) if n in nets]
    gnd = [n for n in (rails.get("ground") or []) if n in nets and n not in sup]
    out["rails"] = {"supply": sup, "ground": gnd}
    railset = set(sup) | set(gnd)
    out["ports"] = {k: [n for n in (ports.get(k) or []) if n in nets and n not in railset and not (is_ground(n) or is_supply(n))]
                    for k in ("inputs", "outputs", "bias", "clocks")}
    blocks = []
    seen = set()
    for b in intent.get("blocks") or []:
        ds = [d for d in (b.get("devices") or []) if d in devs and d not in seen]
        seen.update(ds)
        if ds:
            blocks.append({"name": str(b.get("name", f"b{len(blocks)}")), "devices": ds, "function": str(b.get("function", ""))[:60]})
    out["blocks"] = blocks
    names = {b["name"] for b in blocks}
    out["block_order"] = [b for b in (intent.get("block_order") or []) if b in names]
    sp = []
    for p in intent.get("symmetry_pairs") or []:
        if isinstance(p, (list, tuple)) and len(p) == 2 and p[0] in devs and p[1] in devs and p[0] != p[1]:
            if devs[p[0]].kind == devs[p[1]].kind:
                sp.append(tuple(sorted(p)))
    out["symmetry_pairs"] = sorted(set(sp))
    out["axis_devices"] = [d for d in (intent.get("axis_devices") or []) if d in devs]
    out["rows"] = {d: int(v) for d, v in (intent.get("rows") or {}).items() if d in devs and _isint(v) and 0 <= int(v) < 64}
    out["cols"] = {d: int(v) for d, v in (intent.get("cols") or {}).items() if d in devs and _isint(v) and 0 <= int(v) < 128}
    rel = []
    for r in intent.get("relations") or []:
        if isinstance(r, (list, tuple)) and len(r) == 3 and r[0] in devs and r[2] in devs and r[1] in RELS and r[0] != r[2]:
            rel.append([r[0], r[1], r[2]])
    out["relations"] = rel
    # only port-like nets may be drawn as labels by intent: nets whose names are not auto-generated (not net12/n3/x7,
    # recognize._INTERNAL); other internal nets are labeled solely as a last-resort routing fallback (keeps drawings
    # honest). Variant N2S_ABL=declports (reported separately): nets the intent declares as ports are eligible too.
    from .ablation import on as abl
    declared = {n for k in ("inputs", "outputs", "bias", "clocks") for n in out["ports"][k]} if abl("declports") else set()
    out["label_nets"] = [n for n in (intent.get("label_nets") or [])
                         if n in nets and not (is_ground(n) or is_supply(n)) and n not in railset
                         and (classify_port(n) is not None or n in declared)]
    return out


def _isint(v):
    try:
        int(v)
        return True
    except (TypeError, ValueError):
        return False


def intent_to_plan(intent: dict, c: Circuit, st: Structures):
    """Returns (plan for place(), structures overridden by intent, port classes)."""
    st2 = copy.deepcopy(st)
    repairs = []
    if intent.get("symmetry_pairs"):
        # union of LLM pairs and rule pairs that do not conflict with LLM pairs
        llm_pairs = [tuple(p) for p in intent["symmetry_pairs"]]
        if st.version == "r3":
            from .intent import validate
            matched = validate({"pairs": llm_pairs}, c)
            llm_pairs = [tuple(p) for p in matched.pairs]
            repairs.extend(matched.repairs)
        used = {d for p in llm_pairs for d in p}
        rule_pairs = {p for p in st.sym_pairs if not (set(p) & used)}
        if st.version == "r3":
            matched = validate({"pairs": llm_pairs + sorted(rule_pairs)}, c)
            st2.sym_pairs = sorted(tuple(p) for p in matched.pairs)
            repairs.extend(matched.repairs)
        else:
            st2.sym_pairs = sorted(set(llm_pairs) | rule_pairs)
    if intent.get("axis_devices"):
        in_pairs = {d for p in st2.sym_pairs for d in p}
        st2.self_sym = sorted({d for d in intent["axis_devices"] if d not in in_pairs} | set(st.self_sym) - in_pairs)
    rel = list(intent.get("relations") or [])
    # block order -> pairwise left_of between representative devices of consecutive blocks
    bmap = {b["name"]: b["devices"] for b in intent.get("blocks") or []}
    order = intent.get("block_order") or []
    plan = {"rows": intent.get("rows") or {}, "cols": intent.get("cols") or {}, "relations": rel,
            "label_nets": intent.get("label_nets") or [], "blocks": intent.get("blocks") or [],
            "block_order": order}
    if repairs:
        plan["repairs"] = repairs
    ports = intent.get("ports") or {}
    port_cls = {}
    for k, cls in (("inputs", "in"), ("outputs", "out"), ("bias", "bias"), ("clocks", "clk")):
        for n in ports.get(k) or []:
            port_cls[n] = cls
    return plan, st2, port_cls


# ----------------------------------------------------------------------------- scoring
def score(ev: dict, exclude=()) -> float:
    """Frozen legacy selection score, with explicit held-out soft terms only.

    Exclusion is an optional reporting control; equivalence and hard defects
    always retain the published gate/penalty. The default formula is unchanged.
    """
    neutral = {"crossings": 0, "bends": 0, "wirelength": 0, "convention_score": 1,
               "n_labels": 0, "area_per_dev": 0}
    excluded = frozenset(exclude)
    invalid = excluded - neutral.keys()
    if invalid:
        raise ValueError(f"only soft score terms can be excluded: {sorted(invalid)}")
    if excluded:
        ev = {**ev, **{key: neutral[key] for key in excluded}}
    if not ev.get("exact_strict"):
        return 1e9
    hard = ev["symbol_overlaps"] + ev["wire_through_symbol"] + ev["collinear_overlaps"] + ev["dangling_ends"]
    return (ev["crossings"] + 0.2 * ev["bends"] + 0.001 * ev["wirelength"] + 10 * (1 - ev["convention_score"])
            + 5 * hard + 0.3 * ev["n_labels"] + 0.000002 * ev["area_per_dev"] * ev["n_dev"])


# ----------------------------------------------------------------------------- realize one intent
def realize_intent(c, st, intent, time_limit=10.0, seed=0):
    from .ablation import on as abl
    rails = {} if abl("norails") else ((intent or {}).get("rails") or {})
    with rail_context(rails.get("supply") or (), rails.get("ground") or ()):
        if rails.get("supply") or rails.get("ground"):
            st = recognize(c)        # structures under the declared rail roles (for placement only)
        sch, pl_ev = _realize_intent(c, st, intent, time_limit, seed)
    # evaluation happens OUTSIDE the rail context: metrics use name-based, method-independent roles
    ev = evaluate(c, sch, recognize(c))
    ev["ladder"] = pl_ev
    return sch, ev


def _realize_intent(c, st, intent, time_limit=10.0, seed=0):
    plan, st2, port_cls = intent_to_plan(intent, c, st) if intent else ({}, st, {})
    pl = place(c, st2, plan=plan or None, time_limit=time_limit, seed=seed)
    port_nets = None
    if port_cls:
        port_nets = set(port_cls) | {n for n in c.nets() if classify_port(n) in ("in", "out", "bias", "clk")}
    # safe-mode ladder: if any net could not be drawn, spread the slot grid and retry; as a last resort draw every
    # non-rail net with labels. A drawing that still fails the check is returned flagged (exact_strict=False) and
    # scores 1e9, so it is never selected over a verified candidate.
    lnets = set(plan.get("label_nets", []) if plan else []) | set(getattr(pl, "auto_labels", set()))
    for k, pitch in enumerate(PITCH_LADDER):
        sch = realize(c, pl, st2, label_nets=lnets, port_nets=port_nets, port_classes=port_cls, pitch=pitch)
        ext, _ = extract(read_drawio(to_drawio(sch)))
        if equivalent(c, ext, "strict"):
            return sch, k
    all_nets = {n for n in c.nets() if not (is_ground(n) or is_supply(n))}
    for k, rail_labels in enumerate((False, True)):      # all signal nets as labels; then rail pins as labels too
        sch2 = realize(c, pl, st2, label_nets=all_nets, port_nets=port_nets, port_classes=port_cls,
                       pitch=PITCH_LADDER[-1], rail_labels=rail_labels)
        ext, _ = extract(read_drawio(to_drawio(sch2)))
        if equivalent(c, ext, "strict"):
            return sch2, len(PITCH_LADDER) + k
    return sch, len(PITCH_LADDER) + 2


PITCH_LADDER = [(160, 140), (200, 170), (240, 200), (300, 240)]


# ----------------------------------------------------------------------------- critic
CRITIC = """You are reviewing an automatically drawn schematic of the netlist below (image attached) together with
measured readability problems. Revise the Schematic Intent so the next drawing is clearer and closer to how an
experienced analog designer would draw this circuit. Focus on the listed problems (crossings, long detours,
convention violations, poor grouping). Keep what already works. Return the FULL revised intent JSON in the same schema."""


def critic_messages(c, st, intent, ev, png_bytes=None, caption=None, sch=None):
    report = {k: ev[k] for k in ("crossings", "bends", "wirelength", "n_labels", "convention_score") if k in ev}
    report.update({k: v for k, v in ev.items() if k.startswith("conv_") and v is not None})
    if sch is not None:
        from .metrics import problem_report
        report.update(problem_report(sch))
    text = (
        f"Netlist:\n```\n{c.to_spice()}\n```\n" + (f"Description: {caption}\n" if caption else "")
        + f"Detected structures:\n{_hints(c, st)}\n\nCurrent intent:\n```json\n{json.dumps(intent)}\n```\n"
        + f"Measured problems:\n```json\n{json.dumps(report)}\n```\n\n" + CONVENTIONS + "\n\n" + CRITIC + "\n\n" + SCHEMA
    )
    content = [{"type": "text", "text": text}]
    if png_bytes is not None:
        content.append(image_part(png_bytes))
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": content}]


CAND_KEYS = ("exact_strict", "crossings", "bends", "n_labels", "wirelength", "convention_score", "area_per_dev")
ROLE_KEYS = ("circuit_type", "rails", "ports", "label_nets", "symmetry_pairs", "axis_devices")


def run_agent(c: Circuit, model: str, caption: str | None = None, n_samples: int = 1, rounds: int = 2,
              visual: bool = True, render_fn=None, temperature: float = 0.0, time_limit: float = 10.0,
              tag: str = "agent", sketch: bool = True, hints: bool = True, include_default: bool = True,
              plan_seeds: int = 1, keep=None, seed_offset: int = 0):
    """Full method. render_fn(sch) -> PNG bytes (needed only when visual=True).
    Candidate pool: each of n_samples plans realized with plan_seeds placement seeds, plus the rules-only default
    intent, plus up to `rounds` critic revisions (accepted only if they lower the fixed score).
    keep: if given, only these intent keys are used (e.g. ROLE_KEYS: roles and labels, no geometric hints).
    seed_offset k selects a disjoint block of placement seeds and LLM sample ids (1000*k + ...), so repeats with
    different offsets share no candidate; offset 0 reproduces the default seeds and cache keys."""
    t0 = time.time()
    st = recognize(c)
    log = {"calls": [], "rounds": [], "cands": []}
    cands = []
    base = 1000 * seed_offset

    import os
    drop = {k.strip() for k in os.environ.get("N2S_DROP", "").split(",") if k.strip()}   # component ablations

    def candidate(src, seed, intent):
        it = {k: v for k, v in intent.items() if k in keep} if (keep and intent) else intent
        if drop and it:
            it = {k: v for k, v in it.items() if k not in drop}
        sch, ev = realize_intent(c, st, it, time_limit=time_limit, seed=base + seed)
        sc = score(ev)
        log["cands"].append({"src": src, "seed": base + seed, "score": sc, **{k: ev.get(k) for k in CAND_KEYS},
                             "label_wire_syms": ev.get("label_wire_syms"),
                             "intent": {k: it.get(k) for k in ("rails", "ports", "label_nets") if it.get(k)}})
        return (sc, src, it, sch, ev)

    for s in range(n_samples):
        msgs = planner_messages(c, st, caption, sketch=sketch, hints=hints)
        try:
            r = chat(model, msgs, temperature=temperature if n_samples == 1 else max(temperature, 0.7),
                     sample_id=base + s, tag=f"{tag}:plan", max_tokens=6000)
            log["calls"].append({"phase": "plan", "usage": r["usage"], "latency": r["latency"], "cached": r["cached"]})
            intent = validate_intent(extract_json(r["text"]), c)
        except Exception as e:  # noqa: BLE001  (LLM/JSON failure -> fall back to rules-only intent)
            log["calls"].append({"phase": "plan", "error": repr(e)[:200]})
            intent = {}
        for k in range(plan_seeds):
            try:
                cands.append(candidate(f"plan{s}", s * plan_seeds + k, intent))
            except Exception as e:  # noqa: BLE001
                log["calls"].append({"phase": "realize", "error": repr(e)[:200]})
    if include_default or not cands:   # default intent (rules-only) competes under the same fixed score
        cands.append(candidate("default", 0, {}))
    cands.sort(key=lambda x: x[0])
    best = cands[0]
    log["rounds"].append({"round": 0, "score": best[0], "n_cands": len(cands), "src": best[1]})
    for rd in range(1, rounds + 1):
        sc, s, intent, sch, ev = best
        png = render_fn(sch) if (visual and render_fn) else None
        msgs = critic_messages(c, st, intent, ev, png, caption, sch=sch)
        try:
            r = chat(model, msgs, temperature=0.0, sample_id=base + rd, tag=f"{tag}:critic", max_tokens=6000)
            log["calls"].append({"phase": "critic", "usage": r["usage"], "latency": r["latency"], "cached": r["cached"]})
            new = candidate(f"critic{rd}", rd, validate_intent(extract_json(r["text"]), c))
        except Exception as e:  # noqa: BLE001
            log["calls"].append({"phase": "critic", "error": repr(e)[:200]})
            break
        accepted = new[0] < sc
        log["rounds"].append({"round": rd, "score": new[0], "accepted": accepted})
        if accepted:
            best = new
    sc, src, intent, sch, ev = best
    ev = dict(ev)
    ev["agent_time"] = time.time() - t0
    ev["selected"] = src
    ev["n_cands"] = len(log["cands"])
    ev["llm_in"] = sum(x.get("usage", {}).get("in", 0) for x in log["calls"])
    ev["llm_out"] = sum(x.get("usage", {}).get("out", 0) for x in log["calls"])
    ev["llm_calls"] = sum(1 for x in log["calls"] if "usage" in x)
    # LLM time per schematic: every call's measured latency, including calls replayed from the response cache
    ev["llm_latency"] = sum(x.get("latency", 0) for x in log["calls"] if "usage" in x)
    ev["llm_latency_live"] = sum(x.get("latency", 0) for x in log["calls"] if "usage" in x and not x.get("cached"))
    ev["llm_cached"] = sum(1 for x in log["calls"] if x.get("cached"))
    return sch, ev, intent, log


def plan_request_params(thinking=None, reasoning_effort=None):
    """Explicit optional mode controls; omitted controls preserve the historical request."""
    from probe.m3.agent import PARAMS
    params = dict(PARAMS)
    if thinking is not None:
        if thinking not in ("enabled", "disabled"):
            raise ValueError("thinking must be enabled or disabled")
        params["thinking"] = {"type": thinking}
    if reasoning_effort is not None:
        if reasoning_effort not in ("none", "low", "high", "max"):
            raise ValueError("reasoning_effort must be none, low, high or max")
        if ((thinking == "disabled" and reasoning_effort != "none") or
                (thinking == "enabled" and reasoning_effort == "none")):
            raise ValueError("thinking and reasoning_effort conflict")
        params["reasoning_effort"] = reasoning_effort
    return params


def semantic_plan(ctx, model="deepseek-chat", *, tag="", use_cache=True, request_params=None,
                  timeout=300, retries=5):
    """Call a real model for PLAN_V3 and return a provenance-bearing, validated plan.

    The planner sees no caption or circuit title and cannot relax the verifier.
    Failure is recorded as an invalid proposal; callers retain the zero-LLM pool.
    The existing label-only run_agent remains the reproducible round-2 API.
    """
    import hashlib
    from probe.m3.agent import render_plan_v3, validate_plan
    params = dict(plan_request_params() if request_params is None else request_params)
    messages = render_plan_v3(ctx)
    key = hashlib.sha256(json.dumps([model, messages, params, 0], sort_keys=True,
                                   ensure_ascii=False).encode()).hexdigest()
    record = {"model": model, "prompt_sha256": key, "params": params,
              "messages": messages,
              "status": "call_failed", "plan": {}, "usage": {}, "latency": 0.0,
              "cached": False, "live_calls": 0}
    try:
        extra = {k: v for k, v in params.items() if k not in ("temperature", "max_tokens")}
        reply = chat(model, messages, temperature=params["temperature"], max_tokens=params["max_tokens"],
                     extra=extra, sample_id=0, tag=tag, use_cache=use_cache, timeout=timeout, retries=retries)
        record.update({k: reply.get(k) for k in ("model", "response_model", "response_id", "usage", "latency", "cached",
                                                "request_metadata", "response_metadata", "attempts", "latency_total")})
        record["live_calls"] = int(not reply.get("cached"))
        record["response_text"] = reply["text"]
        if (reply.get("response_metadata") or {}).get("finish_reason") == "length":
            record.update(status="invalid",error="Provider output token limit reached; proposal not accepted")
            return record
        try:
            raw = extract_json(reply["text"])
            validated = validate_plan(raw, ctx)
            record.update(plan=raw, status=validated.status, repairs=validated.repairs,
                          n_arrangements=len(validated.arrangements))
        except (ValueError, TypeError, KeyError) as exc:
            record.update(status="invalid", error=str(exc))
    except RuntimeError as exc:
        record["error"] = str(exc)
        record["attempts"] = getattr(exc, "attempts", [])
        record["latency_total"] = getattr(exc,"latency_total",sum(a.get("elapsed", 0) for a in record["attempts"]))
    return record
