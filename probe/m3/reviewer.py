"""Round-4 Reviewer: verifier-gated local repair of a designer-search result.

A deterministic critic lists the drawing's violations of the intent (unmirrored pairs, split axes, ports on the wrong
side, violated group relations, signal nets drawn as labels, crossing nets). The Reviewer (an LLM shown the rendered
drawing, its block/grid structure and the critic report) proposes edits from a closed vocabulary that maps onto the
engine's own moves; it never edits geometry directly. Every edit is routed, saved and verified by the production gate
and is kept only if the new drawing has a better designer key (verified, hard, severe, designer cost, S) than the
current best. Two matched controls continue the same pool with exactly as many evaluations as the Reviewer used:
random legal edits, and more of the same search (shared refill).

Edit vocabulary (JSON objects):
  {"op": "mirror_block", "block": i}            {"op": "swap_blocks", "a": i, "b": j}
  {"op": "move_block", "block": i, "band": "top|bottom|main"}
  {"op": "swap_devices", "a": dev, "b": dev}     {"op": "swap_pairs", "p": [a, b], "q": [c, d]}
  {"op": "flip_gate", "device": dev}             {"op": "label_net", "net": n}   {"op": "unlabel_net", "net": n}
  {"op": "revise_intent", "intent": {partial intent fields}}   (recompiled into new proposals)
"""
from __future__ import annotations

import json
import random
import time
from dataclasses import replace

from .place import apply_move, block_moves, device_moves, make_state

OPS = ("mirror_block", "swap_blocks", "move_block", "swap_devices", "swap_pairs", "flip_gate", "label_net",
       "unlabel_net", "revise_intent")


# ----------------------------------------------------------------------------------------------- pool snapshots
def snapshot(pool) -> dict:
    return {"n": len(pool.cands), "attempts": len(pool.attempts), "input_keys": set(pool.input_keys),
            "actual_keys": set(pool.actual_keys), "draw_hashes": set(pool.draw_hashes),
            "eval_keys": set(pool.eval_keys), "budget": pool.budget, "stop": pool.stop_reason}


def restore(pool, snap) -> None:
    del pool.cands[snap["n"]:]
    del pool.attempts[snap["attempts"]:]
    pool.input_keys, pool.actual_keys = set(snap["input_keys"]), set(snap["actual_keys"])
    pool.draw_hashes, pool.eval_keys = set(snap["draw_hashes"]), set(snap["eval_keys"])
    pool.budget, pool.stop_reason = snap["budget"], snap["stop"]
    for k in [k for k in pool._dco if k >= snap["n"]]:
        del pool._dco[k]


def extend(pool, extra: int) -> None:
    """Allow `extra` more unique candidates (attempt cap and time window scaled like the main budget)."""
    pool.budget = replace(pool.budget, target=len(pool.cands) + extra,
                          max_attempts=len(pool.attempts) + 10 * max(1, extra))
    pool.stop_reason = None
    pool.t0 = time.perf_counter()


# ----------------------------------------------------------------------------------------------- critic / description
def critic(pool, c) -> dict:
    d = pool.dco(c)
    cross = sorted(((n, k) for n, k in c.ev.cross.items() if k), key=lambda t: -t[1])[:8]
    return {"designer_cost": d["DCO"], "terms": {k: d[k] for k in ("X", "Lw_sig", "pair_miss", "axis_excess",
                                                                    "side_miss", "rel_miss", "label_wired", "B")},
            "aspect": d.get("aspect_raw"), "violations": d.get("details", {}),
            "crossing_nets": [f"{n} ({k})" for n, k in cross], "labels": sorted(c.labels)}


