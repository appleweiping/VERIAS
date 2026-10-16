"""PLAN_V3 prompt, SemanticPlan and validate_plan; the ANCHOR arm's slots.  Port target: `n2s/agent.py` (WP-J).
METHOD_V3 §2.5.

No LLM call is ever made here. `plan_v3` looks the rendered prompt up in a response cache directory
(N2S_PLANV3_CACHE, keyed by sha256 of [model, messages, params, sample id]) and raises `CacheMiss` otherwise;
the ANCHOR arm then falls back to the twin mix and stays in the ANCHOR arm (ITT, `llm_status='cache_miss'`).
The prompt renderer is the oracle for the prompt-hash gate (§6.1): production must render byte-identical text.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
from dataclasses import dataclass, field

from . import hierarchy as H

MODEL = "claude-sonnet-5"
PARAMS = {"temperature": 0.0, "max_tokens": 4000}
PLAN_V3_VERSION = "v3.0-draft"
FUNCTION_WORDS = ("bias", "reference", "input", "gain", "load", "output", "cmfb", "compensation", "startup",
                  "switch", "clock", "source", "other")
PORT_ROLES = ("signal", "bias", "clock", "enable", "other")

SYSTEM = ("You are a senior analog designer deciding how a transistor-level schematic is arranged. "
          "You never give coordinates. Answer only with the JSON object.")

INSTRUCTION = """(1) Name the signal input and output nets, and classify every port and independent source as signal, bias,
clock, enable or other. (2) Group whole stages into functional blocks (every stage in exactly one block). Give each
block one word from {bias, reference, input, gain, load, output, cmfb, compensation, startup, switch, clock, source,
other}. A block with <= 2 devices names the block it sits next to (attach_to) and the side. (3) Give the primary
arrangement: the left-to-right order of the main band, optional top/bottom band per block, optional mirror per block.
(4) Give up to 2 alternative arrangements a designer would also draw. (5) For each listed soft pair candidate say
mirror or do_not_mirror. Do not invent pairs. Answer only with the JSON object."""

SCHEMA = """{"function": "str", "signal_in": ["net"], "signal_out": ["net"],
 "port_roles": {"port_or_source": "signal|bias|clock|enable|other"},
 "blocks": [{"id": "B1", "stages": ["S1", "S3"], "function": "input", "attach_to": null, "side": null}],
 "primary": {"order": ["B2", "B1", "B3"], "top": [], "bottom": ["B4"], "mirror": []},
 "alternatives": [{"order": [], "top": [], "bottom": [], "mirror": []}],
 "pair_verdicts": [{"a": "M1", "b": "M2", "verdict": "mirror|do_not_mirror"}]}"""

# Keep the historical probe prompt/cache oracle unchanged. Production uses the
# explicit horizontal-attachment contract below; it needs fresh model responses.
INSTRUCTION_R3 = INSTRUCTION.replace(
    "A block with <= 2 devices names the block it sits next to (attach_to) and the side.",
    "A block with <= 2 non-capacitor devices may attach to a block with > 2 such devices: set attach_to to "
    "that block's id and side to left or right (L/R aliases are accepted). Otherwise use null for both. "
    "An attachment is horizontal only: side is relative to the host's local left/right before host-block "
    "mirroring or final drawing-direction mirroring; it is not absolute page-left/right. "
    "Use primary/alternative top or bottom lists for vertical band placement, never side=top/bottom. "
    "Accepted attachments take precedence over the attached block's order/top/bottom/mirror entries in "
    "every arrangement. Do not include attached blocks in those entries; mirror the host to mirror its "
    "whole group. To vary a block between main/top/bottom across alternatives, leave attach_to and side null.")
SCHEMA_R3 = SCHEMA.replace('"attach_to": null, "side": null',
                           '"attach_to": "host block id or null", "side": "left|right|L|R or null"')


class CacheMiss(RuntimeError):
    pass


@dataclass
class SemanticPlan:
    function: str = ""
    signal_in: list = field(default_factory=list)
    signal_out: list = field(default_factory=list)
    port_roles: dict = field(default_factory=dict)
    blocks: list = field(default_factory=list)          # [{'id', 'stages', 'function', 'attach_to', 'side'}]
    primary: dict = field(default_factory=dict)
    alternatives: list = field(default_factory=list)
    pair_verdicts: list = field(default_factory=list)   # [((a, b), verdict)] validated, soft only
    block_words: list = field(default_factory=list)
    status: str = "invalid"
    repairs: dict = field(default_factory=dict)
    arrangements: list = field(default_factory=list)    # validated Arrangement objects (primary first)
    direction: object = None
    direction_ok: bool = False
    order: dict = field(default_factory=dict)           # device -> semantic rank (block position in primary)


# --------------------------------------------------------------------------------------------- prompt
def opaque_name(cid: str) -> str:
    return "cell_" + hashlib.sha256(("m3-opaque|" + cid).encode()).hexdigest()[:8]


def render_plan_v3(ctx):
    """C-raw view: shuffled netlist lines under an opaque cell name, no title; declared ports and computed rails; the
    I6 stages (id, devices, structures with margins, role word); stage-level signal flow and feedback edges; soft
    pair candidates with kinds and margins and the banks; hard pairs as fixed context. No ZS order, no coordinates."""
    c = ctx.c
    if getattr(ctx.cfg, "production", False):
        from n2s.eda.spice_out import write_spice
        # The retained source hierarchy is fidelity metadata, not extra devices or a title hint.
        flat = write_spice(c, hierarchical=False)
        lines = [ln for ln in flat.splitlines() if ln.strip()
                 and not ln.strip().lower().startswith(("*", ".end", ".title", ".subckt"))]
        cards = [ln for ln in lines if ln.lstrip().startswith((".", "+"))]
        devices = [ln for ln in lines if not ln.lstrip().startswith((".", "+"))]
        random.Random(int(hashlib.sha256(ctx.cid.encode()).hexdigest()[:8], 16)).shuffle(devices)
        lines = cards + devices
    else:
        lines = [ln for ln in c.to_spice().splitlines() if ln.strip() and not ln.strip().startswith(("*", ".end"))]
        random.Random(int(hashlib.sha256(ctx.cid.encode()).hexdigest()[:8], 16)).shuffle(lines)
    h, pc, rm = ctx.h, ctx.pc, ctx.rm
    ports = [f"{p.name}:{p.direction or 'unspecified'}" for p in getattr(c.interface, "ports", []) or []
             if getattr(ctx.cfg, "production", False) or getattr(p, "direction", None)]
    out = [f"Cell {opaque_name(ctx.cid)} ({len(c.devices)} devices). Netlist lines (order is arbitrary):", "```"]
    out += lines
    out += ["```", "Declared ports: " + (", ".join(ports) if ports else "(none declared)"),
            "Rails (computed): supply " + ", ".join(sorted(rm.supply)) + "; ground " + ", ".join(sorted(rm.ground)),
            "Stages (id: devices | structures | role word):"]
    pair_of = {}
    for p in pc.hard + pc.soft:
        for d in p:
            pair_of[d] = p
    for s in sorted(h.stage_ids, key=lambda u: int(u[1:])):
        u = h.units[s]
        st = []
        for p in sorted({pair_of[d] for d in u.devices if d in pair_of}):
            cls = "hard" if p in pc.hard else "soft"
            st.append(f"{cls} {pc.kind.get(p, '?')} pair ({p[0]},{p[1]}) margin {pc.score.get(p, 0):.2f}")
        out.append(f"{s}: {' '.join(u.devices)} | {'; '.join(st) or '-'} | {u.role}")
    if h.relations:
        out.append("Devices owned by the design level (bridge stages): " + " ".join(h.relations))
    edges, fb = stage_flow(ctx)
    out.append("Stage signal flow (A -> B: a net driven by A gates B): " + (", ".join(f"{a}->{b}" for a, b in edges)
                                                                            or "(none)"))
    out.append("Feedback edges: " + (", ".join(f"{a}->{b}" for a, b in fb) or "(none)"))
    soft_q = [p for p in pc.soft] + [p for p in pc.unenforced]
    out.append("Soft pair candidates (answer mirror or do_not_mirror for each): " +
               (", ".join(f"({a},{b}) {pc.kind.get((a, b), '?')} margin {pc.score.get((a, b), 0):.2f}"
                          for a, b in soft_q) or "(none)"))
    banks = rm.res.get("banks") or []
    if banks:
        out.append("Banks (ambiguous matched groups): " + "; ".join(" ".join(b["devices"]) for b in banks))
    out.append("Hard pairs (fixed, not a question): " + (", ".join(f"({a},{b})" for a, b in pc.hard) or "(none)"))
    production = getattr(getattr(ctx, "cfg", None), "production", False)
    out += ["", INSTRUCTION_R3 if production else INSTRUCTION, "", "Output schema:",
            SCHEMA_R3 if production else SCHEMA]
    user = "\n".join(out)
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]


def prompt_hash(msgs) -> str:
    return hashlib.sha256(json.dumps([MODEL, msgs, PARAMS, 0], sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def stage_flow(ctx):
    """Stage-level edges A -> B (a net driven by a channel/output pin of A gates a device of B) and feedback edges
    (multi-source BFS from the stages holding Z-src seeds; dist[B] <= dist[A])."""
    from collections import deque
    h, rails = ctx.h, ctx.rm.rails
    drives, gates = {}, {}
    for s in h.stage_ids:
        dv, gt = set(), set()
        for d in h.units[s].devices:
            dev = ctx.by[d]
            for r, n in dev.pins.items():
                if n in rails:
                    continue
                if r in ("g", "cp", "cn") or (dev.kind in ("npn", "pnp") and r == "b"):
                    gt.add(n)
                elif not (dev.kind in ("nmos", "pmos") and r == "b"):
                    dv.add(n)
        drives[s], gates[s] = dv, gt
    edges = sorted({(a, b) for a in h.stage_ids for b in h.stage_ids if a != b and drives[a] & gates[b]},
                   key=lambda e: (int(e[0][1:]), int(e[1][1:])))
    starts = sorted({h.stage_of[d] for d in ctx.z.seeds if d in h.stage_of}, key=lambda u: int(u[1:]))
    dist = {s: 0 for s in starts}
    q = deque(starts)
    succ = {}
    for a, b in edges:
        succ.setdefault(a, []).append(b)
    while q:
        u = q.popleft()
        for v in succ.get(u, []):
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)
    fb = [(a, b) for a, b in edges if a in dist and b in dist and dist[b] <= dist[a]]
    return edges, fb


def plan_v3(ctx):
    """Cached PLAN_V3 response (sample 0) or CacheMiss. Never calls an API."""
    msgs = render_plan_v3(ctx)
    k = prompt_hash(msgs)
    root = os.environ.get("N2S_PLANV3_CACHE")
    if root:
        p = os.path.join(root, k[:2], f"{k}.json")
        if os.path.exists(p):
            return json.load(open(p, encoding="utf-8")), k
    raise CacheMiss(k)


# --------------------------------------------------------------------------------------------- validate_plan
def validate_plan(raw, ctx) -> SemanticPlan:
    """Deterministic validation; every repair is logged (§2.5 table)."""
    sp = SemanticPlan()
    rep = {"unknown_stage": 0, "dup_stage": 0, "uncovered_stages": 0, "split_unions": 0, "unknown_block": 0,
           "order_appended": 0, "attach_rejected": 0, "llm_hard_verdicts_dropped": 0, "llm_new_pairs_dropped": 0,
           "dropped_names": 0, "invalid_reason": None}
    sp.repairs = rep
    production = getattr(getattr(ctx, "cfg", None), "production", False)
    if production:
        rep.update(side_invalid=0, attachment_precedence=0, attachment_audit=[])
    if not isinstance(raw, dict):
        rep["invalid_reason"] = "parse"
        return sp
    h, pc, rm, c = ctx.h, ctx.pc, ctx.rm, ctx.c
    nets = set(c.nets())
    stages = set(h.stage_ids)
    sp.function = str(raw.get("function", ""))[:80]
    # blocks: cover the stages exactly once (first occurrence wins)
    seen, blocks = set(), []
    for b in raw.get("blocks") or []:
        if not isinstance(b, dict):
            continue
        st = []
        for s in b.get("stages") or []:
            if s not in stages:
                rep["unknown_stage"] += 1
                continue
            if s in seen:
                rep["dup_stage"] += 1
                continue
            seen.add(s)
            st.append(s)
        w = str(b.get("function") or "other").lower()
        sp.block_words.append(w if w in FUNCTION_WORDS else "other")
        if st:
            blocks.append({"id": str(b.get("id", f"B{len(blocks) + 1}")), "stages": st, "function": w,
                           "attach_to": b.get("attach_to"), "side": b.get("side")})
    coverage = len(seen) / max(1, len(stages))
    if coverage < 0.5:
        rep["invalid_reason"] = f"coverage {coverage:.2f}"
        return sp
    lv = ctx.z.levels

    def zrank(units):
        ds = h.devices_of(units)
        return (sum(lv[d] for d in ds) / max(1, len(ds)), h.block_sig(units))
    for s in sorted(stages - seen, key=lambda s: zrank((s,))):
        rep["uncovered_stages"] += 1
        blocks.append({"id": f"U{s}", "stages": [s], "function": "other", "attach_to": None, "side": None})
    # K_max split along stage boundaries
    blocks2, attachment_inputs = [], []
    for b in blocks:
        if h.n_core(b["stages"]) > H.K_MAX:
            parts = H.split_union(ctx, b["stages"], kmax=H.K_MAX)
        else:
            parts = [tuple(b["stages"])]
        if len(parts) > 1:
            rep["split_unions"] += 1
            if production and b["attach_to"] is not None:
                rep["attach_rejected"] += 1  # one original request, even if split into several blocks
        for k, p in enumerate(parts):
            blocks2.append(dict(b, id=b["id"] if k == 0 else f"{b['id']}.{k}", stages=list(p),
                                attach_to=b["attach_to"] if len(parts) == 1 else None))
            attachment_inputs.append((b, len(parts) > 1))
    sp.blocks = blocks2
    idx = {b["id"]: i for i, b in enumerate(blocks2)}
    part = [tuple(b["stages"]) for b in blocks2]
    # satellites (attach_to only for <= 2 non-capacitor devices)
    sats = []
    for i, b in enumerate(blocks2):
        t = b.get("attach_to")
        if production:
            original, split = attachment_inputs[i]
            audit = {"original_block": original["id"], "block": b["id"],
                     "requested_attach_to": original["attach_to"], "requested_side": original["side"],
                     "effective_attach_to": None, "effective_side": None,
                     "status": "not_requested", "reason": "not_requested",
                     "reference_frame": "host_local_before_host_and_final_direction_mirroring",
                     "arrangements": []}
            rep["attachment_audit"].append(audit)
            if split and original["attach_to"] is not None:
                audit.update(status="rejected", reason="split_union")
            if t is None:
                continue
            reason = ("block_too_large" if h.n_core(part[i]) > 2 else
                      "unknown_target" if not isinstance(t, str) or t not in idx else
                      "self_target" if idx[t] == i else
                      "host_too_small" if h.n_core(part[idx[t]]) <= 2 else None)
            side = {"left": "L", "l": "L", "right": "R", "r": "R"}.get(
                str(b.get("side") or "").strip().lower())
            if reason is None and side is None:
                reason = "unknown_side"
                rep["side_invalid"] += 1
            if reason is not None:
                rep["attach_rejected"] += 1
                audit.update(status="rejected", reason=reason)
                continue
            audit.update(status="accepted", reason="horizontal_attachment", effective_attach_to=t,
                         effective_side=side)
            sats.append((i, idx[t], side))
            continue
        if t is None:
            continue
        if h.n_core(part[i]) > 2 or t not in idx or idx[t] == i or h.n_core(part[idx[t]]) <= 2:
            rep["attach_rejected"] += 1
            continue
        side = "L" if str(b.get("side") or "").lower().startswith("l") else "R"
        sats.append((i, idx[t], side))
    satset = {s[0] for s in sats}

    def arr_from(spec, k):
        if not isinstance(spec, dict):
            return None
        top = [idx[x] for x in spec.get("top") or [] if x in idx and idx[x] not in satset]
        bottom = [idx[x] for x in spec.get("bottom") or [] if x in idx and idx[x] not in satset and idx[x] not in top]
        order = []
        for x in spec.get("order") or []:
            if x not in idx:
                rep["unknown_block"] += 1
                continue
            j = idx[x]
            if j in satset or j in top or j in bottom or j in order:
                continue
            order.append(j)
        missing = [j for j in range(len(part)) if j not in order and j not in top and j not in bottom and j not in satset]
        if missing:
            rep["order_appended"] += len(missing)
        order += sorted(missing, key=lambda j: zrank(part[j]))
        if not order and (top or bottom):
            order, top, bottom = top + bottom, [], []
        mirror = [idx[x] for x in spec.get("mirror") or [] if x in idx and idx[x] not in satset]
        if production:
            for j, audit in enumerate(rep["attachment_audit"]):
                requested = [field for field in ("order", "top", "bottom", "mirror")
                             if blocks2[j]["id"] in (spec.get(field) or [])]
                attached = j in satset
                if attached and requested:
                    rep["attachment_precedence"] += 1  # one block/proposal with overridden fields
                effective = ("satellite" if attached else "top" if j in top else
                             "bottom" if j in bottom else "main")
                host = idx[audit["effective_attach_to"]] if attached else None
                audit["arrangements"].append({
                    "proposal": "primary" if k == 0 else f"alternatives[{k - 1}]",
                    "requested_fields": requested, "effective_location": effective,
                    "overridden_fields": requested if attached else [],
                    "precedence": "attachment_over_arrangement_fields" if attached else
                                  "arrangement_fields_after_rejected_attachment" if audit["status"] == "rejected"
                                  else "arrangement_fields",
                    "host_mirrored": host in mirror if attached else None,
                    "side_after_host_mirror": ("R" if audit["effective_side"] == "L" else "L")
                        if attached and host in mirror else audit["effective_side"],
                    "final_direction_mirror": "recorded_in_row.planning_audit.direction_mirror_applied"})
        return H.make_arr(h, part, order, top, bottom, mirror, sats, source=f"llm{k}", rank=k)
    arrs = []
    a0 = arr_from(raw.get("primary") or {}, 0)
    if a0 is not None:
        arrs.append(a0)
    for k, alt in enumerate((raw.get("alternatives") or [])[:2]):
        a = arr_from(alt, k + 1)
        if a is not None:
            arrs.append(a)
    sp.arrangements = arrs
    # direction
    sin = [n for n in raw.get("signal_in") or [] if n in nets]
    sout = [n for n in raw.get("signal_out") or [] if n in nets]
    rep["dropped_names"] += len(raw.get("signal_in") or []) - len(sin) + len(raw.get("signal_out") or []) - len(sout)
    sp.signal_in, sp.signal_out = sin, sout
    sp.direction_ok = bool(sin) and bool(sout) and not any(n in rm.rails for n in sin + sout)
    if sp.direction_ok:
        seeds = tuple(d.name for d in sorted(c.devices, key=lambda d: ctx.rank[d.name])
                      if any(n in sin for n in d.pins.values()))
        sinks = tuple(d.name for d in sorted(c.devices, key=lambda d: ctx.rank[d.name])
                      if any(n in sout for n in d.pins.values()))
        sp.direction = H.Direction(seeds, sinks, "llm")
    sp.port_roles = {k: v for k, v in (raw.get("port_roles") or {}).items() if v in PORT_ROLES}
    # pair verdicts: soft class only
    soft_q = set(pc.soft) | set(pc.unenforced)
    for v in raw.get("pair_verdicts") or []:
        if not isinstance(v, dict):
            continue
        p = tuple(sorted((str(v.get("a")), str(v.get("b")))))
        verdict = v.get("verdict")
        if p in pc.hard:
            rep["llm_hard_verdicts_dropped"] += 1
            continue
        if p not in soft_q or verdict not in ("mirror", "do_not_mirror"):
            rep["llm_new_pairs_dropped"] += 1
            continue
        sp.pair_verdicts.append((p, verdict))
    # semantic order: block position in the primary arrangement
    if arrs:
        a = arrs[0]
        pos = {b: i for i, b in enumerate(list(a.order) + list(a.top) + list(a.bottom))}
        for b, hst, _ in a.satellites:
            pos[b] = pos.get(hst, len(pos))
        for b, units in enumerate(a.partition):
            for d in h.devices_of(units):
                sp.order[d] = pos.get(b, len(pos))
    sp.status = "ok" if arrs and not rep["uncovered_stages"] else ("partial" if arrs else "invalid")
    return sp


def anchor_slots(ctx, cfg, raw=None):
    """The ANCHOR arm's slots: validated LLM arrangements (<= 3) + soft-edited pairs + direction + semantic order;
    on an invalid plan or a cache miss: slots None (the twin mix fills them; ITT), Z-src direction and order."""
    from .roles import soft_edit
    status = "ok"
    if raw is None:
        try:
            raw, _ = plan_v3(ctx)
        except CacheMiss:
            status = "cache_miss"
    if status == "cache_miss":
        return {"slots": None, "pairs": ctx.pairs0, "direction": ctx.z.direction, "order": ctx.z.order,
                "status": status, "plan": None}
    sp = validate_plan(raw, ctx)
    if sp.status not in ("ok", "partial"):
        return {"slots": None, "pairs": ctx.pairs0, "direction": ctx.z.direction, "order": ctx.z.order,
                "status": sp.status, "plan": sp}
    pairs = soft_edit(ctx.pairs0, ctx.pc, sp.pair_verdicts, "llm") if cfg.llm_pairs == "on" else ctx.pairs0
    d = sp.direction if (sp.direction_ok and cfg.llm_dir == "llm") else ctx.z.direction
    o = sp.order if (cfg.llm_tie == "llm" and sp.order) else ctx.z.order
    return {"slots": sp.arrangements[:3], "pairs": pairs, "direction": d, "order": o, "status": sp.status, "plan": sp}


__all__ = ["MODEL", "PARAMS", "PLAN_V3_VERSION", "CacheMiss", "SemanticPlan", "opaque_name", "render_plan_v3",
           "prompt_hash", "stage_flow", "plan_v3", "validate_plan", "anchor_slots"]