def describe(pool, c) -> str:
    a = c.state.arr
    h = pool.ctx.h
    out = []
    if a is not None:
        for i, blk in enumerate(a.partition):
            band = "main" if i in a.order else "top" if i in a.top else "bottom" if i in a.bottom else "satellite"
            pos = f" position {list(a.order).index(i)}" if i in a.order else ""
            out.append(f"block {i} ({band}{pos}{', mirrored' if i in a.mirror else ''}): {' '.join(h.devices_of(blk))}")
    pl = c.ev.pl
    rows = {}
    for dname in pl.row:
        rows.setdefault(pl.row[dname], []).append((pl.col[dname], dname, "R" if pl.flipH.get(dname) else "L"))
    out.append("grid (row 0 = top; entries col:device/gate-side):")
    for r in sorted(rows):
        out.append(f"  row {r}: " + "  ".join(f"{cc}:{n}/{g}" for cc, n, g in sorted(rows[r])))
    return "\n".join(out)


def _png(pool, c) -> bytes:
    from n2s.render import to_png
    from .drawing import centres, mirror_schematic, needs_mirror
    sch = c.ev.sch
    if pool.direction is not None and needs_mirror(centres(sch), pool.direction):
        sch = mirror_schematic(sch)
    return to_png(sch, scale=1.0)


SYSTEM = ("You are a senior analog IC designer reviewing a draft transistor-level schematic produced by a placement "
          "engine. You improve it by proposing edits from a fixed vocabulary; the engine applies each edit, re-routes, "
          "verifies every connection and keeps the edit only if the drawing gets closer to the designer intent. "
          "Answer with one JSON object only.")

VOCAB = """Edit vocabulary (use block indices and exact device/net names from the description):
{"op": "mirror_block", "block": i}                      reflect one block left/right
{"op": "swap_blocks", "a": i, "b": j}                     swap two main-band blocks
{"op": "move_block", "block": i, "band": "top|bottom|main"}   stack a block above/below the main band (its symmetry axis is aligned to the block it connects to) or return it to the main band
{"op": "swap_devices", "a": "dev", "b": "dev"}            swap two same-kind devices of one block row
{"op": "swap_pairs", "p": ["a","b"], "q": ["c","d"]}      swap two mirror pairs of one block
{"op": "flip_gate", "device": "dev"}                      put a single device's gate on the other side
{"op": "label_net", "net": "n"} / {"op": "unlabel_net", "net": "n"}   draw a net by name labels / as a wire
{"op": "revise_intent", "intent": {...}}                  change intent fields (groups, pairs, axis_groups, relations, port_sides, label_nets) and re-place from scratch
Return {"assessment": "what a designer would object to, briefly", "edits": [up to 4 edits, most promising first]}."""


def review_messages(pool, c, intent, knowledge: str | None, history: list) -> list:
    from n2s.llm import image_part
    crit = critic(pool, c)
    text = []
    if knowledge:
        text.append("Designer knowledge:\n" + knowledge)
    text.append(f"Circuit: {intent.function or '(unnamed)'}\nDesigner intent: " + json.dumps({
        "groups": [{"id": g["id"], "name": g["name"], "devices": g["devices"]} for g in intent.groups],
        "pairs": intent.pairs, "axis_groups": intent.axis_groups, "relations": intent.relations,
        "port_sides": intent.port_sides, "label_nets": intent.label_nets}, ensure_ascii=False))
    text.append("Current drawing (image attached) — structure:\n" + describe(pool, c))
    text.append("Deterministic critic report:\n" + json.dumps(crit, ensure_ascii=False))
    if history:
        text.append("Edits already tried (do not repeat):\n" + "\n".join(
            f"- {json.dumps(h['edit'])}: {h['outcome']}" for h in history[-16:]))
    text.append(VOCAB)
    content = [{"type": "text", "text": "\n\n".join(text)}, image_part(_png(pool, c))]
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": content}]


# ----------------------------------------------------------------------------------------------- applying edits
def _name(ctx, x):
    m = {d.name.lower(): d.name for d in ctx.c.devices}
    return m.get(str(x).lower())


def _net(ctx, x):
    m = {n.lower(): n for n in ctx.c.nets()}
    return m.get(str(x).lower())


def materialize(pool, ctx, cfg, c, edit, raw_intent, src):
    """[(factory, key, labels, source, stage)] for one edit, or [] when it is illegal (reason in the log)."""
    op = edit.get("op")
    a = c.state.arr
    lab = c.labels
    mv = None
    if op == "mirror_block" and a is not None and edit.get("block") in a.blocks_in_band():
        mv = ("bmirror", edit["block"])
    elif op == "swap_blocks" and a is not None and edit.get("a") in a.order and edit.get("b") in a.order \
            and edit["a"] != edit["b"]:
        mv = ("bswap", edit["a"], edit["b"])
    elif op == "move_block" and a is not None and edit.get("block") in a.blocks_in_band() \
            and edit.get("band") in ("top", "bottom", "main"):
        mv = ("band", edit["block"], edit["band"])
    elif op == "swap_devices":
        x, y = _name(ctx, edit.get("a")), _name(ctx, edit.get("b"))
        bo = c.ev.block_of
        if x and y and x != y and isinstance(bo.get(x), int) and bo.get(x) == bo.get(y):
            mv = ("swap", bo[x], x, y)
    elif op == "swap_pairs":
        p = tuple(sorted(filter(None, (_name(ctx, v) for v in edit.get("p", [])))))
        q = tuple(sorted(filter(None, (_name(ctx, v) for v in edit.get("q", [])))))
        allp = set(c.state.pairs.all_pairs())
        bo = c.ev.block_of
        if len(p) == 2 and len(q) == 2 and p in allp and q in allp and isinstance(bo.get(p[0]), int) \
                and bo.get(p[0]) == bo.get(q[0]):
            mv = ("pairswap", bo[p[0]], p, q)
    elif op == "flip_gate":
        x = _name(ctx, edit.get("device"))
        if x and x in c.ev.pl.info and c.ev.pl.info[x].flippable:
            mv = ("flip", x, bool(c.ev.pl.flipH.get(x, False)))
    elif op in ("label_net", "unlabel_net"):
        n = _net(ctx, edit.get("net"))
        if n and n not in ctx.rm.rails:
            new = (lab | {n}) if op == "label_net" else (lab - {n})
            if new != lab:
                key = ("review_label", c.ev.ph, tuple(sorted(new)))
                return [(lambda: c.state, key, frozenset(new), f"review:{op}", "label")]
        return []
    elif op == "revise_intent" and isinstance(edit.get("intent"), dict):
        from n2s.intent import validate
        from .designer_search import compile_intent
        merged = dict(raw_intent or {})
        merged.update({k: v for k, v in edit["intent"].items() if k in (
            "groups", "pairs", "axis_groups", "relations", "port_sides", "label_nets", "rails", "port_roles")})
        it2 = validate(merged, ctx.c, source="review")
        comp = compile_intent(ctx, it2)
        out = []
        for arr in comp["arrangements"][:2]:
            key = ("review_arr", arr.partition, arr.order, arr.top, arr.bottom, tuple(sorted(comp["labels"])))
            out.append((lambda arr=arr, pp=comp["pairs"]: make_state(ctx, arr, pp, ctx.seed_block, ctx.cache, cfg),
                        key, comp["labels"], "review:revise_intent", "arr"))
        return out
    if mv is None:
        return []
    key = ("review_move", c.ev.ph, tuple(sorted(lab)), repr(mv))
    return [(lambda mv=mv: apply_move(ctx, c.state, mv), key, lab, f"review:{op}", "move")]


def _try(pool, items, parent):
    out = []
    for factory, key, labels, source, stage in items:
        r = pool.propose(factory, key, labels, source, stage, parent.idx)
        out.append(r)
    return out


# ----------------------------------------------------------------------------------------------- loops
def run_review(pool, ctx, cfg, intent, raw_intent, *, model="claude-opus-5-5", knowledge=None, rounds=3,
               per_round=4, max_evals=12, tag="review"):
    from n2s import llm
    log = {"rounds": [], "n_evals": 0, "calls": 0, "usage": {"in": 0, "out": 0}}
    history = []
    n0 = len(pool.cands)
    for r in range(rounds):
        if log["n_evals"] >= max_evals:
            break
        cur = pool.select_designer()
        msgs = review_messages(pool, cur, intent, knowledge, history)
        rec = {"round": r, "start_idx": cur.idx, "start_key": list(pool.key(cur)[:4])}
        try:
            resp = llm.chat(model, msgs, temperature=0.0, max_tokens=4000, tag=f"{tag}:{ctx.cid}:{ctx.seed_block}:{r}")
            log["calls"] += 1
            for k in ("in", "out"):
                log["usage"][k] += (resp.get("usage") or {}).get(k, 0)
            out = llm.extract_json(resp["text"])
            rec["assessment"] = str(out.get("assessment", ""))[:600]
            edits = [e for e in (out.get("edits") or []) if isinstance(e, dict) and e.get("op") in OPS][:per_round]
        except Exception as e:  # noqa: BLE001 - a failed call ends the loop, recorded
            rec["error"] = f"{type(e).__name__}: {e}"
            log["rounds"].append(rec)
            break
        rec["edits"] = []
        for e in edits:
            if log["n_evals"] >= max_evals:
                break
            items = materialize(pool, ctx, cfg, cur, e, raw_intent, "review")
            if not items:
                history.append({"edit": e, "outcome": "illegal or no-op"})
                rec["edits"].append({"edit": e, "status": "illegal"})
                continue
            extend(pool, len(items))
            res = _try(pool, items, cur)
            log["n_evals"] = len(pool.cands) - n0
            best_now = pool.select_designer()
            ok = [x for x in res if x is not None and not isinstance(x, tuple)]
            outcome = "duplicate" if not ok else (
                "accepted: designer cost {:.2f} -> {:.2f}".format(pool.key(cur)[3], pool.key(best_now)[3])
                if best_now.idx in {x.idx for x in ok} else
                "rejected: " + ("not verified" if not any(x.m.get("verified") for x in ok)
                                else "designer cost not lower ({:.2f})".format(min(pool.key(x)[3] for x in ok))))
            history.append({"edit": e, "outcome": outcome})
            rec["edits"].append({"edit": e, "status": outcome, "idx": [x.idx for x in ok]})
        rec["end_idx"] = pool.select_designer().idx
        log["rounds"].append(rec)
    return log


def legal_random_items(pool, ctx, cfg, c, rng):
    dscore = {d: 0 for d in ctx.by}
    mv = [m for _, m in device_moves(ctx, c.state, c.ev.pl, c.ev.block_of, dscore)]
    mv += [m for _, m in block_moves(ctx, c.state, {})]
    labs = [n for n in ctx.eligible]
    choices = [("move", m) for m in mv] + [("label", n) for n in labs]
    if not choices:
        return []
    kind, x = rng.choice(choices)
    if kind == "move":
        key = ("random_move", c.ev.ph, tuple(sorted(c.labels)), repr(x))
        return [(lambda x=x: apply_move(ctx, c.state, x), key, c.labels, "random:" + x[0], "move")]
    new = (c.labels - {x}) if x in c.labels else (c.labels | {x})
    return [(lambda: c.state, ("random_label", c.ev.ph, tuple(sorted(new))), frozenset(new), "random:label", "label")]


def run_random(pool, ctx, cfg, n_evals, seed_tag="random"):
    rng = random.Random(f"{ctx.cid}|{ctx.seed_block}|{seed_tag}")
    log = {"n_evals": 0}
    n0 = len(pool.cands)
    guard = 0
    while log["n_evals"] < n_evals and guard < 50 * max(1, n_evals):
        guard += 1
        cur = pool.select_designer()
        items = legal_random_items(pool, ctx, cfg, cur, rng)
        if not items:
            break
        extend(pool, len(items))
        _try(pool, items, cur)
        log["n_evals"] = len(pool.cands) - n0
    return log


def run_more_search(pool, ctx, cfg, n_evals):
    from .designer_search import refill
    n0 = len(pool.cands)
    extend(pool, n_evals)
    refill(pool, ctx, cfg, pool.refill_state)
    return {"n_evals": len(pool.cands) - n0}


__all__ = ["snapshot", "restore", "extend", "critic", "describe", "review_messages", "materialize", "run_review",
           "run_random", "run_more_search", "OPS"]
