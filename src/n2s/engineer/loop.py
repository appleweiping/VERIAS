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
Baselines: direct / direct_loop (the model draws every coordinate and wire), elk (generic layered drawing), eeschematic
(round 6b: EEschematic, Liu & Chitnis arXiv 2510.17002 - its own VCoT placement/wiring pipeline,
n2s.baselines.eeschematic, through the same model client; its drawing is checked and recorded like every other arm).
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, replace
from pathlib import Path

from ..xs.tiles import picture_set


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
    ops: bool = False                 # round 6b: the reviewer may answer with edit operations (n2s.engineer.ops)
    samples: int = 1                  # round 6b: independent first plans (comparable-budget control, no feedback)
    judge: str = ""                   # round 6b: '' | 'image' | 'text' - the model picks among the sample drawings
    exemplars: bool = False           # round 6b: designers' arrangements of dev circuits of the same kind in the request
    engine: tuple = ()                # round 6b: engine switches of this arm ((ProbeConfig field, value), ...): ablations
    marks: bool = True                # round 6b: the picture marks the located findings with their ids (tiles.marked_svg)
    finish: int = 0                   # round 6b v4: rounds of script finishing on the selected drawing (0: none)
    compact: bool = False             # round 6c: band compaction before and after finishing, plus an area target

    @property
    def needs_model(self) -> bool:
        """Does this arm call the model (the runners create a client only then)?"""
        return self.start in ("model", "direct", "eeschematic") or self.reviewer == "model"


ARMS = {
    "rules": Arm("rules"),
    "rules_x2": Arm("rules_x2", budget_scale=2.0),
    "rules_fix": Arm("rules_fix", rounds=3, reviewer="autofix"),
    "plan": Arm("plan", start="model"),
    "plan_loop": Arm("plan_loop", start="model", rounds=3, reviewer="model", selection="structure"),
    "plan_loop_housesel": Arm("plan_loop_housesel", start="model", rounds=3, reviewer="model", selection="best"),
    "review": Arm("review", start="rules", rounds=3, reviewer="model"),
    "plan_loop_noimg": Arm("plan_loop_noimg", start="model", rounds=3, reviewer="model", selection="structure",
                           image=False),
    "plan_loop_norules": Arm("plan_loop_norules", start="model", rounds=3, reviewer="model", selection="structure",
                             rules=False),
    "plan_loop_nobrief": Arm("plan_loop_nobrief", start="model", rounds=3, reviewer="model", selection="structure",
                             brief=False),
    "plan_loop_last": Arm("plan_loop_last", start="model", rounds=3, reviewer="model", selection="last"),
    # round 6b: comparable-budget control of the loop: as many model calls (4) spent on independent first plans,
    # best house score delivered - separates "more model samples" from "feedback on the saved drawing"
    "plan_bo4": Arm("plan_bo4", start="model", samples=4, selection="best"),
    # round 6b: the model as the designer who looks at the drawings - it chooses among the 4 sample drawings from
    # their pictures (judge 'image') or from their plans and checks only (judge 'text', the picture ablation)
    # round 6b: with exemplars (designers' arrangements of dev circuits of the same kind, other families only)
    "plan_bo4_ex": Arm("plan_bo4_ex", start="model", samples=4, selection="best", exemplars=True),
    "plan_loop_ex": Arm("plan_loop_ex", start="model", rounds=3, reviewer="model", selection="structure",
                        exemplars=True),
    # round 6b: samples then feedback at the same model budget (2 plans + 2 review rounds = 4 calls): the review
    # starts from the best-scored exact sample
    "plan_bo2_loop2": Arm("plan_bo2_loop2", start="model", samples=2, rounds=2, reviewer="model", selection="best"),
    "plan_bo4_judge": Arm("plan_bo4_judge", start="model", samples=4, selection="best", judge="image"),
    "plan_bo4_judge_noimg": Arm("plan_bo4_judge_noimg", start="model", samples=4, selection="best", judge="text"),
    # round 6b (dev M5): offered edit operations, the model never revised its plan (26 ops actions, 0 revisions) and
    # an operation gained less than a revision (house score -0.82 vs -1.38 per action; the revise-only loop ended
    # with fewer warnings, -0.64 [-1.23, -0.18] vs its first plan). The method's loop therefore revises whole plans;
    # the edit-operations loop is the ablation 'plan_loop_ops' (operations stay a tool of the CLI / MCP / agents).
    "plan_loop_ops": Arm("plan_loop_ops", start="model", rounds=3, reviewer="model", selection="structure", ops=True),
    # round 6b ablation of the designer label convention (engine.policy_labels): the plan's labels drawn as asked
    "plan_loop_nolabelpol": Arm("plan_loop_nolabelpol", start="model", rounds=3, reviewer="model",
                                selection="structure", engine=(("label_policy", False),)),
    # round 6b ablation of the marked picture: the picture without the findings drawn on it
    "plan_loop_plainimg": Arm("plan_loop_plainimg", start="model", rounds=3, reviewer="model", selection="structure",
                              marks=False),
    "plan_loop_planonly": Arm("plan_loop_planonly", start="model", rounds=3, reviewer="model", selection="structure"),
    "plan_loop_tcl": Arm("plan_loop_tcl", start="model", rounds=3, reviewer="model", selection="structure", tcl=True,
                         ops=True),
    # round 6b (v2 development): first plans only, by knowledge source - exemplars (designers' arrangements of
    # development circuits, other families only) with / without the house-rule text
    "plan_ex": Arm("plan_ex", start="model", exemplars=True),
    "plan_norules": Arm("plan_norules", start="model", rules=False),
    "plan_norules_ex": Arm("plan_norules_ex", start="model", rules=False, exemplars=True),
    # round 6b v2 (the revised method, development decisions in refine-logs/round6b/LOG.md): the model plans the
    # circuit SAMPLES times independently with the brief, the house rules and the designers' arrangements of similar
    # development circuits (exemplars); the sample the others agree with most (consensus) is drawn, reviewed on the
    # saved drawing and revised; delivery stays inside the consensus sample's structure. Ablations remove one part
    # each; v2_noloop / v2_house / v2_first are derived from v2's own versions (scripts/r6_reselect.py)
    "v2": Arm("v2", start="model", samples=4, exemplars=True, selection="consensus", rounds=3, reviewer="model"),
    "v2_noex": Arm("v2_noex", start="model", samples=4, selection="consensus", rounds=3, reviewer="model"),
    "v2_nobrief": Arm("v2_nobrief", start="model", samples=4, exemplars=True, brief=False, selection="consensus",
                      rounds=3, reviewer="model"),
    "v2_norules": Arm("v2_norules", start="model", samples=4, exemplars=True, rules=False, selection="consensus",
                      rounds=3, reviewer="model"),
    "v2_noimg": Arm("v2_noimg", start="model", samples=4, exemplars=True, selection="consensus", rounds=3,
                    reviewer="model", image=False),
    # round 6b v3 (presentation revised after the test2 blind audit, developed on development data): v2 with ports
    # wired (no standalone edge pins), loop-avoiding routing variants, a heavier beyond-rails weight; the house rules
    # now also choose among the engine's variants (their ablation removes that choice). v3_present2 draws the same
    # plans with the v2 presentation (dev comparison only).
    "v3": Arm("v3", start="model", samples=4, exemplars=True, selection="consensus", rounds=3, reviewer="model"),
    "v3_noex": Arm("v3_noex", start="model", samples=4, selection="consensus", rounds=3, reviewer="model"),
    "v3_nobrief": Arm("v3_nobrief", start="model", samples=4, exemplars=True, brief=False, selection="consensus",
                      rounds=3, reviewer="model"),
    "v3_norules": Arm("v3_norules", start="model", samples=4, exemplars=True, rules=False, selection="consensus",
                      rounds=3, reviewer="model"),
    "v3_noimg": Arm("v3_noimg", start="model", samples=4, exemplars=True, selection="consensus", rounds=3,
                    reviewer="model", image=False),
    # round 6b v4 (after the dev audit of v3: presentation still behind editor scripting): v3 + up to three rounds of script
    # finishing on the delivered drawing; the ablations keep finishing, 'w/o finishing' is derived (r6_reselect)
    "v4": Arm("v4", start="model", samples=4, exemplars=True, selection="consensus", rounds=3, reviewer="model",
              finish=3),
    "v4_noex": Arm("v4_noex", start="model", samples=4, selection="consensus", rounds=3, reviewer="model", finish=3),
    "v4_nobrief": Arm("v4_nobrief", start="model", samples=4, exemplars=True, brief=False, selection="consensus",
                      rounds=3, reviewer="model", finish=3),
    "v4_norules": Arm("v4_norules", start="model", samples=4, exemplars=True, rules=False, selection="consensus",
                      rounds=3, reviewer="model", finish=3),
    "v4_noimg": Arm("v4_noimg", start="model", samples=4, exemplars=True, selection="consensus", rounds=3,
                    reviewer="model", image=False, finish=3),
    # round 6c v5: consensus selection failed the component test (pooled over test2 + test3 and on 87 development
    # circuits: the same DF as the best house score among the same samples, more warnings) and is replaced by the house
    # pick; band compaction before / after finishing with the area target. Ablations keep everything else.
    "v5": Arm("v5", start="model", samples=4, exemplars=True, selection="best", rounds=3, reviewer="model",
              finish=3, compact=True),
    "v5_noex": Arm("v5_noex", start="model", samples=4, selection="best", rounds=3, reviewer="model", finish=3,
                   compact=True),
    "v5_nobrief": Arm("v5_nobrief", start="model", samples=4, exemplars=True, brief=False, selection="best",
                      rounds=3, reviewer="model", finish=3, compact=True),
    "v5_norules": Arm("v5_norules", start="model", samples=4, exemplars=True, rules=False, selection="best",
                      rounds=3, reviewer="model", finish=3, compact=True),
    "v5_noimg": Arm("v5_noimg", start="model", samples=4, exemplars=True, selection="best", rounds=3,
                    reviewer="model", image=False, finish=3, compact=True),
    "v5_nocompact": Arm("v5_nocompact", start="model", samples=4, exemplars=True, selection="best", rounds=3,
                        reviewer="model", finish=3),
    "plan_ex_p3": Arm("plan_ex_p3", start="model", exemplars=True),
    # round 6b v4 (dev): the same first plan (pinned), then two rounds of script finishing on its drawing
    "plan_ex_p3f": Arm("plan_ex_p3f", start="model", exemplars=True, finish=2),
    # the same with the designer checklist in the finishing prompt and up to three rounds (the v4 setting)
    "plan_ex_p3f3": Arm("plan_ex_p3f3", start="model", exemplars=True, finish=3),
    # round 6c (dev): the same with band compaction before / after finishing and the area target in its prompt
    "plan_ex_p3f3c": Arm("plan_ex_p3f3c", start="model", exemplars=True, finish=3, compact=True),
    "plan_ex_p2": Arm("plan_ex_p2", start="model", exemplars=True,
                      engine=(("port_standalone", True), ("label_port_edge", True), ("outer_band", False))),
    # baselines: the model draws every coordinate and wire itself (editor scripting without our engine)
    "direct": Arm("direct", start="direct"),
    "direct_loop": Arm("direct_loop", start="direct", rounds=3, reviewer="model"),
    # baseline: generic layered graph drawing (ELK layered + orthogonal routing; no analog conventions)
    "elk": Arm("elk", start="elk"),
    # round 6b baseline: EEschematic (arXiv 2510.17002), its own MLLM pipeline (placement, optimisation, placement and
    # wiring VCoT) through the arm's model client; budget EESCH_OPTS
    "eeschematic": Arm("eeschematic", start="eeschematic"),
}

# Round 6b: the EEschematic arm's budget. The paper's caps (<= 10 placement VCoT rounds, <= 20 wiring rounds) are the
# pipeline's; max_llm_calls (the round-2 benchmark's guard) and max_seconds (per cell; also cut to the job deadline
# N2S_JOB_DEADLINE minus EESCH_FINISH_S, so a job is never killed before its drawing is checked) are our guards, and a
# hit is recorded (eeschematic.budget_hit). extend_devices: the port's R/C/L/D/I/BJT extension (round-2 setting; the
# record lists the devices drawn through it, i.e. the ones the strict release could not draw).
EESCH_OPTS = {"max_place_iters": 10, "max_wire_iters": 20, "max_llm_calls": 150, "max_seconds": 3600,
              "extend_devices": True}
EESCH_FINISH_S = 300

# {lib}: the circuit's symbol library and device table (_direct_lib; round 6b fairness fix, the rest is round 6)
DIRECT_HELP = """## Drawing format (JSON object "drawing"): you place every symbol and draw every wire yourself
{lib}
Symbols are never rotated; flipH mirrors (x -> w - x), flipV mirrors (y -> h - y). Coordinates are pixels on a 10-px
grid, y grows downward. nmos3/pmos3 imply the bulk on the ground/supply rail; use nmos4/pmos4 (pin b) otherwise.
{{"components": [{{"name": "<device name, or an id for gnd/vdd/port>", "symbol": "<library name>", "x": int, "y": int,
                  "flipH": bool, "flipV": bool, "net": "<for gnd/vdd/port: the net name>"}}],
 "labels": [{{"net": "<net>", "x": int, "y": int}}],
 "wires": [[[x, y], [x, y], ...]], "junctions": [[x, y]]}}
Every device exactly once with its exact name; wires are axis-aligned polylines whose ends touch pins, junctions or
other wires; crossing wires do not connect; equal labels connect; every port net needs a 'port' symbol."""


FINISH_FORMAT = """Finishing: the current drawing is given in this format. A label may carry "flipH"/"flipV" (mirrored as
drawn). A wire may be written {"net": "<net>", "pts": [[x, y], ...]}: the net is a hint for you, connectivity comes
from geometry only. A device's "attrs" are the engine's text-placement hints: keep them unless you move its text.
Net-name notes and the bulk-default legend are generated text, not part of the format; they are re-added
automatically. Answer {"problems": [str], "action": "revise"|"accept", "drawing": {...the complete drawing...} or
null}: "accept" when nothing a designer would rework is left."""


COMPACT_AREA_TARGET = 25000          # round 6c: area per device of compact development drawings (scripted, dev split)


def _warn(v) -> int:
    return int(((v.review or {}).get("metrics") or {}).get("warnings") or 0)


def _try_compact(s, wb, v, log, tag):
    """A compacted copy of version v when it is exact and adds no house-rule warning, else v."""
    try:
        c = wb.compact(v, tag=tag)
    except Exception as e:  # noqa: BLE001 - compaction is optional
        s.events.append({"compact_failed": f"{type(e).__name__}: {str(e)[:300]}"})
        return v
    if c is not None and c.electrical_ok and c.png.exists() and _warn(c) <= _warn(v):
        log(f"[{s.cid}] {tag}: v{c.idx} (from v{v.idx})")
        return c
    return v


def _finish(s, wb, client, a, log):
    """Round 6b v4: script finishing. The drawing the arm's policy selects is written in the direct drawing format
    (Workbench.get_drawing / llm_direct.from_schematic) and the model revises it for up to a.finish rounds, seeing the
    saved drawing, the electrical check and the house checks each time; every revision is submitted like the
    interactive tool set_drawing (built by xschem, verified, origin 'finish'). Returns the last exact finished
    version, or None (nothing revised / not exact / the drawing holds something the format cannot express)."""
    from ..model.base import Message, ModelRequest
    from .checks import findings_text
    from .prompts import finish_system_prompt
    base = s.select(a.selection)
    if base is None:
        s.events.append({"finish_skipped": "nothing deliverable"})
        return None
    sel = base                                      # the policy's choice: what 'w/o finishing' delivers
    if a.compact:                                   # round 6c: finishing starts from the compacted drawing
        base = _try_compact(s, wb, base, log, "compact0")
    try:
        obj, lib_doc, _gen = wb.drawing_json(base)
    except Exception as e:  # noqa: BLE001 - finishing is skipped, never approximated
        s.events.append({"finish_skipped": f"{type(e).__name__}: {str(e)[:400]}"})
        return None
    sysp = finish_system_prompt(DIRECT_HELP.format(lib=lib_doc) + "\n" + FINISH_FORMAT, rules=a.rules)
    s.events.append({"finish_base": sel.idx, "finish_start": base.idx, "t": round(time.perf_counter() - s.t0, 2)})
    log(f"[{s.cid}/{a.name}] finishing v{base.idx}")
    cur, cur_obj, out, note = base, obj, None, ""
    for k in range(1, a.finish + 1):
        ref = ""
        if k == 1:
            ref = ("## Circuit (for reference)\n" + s.brief_text) if a.brief else \
                ("## Input netlist (for reference)\n```\n" + s.netlist_text.strip() + "\n```")
        pics = picture_set(cur.png, findings=_marks(a, cur)) if a.image and cur.png.exists() else \
            {"images": [], "text": ""}
        shown = ("The image is the current drawing as saved by xschem." + ("\n" + pics["text"] if pics["text"] else "")
                 if pics["images"] else "")
        size = ""
        if a.compact:                               # round 6c: how stretched the drawing is, in numbers
            apd = ((cur.review or {}).get("metrics") or {}).get("area_per_device")
            if apd:
                size = (f"\n\n## Size\nThis drawing uses about {int(apd)} square units per device; compact designer-style "
                        f"drawings of such circuits use about {COMPACT_AREA_TARGET}. "
                        + ("Tighten it: move whole groups closer (rows and columns), shorten long runs, keep text clear."
                           if apd > 1.15 * COMPACT_AREA_TARGET else "Its size is fine; do not spread it out."))
        txt = (f"# Finishing round {k} of {a.finish}: cell `{s.cid}`\n\n{ref}\n\n{shown}{note}{size}\n\n"
               f"## Electrical check\n{(cur.lvs or {}).get('summary', '')}"
               + (f"\n\n## House-rule checks\n{findings_text(cur.review) if cur.review else ''}" if a.rules else "")
               + f"\n\n## Current drawing (JSON)\n```json\n{json.dumps(cur_obj)[:120000]}\n```\n"
               "Finish the drawing as a designer would. Answer: "
               '{"problems": [str], "action": "revise"|"accept", "drawing": {...} or null}')
        req = ModelRequest(system=sysp, messages=[Message("user", txt, images=pics["images"])],
                           tag=f"finish{k}:{s.cid}:{a.name}")
        r = _call(s, client, req, f"finish{k}")
        if not r.ok:
            log(f"[{s.cid}/{a.name}] finish {k} failed: {r.error}")
            break
        act = (r.data or {}).get("action")
        drawing = (r.data or {}).get("drawing")
        s.events.append({"finish_round": k, "action": act, "problems": (r.data or {}).get("problems", [])[:12]})
        if act != "revise" or not isinstance(drawing, dict):
            log(f"[{s.cid}/{a.name}] finish {k}: {act}")
            break
        v = wb.set_drawing(drawing, base=cur.idx, tag=f"fin{k}")
        log(f"[{s.cid}/{a.name}] finish {k}: ok={v.electrical_ok} score={v.score}")
        if v.electrical_ok and v.png.exists():
            cur, cur_obj, out, note = v, drawing, v, ""
        else:
            why = v.error or (v.lvs or {}).get("summary") or "not electrically exact"
            note = (f"\n\nYour last revision (fin{k}) was discarded: {str(why)[:800]}. The drawing shown is the last "
                    "exact one.")
    return out


def _marks(a, v):
    """The findings to mark on version v's picture (checks.ordered_findings ids), or None: only when the arm shows
    the house-rule checks (rules) and marks them."""
    if not (a.marks and a.rules and getattr(v, "review", None)):
        return None
    from .checks import ordered_findings
    return ordered_findings(v.review)


def ensure_ports(sch, c, rails=()):
    """Baselines that draw no I/O terminals: each missing interface port gets a net label ON one of its pins and a pin
    glyph in a column at the left margin, joined by name (no new wire, so nothing can short). Same rule for every
    such baseline, so the electrical check compares like with like."""
    from ..realize import _netlabel_symbol
    from ..schematic import Inst
    from ..symbols import LIB
    have = {i.net or i.label for i in sch.insts.values() if i.role == "port"}
    rails = set(rails)
    ports = [getattr(p, "name", p) for p in (getattr(getattr(c, "interface", None), "ports", None) or [])] or \
        list(c.ports or [])
    xs = [i.x for i in sch.insts.values()] or [0]
    ys = [i.y for i in sch.insts.values()] or [0]
    x0, y0 = min(xs) - 120, min(ys)
    added = []
    by = {d.name: d for d in c.devices}
    for net in ports:
        if net in have or net in rails:
            continue
        pin = None
        for i in sch.insts.values():
            if i.role != "device" or i.dev not in by:
                continue
            for sr in i.sym.pins:
                if by[i.dev].pins.get(i.pin_map.get(sr, sr)) == net:
                    pin = i.pin_xy(sr)
                    break
            if pin:
                break
        if pin is None:
            continue
        ls = _netlabel_symbol(net)
        sch.add(Inst(id=f"plab_{net}", sym=ls, x=pin[0], y=pin[1] - ls.h, role="netlabel", net=net, label=net))
        sym = LIB["port"]
        y = y0 + 30 * len(added)
        sch.add(Inst(id=f"port_{net}", sym=sym, x=x0 - sym.w, y=y - 5, role="port", net=net, label=net))
        added.append(net)
    return added


def baseline_cfg(eng):
    """Round 6b (fairness, review findings 26/27): the engine configuration the baselines (ELK, the direct library)
    choose their symbols under - the r3 configuration Engine.draw_plan draws with, carrying the engine's round-6b bulk
    switches (realize.BULK_POLICY_SWITCHES), so an ablation that switches a rule off removes it from the baselines too."""
    from ..config import profile
    from ..realize import BULK_POLICY_SWITCHES
    off = {k: False for k in BULK_POLICY_SWITCHES if getattr(eng.cfg, k, True) is False}
    return profile("r3").replace(containers="off", representation=off)


def elk_drawing(eng):
    """The ELK arm's drawing (round 6b, review finding 26): baselines.elk.run of the engine's circuit under the
    engine's configuration (baseline_cfg: its symbol rules and rail glyphs), then a pin glyph for every interface
    port the drawing does not show (ensure_ports). The rails ELK drew as glyphs carry their names; a rail of the
    engine's rail context that is not a railspec rail is routed as a net, as the engine draws it (e.g. the port 'vps'
    of a sense-amplifier cell), and is a port like any other. Returns (sch, ports added)."""
    from ..baselines import elk
    from ..symbols import RAIL_GLYPHS
    with eng.ctx.rails_ctx():
        sch = elk.run(eng.c, cfg=baseline_cfg(eng))
    drawn = {i.net for i in sch.insts.values() if i.role in RAIL_GLYPHS and i.net}
    return sch, ensure_ports(sch, eng.c, drawn)


def _ee_budget(opts: dict) -> dict:
    """EESCH_OPTS with max_seconds cut to the job deadline (N2S_JOB_DEADLINE, epoch seconds, set by the bench runner)
    minus EESCH_FINISH_S for the deterministic finish and the checks."""
    import os
    o = dict(opts)
    dl = os.environ.get("N2S_JOB_DEADLINE")
    if dl:
        try:
            left = float(dl) - time.time() - EESCH_FINISH_S
        except ValueError:
            left = None
        if left is not None:
            o["max_seconds"] = round(max(0.0, min(float(o.get("max_seconds") or 1e12), left)), 1)
    return o


def _run_eeschematic(s, client, a, log) -> dict:
    """The 'eeschematic' arm (round 6b). EEschematic's own pipeline (n2s.baselines.eeschematic.run: placement,
    optimisation, ports, deterministic wiring, placement VCoT, wiring VCoT, junctions, source column) on the engine's
    circuit, every model call a ModelRequest through the arm's client and recorded by _call like any arm's call; then
    the drawing goes through the same path as ELK's: a pin glyph for every interface port it does not show
    (ensure_ports), house xschem objects, xschem build, save, reopen, xschem netlist, name-bound compare, Netgen, house
    review. Devices the pipeline has no model for are the baseline's failure (a failed version, no model call); a
    device the model left out stays out (the electrical check fails). Returns the session record."""
    from ..baselines import eeschematic as ee
    from ..symbols import RAIL_GLYPHS
    from .engine import Draft
    opts = _ee_budget(EESCH_OPTS)
    rec_ee = {"opts": opts}
    extra = {"arm_cfg": a.__dict__, "eeschematic": rec_ee, "model_failed": None}
    cannot = ee.cannot_express(s.eng.c, opts["extend_devices"])
    if cannot:
        rec_ee["cannot_express"] = cannot
        extra["baseline_failed"] = "EEschematic cannot express: " + "; ".join(cannot)
        s._record("eeschematic", "eeschematic", build={"ok": False, "error": extra["baseline_failed"][:800]})
        log(f"[{s.cid}/{a.name}] eeschematic: cannot express {len(cannot)} device(s): {'; '.join(cannot)[:200]}")
        return s.finalize(a.selection, extra=extra)
    run_opts = {k: x for k, x in opts.items() if k not in ("max_place_iters", "max_wire_iters")}
    t0 = time.perf_counter()
    with s.eng.ctx.rails_ctx():                 # the engine's rails decide EEschematic's one VDD and one GND
        sch, info = ee.run(s.eng.c, None, opts["max_place_iters"], opts["max_wire_iters"], tag=f"{s.cid}:{a.name}",
                           client=client, call=lambda req, kind: _call(s, client, req, kind), **run_opts)
    schema, netlist = info.pop("schema", None), info.pop("netlist", None)
    (s.out / "eeschematic.json").write_text(json.dumps({"netlist": netlist, "schema": schema, "info": info}, indent=1,
                                                       default=str), encoding="utf-8")
    drawn_devs = {i.dev for i in sch.insts.values() if i.role == "device"}
    rec_ee.update({k: info.get(k) for k in (
        "llm_calls", "llm_cached", "llm_failed", "llm_in", "llm_out", "cost_usd", "calls_by_step", "budget_hit",
        "place_iters", "place_modifications", "place_check_passed", "wire_iters", "wire_corrections_applied",
        "wire_check_passed", "check_passed", "device_overlaps_initial", "json_fallbacks", "json_failures",
        "render_errors", "extended_devices", "helper_supply", "extra_rails", "stage", "n_components", "n_wires")})
    rec_ee["errors"] = (info.get("errors") or [])[:30]
    rec_ee["pipeline_s"] = round(time.perf_counter() - t0, 1)
    rec_ee["undrawn_devices"] = sorted(d.name for d in s.eng.c.devices if d.name not in drawn_devs)
    rec_ee["unclassified_components"] = list(sch.meta.get("ee_unsupported", []))
    rec_ee["unresolved_wires"] = sch.meta.get("ee_unresolved_wires", 0)
    if info.get("llm_failed"):
        extra["model_failed"] = f"{info['llm_failed']} EEschematic call(s) failed: " + \
            next((e for e in rec_ee["errors"] if "model call failed" in e), "")[:300]
    if not drawn_devs:
        extra["baseline_failed"] = "EEschematic produced no placement: " + "; ".join(rec_ee["errors"][:3])[:600]
        s._record("eeschematic", "eeschematic", build={"ok": False, "error": extra["baseline_failed"]})
        log(f"[{s.cid}/{a.name}] eeschematic: no drawing ({extra['baseline_failed'][:200]})")
        return s.finalize(a.selection, extra=extra)
    drawn = {i.net for i in sch.insts.values() if i.role in RAIL_GLYPHS and i.net}
    rec_ee["ports_added"] = ensure_ports(sch, s.eng.c, drawn)
    s.events.append({"ports_added": rec_ee["ports_added"]})
    try:
        v = s.from_draft(Draft(sch=sch, pl=None, labels=frozenset(), port_sides={}, verified=True, rung=0,
                               source="eeschematic"), "eeschematic", plan=None, present=False)
    except Exception as e:  # noqa: BLE001 - a drawing the house writer / xschem cannot take is a failed version
        v = s._record("eeschematic", "eeschematic", build={"ok": False, "error": f"unbuildable drawing: "
                                                                                 f"{type(e).__name__}: {str(e)[:600]}"})
    log(f"[{s.cid}/{a.name}] eeschematic: ok={v.electrical_ok} score={v.score} calls={info.get('llm_calls')} "
        f"place_iters={info.get('place_iters')} wire_iters={info.get('wire_iters')} budget_hit={info.get('budget_hit')}")
    return s.finalize(a.selection, extra=extra)


def _direct_lib(c, cfg=None):
    """The {lib} section of DIRECT_HELP for circuit c. Round 6b fairness fix (changes the direct baseline after round
    6): no longer the fixed 21-symbol list of llm_direct._library_doc (no cell / black-box symbol, no npn4/pnp4, no
    switch glyphs: every direct failure of round 6 was such a missing symbol) but llm_direct.direct_library(c): every
    symbol the engine can draw the circuit's devices with (under the engine's bulk policy, cfg = baseline_cfg), its
    pins, and the devices with the symbols that draw them."""
    from ..baselines.llm_direct import direct_library
    return direct_library(c, cfg=cfg).doc()


def _direct_draft(obj, c, cfg=None):
    """Round 6b: the drawing is resolved against the circuit's library; an unknown symbol, a component that is no
    device, or a device drawn without all its terminals raises DirectDrawingError (recorded as a failed build of the
    version by run(); round 6 skipped such a component silently)."""
    from ..baselines.llm_direct import to_schematic
    from .engine import Draft
    sch = to_schematic(obj or {}, c.name, c=c, cfg=cfg)
    for i in sch.insts.values():
        if i.role == "port" and not i.flipH:
            pass
    return Draft(sch=sch, pl=None, labels=frozenset(), port_sides={}, verified=True, rung=0, source="direct")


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
    """The rules draft as a plan. Its ports were placed by the engine's own heuristic (beside their nets), so they
    are exported as 'auto': 'left'/'right' would move every port to the drawing's outer edge on the first redraw and
    the repair / review arms would start from a different drawing than the rules draft (integrity review)."""
    from .plan import from_placement
    return from_placement(d.pl, d.labels, {n: "auto" for n in d.port_sides}, source="rules")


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


RETRY_WAIT = (10, 40)          # seconds before the 2nd and 3rd attempt of a failed model call (transient errors)


def _call(s, client, req, kind):
    t0 = time.perf_counter()
    attempts = 0
    for wait in (0,) + RETRY_WAIT:
        if wait:
            time.sleep(wait)
        attempts += 1
        try:
            r = client.complete(req)
        except Exception as e:  # noqa: BLE001 - a provider error is a failed call, never a crashed job
            from ..model.base import ModelResponse
            r = ModelResponse("", "?", getattr(req, "model", "") or "", error=f"{type(e).__name__}: {str(e)[:300]}")
        if r.ok:
            break
    rec = {"kind": kind, "tag": req.tag, "ok": r.ok, "error": r.error, "usage": r.usage, "cost_usd": r.cost_usd,
           "latency_s": round(r.latency_s, 2), "cached": r.cached, "wall_s": round(time.perf_counter() - t0, 2),
           "attempts": attempts,
           "model_served": sorted(((r.raw or {}).get("modelUsage") or {}).keys()) or getattr(r, "model", None),
           "permission_denials": len((r.raw or {}).get("permission_denials") or [])}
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
            # 'where' is sorted alphabetically; the roles are in the message ("cascode UP ... above/below LO")
            import re as _re
            m = _re.search(r"cascode (\S+) is not drawn directly above/below (\S+)", f["msg"])
            up, lo = (m.group(1), m.group(2)) if m else (f["where"][1], f["where"][0])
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


# ---------------------------------------------------------------------------------------------- judge (round 6b)
def _judge(s, client, a, sysp, log) -> dict:
    """The model chooses among the electrically exact sample drawings, as a designer choosing the drawing to keep:
    from their pictures (a.judge 'image') or from their plans and checks only ('text'). Returns
    {'choice': version idx | None, 'why', 'candidates', 'ok'}."""
    from ..model.base import Message, ModelRequest
    from .checks import findings_text
    from .plan import grid_text
    cands = [v for v in s.versions if v.electrical_ok and v.png.exists() and v.tag.startswith("plan")]
    if len(cands) < 2:
        return {"choice": cands[0].idx if cands else None, "why": "fewer than two candidates", "candidates":
                [v.idx for v in cands], "ok": True}
    L = [f"# Choose the drawing to keep: cell `{s.cid}`", "", s.brief_text, "",
         f"There are {len(cands)} candidate drawings of this circuit, each made from a different floor plan of yours "
         "and saved by xschem; all are electrically identical to the netlist."]
    if a.judge == "image":
        L.append("The images are the candidates in this order: " + ", ".join(f"v{v.idx}" for v in cands) + ".")
    for v in cands:
        L += ["", f"## Candidate v{v.idx}", findings_text(v.review, limit=12) if v.review else ""]
        if a.judge == "text" and v.plan is not None:
            L += ["```", grid_text(v.plan, s.eng.c), "```"]
    L += ["", "Choose the drawing a senior analog designer would keep with the least rework: functional grouping, "
          "device directions, mirror and differential structure, bias branches, signal flow and feedback paths as "
          "designers draw this circuit (house rules) first, readability second.",
          'Answer: {"choice": <version index, e.g. ' + str(cands[0].idx) + '>, "why": str}']
    req = ModelRequest(system=sysp, messages=[Message("user", "\n".join(L), images=[str(v.png) for v in cands]
                                                      if a.judge == "image" else [])],
                       tag=f"judge:{s.cid}:{a.name}")
    r = _call(s, client, req, "judge")
    out = {"candidates": [v.idx for v in cands], "ok": r.ok, "choice": None, "why": ""}
    try:
        ch = int(str((r.data or {}).get("choice", "")).lstrip("v"))
    except ValueError:
        ch = None
    if r.ok and ch in out["candidates"]:
        out.update(choice=ch, why=str((r.data or {}).get("why", ""))[:600])
    log(f"[{s.cid}/{a.name}] judge: choice v{out['choice']} of {out['candidates']}")
    return out


# ---------------------------------------------------------------------------------------------- the loop
def run(deck, out_dir, arm: str | Arm, client=None, cid: str | None = None, seed: int = 0, log=print,
        engine=None, workdir=None, c_ref=None, cell: str | None = None) -> dict:
    from ..model.base import Message, ModelRequest
    from .plan import grid_text, validate
    from .prompts import plan_request, review_request, system_prompt
    from .session import Session
    a = ARMS[arm] if isinstance(arm, str) else arm
    if a.needs_model and client is None:
        raise ValueError(f"arm {a.name} needs a model client")
    from .feedback import version_text
    from .workbench import Budget, Workbench
    s = Session(deck, out_dir, cid, a.name, seed=seed, engine=engine, workdir=workdir, c_ref=c_ref, cell=cell)
    s.house_select = a.rules              # round 6b v3: the house rules also choose among the engine's variants
    if a.engine:                                  # arm-level engine switches (ablations); recorded in the session
        s.eng.cfg = replace(s.eng.cfg, **dict(a.engine))
        s.events.append({"engine_switches": dict(a.engine)})
    # round 6b: every step goes through the workbench - the same tools, feedback and delivery rule as the agent
    # drivers and the command line; the fixed driver counts its own rounds, so the workbench budget is open
    wb = Workbench(s, Budget.open(), rules=a.rules, image=a.image, tcl=a.tcl, marks=a.marks)
    sysp = system_prompt(rules=a.rules, tcl=a.tcl, ops=a.ops)
    # the first plan never depends on the reviewer's options (editor scripts, operations): every arm that starts from
    # the model with the same rules/brief settings sends the SAME plan request and shares its reply
    sysp_plan = system_prompt(rules=a.rules, tcl=False, ops=False)
    rails = s.facts.get("supply", []) + s.facts.get("ground", [])
    understanding = None
    model_failed = None
    cur_plan = None
    draft0 = None
    try:
        if a.start == "rules" or a.draft_hint:
            draft0 = s.eng.rules_draft(budget=_budget(a.budget_scale))
            cur_plan = _plan_of_draft(draft0)
            if a.start == "rules":
                v = s.from_draft(draft0, "rules", plan=cur_plan)
                log(f"[{s.cid}/{a.name}] rules: ok={v.electrical_ok} score={v.score}")
                if a.rounds > 0:
                    # repair / review arms change the draft through the plan path: first the UNMODIFIED plan redrawn
                    # by that path (version 'redraw'), so a gain can be split into redraw / repair / review
                    # (scripts/r6_reselect.py derives 'rules_redraw' = best of the rules draft and its redraw)
                    v = wb.draw_plan(cur_plan, tag="redraw")
                    log(f"[{s.cid}/{a.name}] redraw: ok={v.electrical_ok} score={v.score}")
        if a.start == "model":
            ex_text = ""
            if a.exemplars:                     # the circuit's pair id = its deck's directory (top cell / flat deck)
                from .exemplars import exemplars_text, pair_of
                pid, top = pair_of(s.deck)
                ex_text = exemplars_text(pid, c=s.eng.c, st=s.eng.ctx.st, top=top)
                s.events.append({"exemplars": bool(ex_text)})
            req = ModelRequest(system=sysp_plan, messages=[Message("user", plan_request(
                s.cid, s.brief_text, draft_grid=grid_text(cur_plan, s.eng.c) if (a.draft_hint and cur_plan) else None,
                with_brief=a.brief, netlist_text=s.netlist_text, rules=a.rules, exemplars=ex_text))],
                tag=f"plan:{s.cid}:{a.name}")
            r = _call(s, client, req, "plan")
            if not r.ok or not isinstance((r.data or {}).get("plan"), dict):
                log(f"[{s.cid}/{a.name}] plan call failed: {r.error}")
                s.events.append({"plan_failed": r.error})
                model_failed = f"plan call failed: {r.error or 'no plan in the reply'}"   # reported, never hidden
                draft0 = draft0 or s.eng.rules_draft()
                cur_plan = _plan_of_draft(draft0)
                v = s.from_draft(draft0, "rules_fallback", plan=cur_plan)
            else:
                understanding = r.data.get("understanding")
                (s.out / "understanding.json").write_text(json.dumps(understanding, indent=1), encoding="utf-8")
                cur_plan = validate(r.data["plan"], s.eng.c, rails=rails, source="model")
                v = wb.draw_plan(cur_plan, tag="plan")
                log(f"[{s.cid}/{a.name}] plan: ok={v.electrical_ok} score={v.score} repairs={len(cur_plan.repairs)} "
                    f"fidelity={(v.fidelity or {}).get('honoured')}")
                for k in range(2, a.samples + 1):     # independent samples: the same request + a sample marker
                    reqk = ModelRequest(system=sysp_plan, messages=[Message("user", req.messages[0].text +
                                        f"\n\n(Independent attempt {k} of {a.samples}: plan it afresh.)")],
                                        tag=f"plan{k}:{s.cid}:{a.name}")
                    rk = _call(s, client, reqk, f"plan{k}")
                    if rk.ok and isinstance((rk.data or {}).get("plan"), dict):
                        pk = validate(rk.data["plan"], s.eng.c, rails=rails, source="model")
                        vk = wb.draw_plan(pk, tag=f"plan_s{k}")
                        log(f"[{s.cid}/{a.name}] plan sample {k}: ok={vk.electrical_ok} score={vk.score}")
        if a.start == "elk":
            from .engine import Draft
            sch, added = elk_drawing(s.eng)             # round 6b: the engine's symbol rules and switches
            s.events.append({"ports_added": added})
            v = s.from_draft(Draft(sch=sch, pl=None, labels=frozenset(), port_sides={}, verified=True, rung=0,
                                   source="elk"), "elk", plan=None, present=False)
            log(f"[{s.cid}/{a.name}] elk: ok={v.electrical_ok} score={v.score}")
            return s.finalize(a.selection, extra={"arm_cfg": a.__dict__})
        if a.start == "eeschematic":
            return _run_eeschematic(s, client, a, log)
        if a.start == "direct":
            from .prompts import direct_system_prompt
            bcfg = baseline_cfg(s.eng)                  # round 6b: the engine's bulk policy and switches
            with s.eng.ctx.rails_ctx():                 # the circuit's rails decide which 3-terminal glyphs are legal
                lib_doc = _direct_lib(s.eng.c, bcfg)
            sysp = direct_system_prompt(DIRECT_HELP.format(lib=lib_doc), rules=a.rules)
            circuit = s.brief_text if a.brief else ("## Input netlist\n```\n" + s.netlist_text.strip() + "\n```")
            txt = (f"# Task: draw the schematic of cell `{s.cid}`\n\n{circuit}\n\n"
                   'Answer: {"understanding": {...}, "drawing": {...drawing format...}}')
            req = ModelRequest(system=sysp, messages=[Message("user", txt)], tag=f"direct:{s.cid}:{a.name}")
            r = _call(s, client, req, "direct")
            obj = (r.data or {}).get("drawing") if r.ok else None
            if not r.ok:
                model_failed = f"direct call failed: {r.error}"

            def _draw(o, tag):
                try:
                    with s.eng.ctx.rails_ctx():
                        dr = _direct_draft(o, s.eng.c, bcfg)
                    return s.from_draft(dr, tag, plan=None, present=False)
                except Exception as e:  # noqa: BLE001 - a malformed drawing is a failed version, not a crashed job
                    # round 6b: room for the DirectDrawingError list (up to 8 problems: symbol / device / pins)
                    return s._record(tag, "direct", build={"ok": False, "error": f"malformed drawing: "
                                                                                f"{type(e).__name__}: {str(e)[:800]}"})
            cur = _draw(obj, "direct")
            good_obj = obj if cur.png.exists() else None
            log(f"[{s.cid}/{a.name}] direct: ok={cur.electrical_ok} score={cur.score}")
            for k in range(1, a.rounds + 1):
                from .checks import findings_text
                note = ""
                if not cur.png.exists():
                    good = [x for x in s.versions if x.png.exists()]
                    if not good:
                        # round 6b (fairness): nothing built yet - the model still sees why and may fix its drawing,
                        # as our own loop sees a failed build (round 6 stopped here; it then also dropped unknown
                        # symbols silently, so this case rarely arose)
                        if obj is None:
                            break
                        note = (f"\n\n## Note\nYour drawing ({cur.tag}) could not be built: "
                                f"{(cur.error or 'build failed')[:800]}. There is no picture yet.")
                    else:
                        note = (f"\n\n## Note\nYour last drawing ({cur.tag}) could not be built: "
                                f"{(cur.error or 'build failed')[:800]}. The drawing shown is the last one that was "
                                f"built (v{good[-1].idx}).")
                        cur, obj = good[-1], good_obj
                issues = "; ".join(((cur.lvs or {}).get("name_bound") or {}).get("issues", [])[:15])
                ref = (("## Circuit (for reference)\n" + s.brief_text) if a.brief else
                       ("## Input netlist (for reference)\n```\n" + s.netlist_text.strip() + "\n```")) if k == 1 else ""
                pics = picture_set(cur.png, findings=_marks(a, cur)) if cur.png.exists() else \
                    {"images": [], "text": ""}
                shown = ("The image is your drawing as saved by xschem." + ("\n" + pics["text"] if pics["text"] else "")
                         if cur.png.exists() else "")
                txt = (f"# Review round {k} of {a.rounds}: cell `{s.cid}`\n\n{ref}\n\n{shown}{note}\n\n"
                       f"## Electrical check\n{(cur.lvs or {}).get('summary', cur.error)}\n{issues}"
                       + (f"\n\n## House-rule checks\n{findings_text(cur.review) if cur.review else ''}" if a.rules
                          else "") +
                       f"\n\n## Your current drawing (JSON)\n```json\n{json.dumps(obj)[:60000]}\n```\nFix every "
                       "electrical error first, then readability. Answer: "
                       '{"problems": [str], "action": "revise"|"accept", "drawing": {...} or null}')
                req = ModelRequest(system=sysp, messages=[Message("user", txt, images=pics["images"])],
                                   tag=f"directrev{k}:{s.cid}:{a.name}")
                r = _call(s, client, req, f"review{k}")
                if not r.ok or (r.data or {}).get("action") == "accept" or not isinstance((r.data or {}).get("drawing"), dict):
                    break
                obj = r.data["drawing"]
                cur = _draw(obj, f"drev{k}")
                if cur.png.exists():
                    good_obj = obj
                log(f"[{s.cid}/{a.name}] direct review {k}: ok={cur.electrical_ok} score={cur.score}")
            rec = s.finalize(a.selection, extra={"arm_cfg": a.__dict__, "model_failed": model_failed})
            return rec
        judged = None
        if a.judge and a.samples > 1:
            judged = _judge(s, client, a, sysp_plan, log)
        cur = s.versions[-1]
        if a.samples > 1:                           # review the best exact sample (house score), not the last one
            ok = [v for v in s.versions if v.electrical_ok and v.png.exists()]
            if ok:
                cur = min(ok, key=lambda v: (v.score if v.score is not None else 1e9, v.idx))
            if a.selection == "consensus":          # round 6b (v2): the sample the others agree with most
                anc = s.consensus_anchor()
                if anc is not None and anc.png.exists():
                    cur = anc
                    log(f"[{s.cid}/{a.name}] consensus sample: v{anc.idx} ({anc.tag})")
        note = ""
        for k in range(1, a.rounds + 1):
            if not cur.png.exists():                # the last revision / edit could not be built: continue from the
                good = [x for x in s.versions if x.png.exists()]    # last drawing that was, and say so
                if not good:
                    break
                note = (f"Your last action ({cur.tag}) could not be built: {(cur.error or 'build failed')[:300]}. "
                        f"The drawing shown is the last one that was built (v{good[-1].idx}).")
                cur = good[-1]
            if a.reviewer == "autofix":
                newp, acts = autofix(cur.plan or cur_plan, cur, s.facts, s.eng.c)
                if not acts:
                    s.events.append({"autofix_round": k, "actions": []})
                    break
                cur = wb.draw_plan(newp, tag=f"fix{k}", parent=cur.idx)
                s.events.append({"autofix_round": k, "actions": acts})
                log(f"[{s.cid}/{a.name}] fix{k}: {len(acts)} actions ok={cur.electrical_ok} score={cur.score}")
                continue
            ref = ""
            if k == 1:                              # the circuit once, in the form this arm's plan request had it
                ref = ("## Circuit (for reference)\n" + s.brief_text) if a.brief else \
                    ("## Input netlist (for reference)\n```\n" + s.netlist_text.strip() + "\n```")
            pics = picture_set(cur.png, findings=_marks(a, cur)) if a.image and cur.png.exists() else \
                {"images": [], "text": ""}
            txt = review_request(s.cid, k, a.rounds, version_text(s, cur, rules=a.rules), image=a.image, ops=a.ops,
                                 tcl=a.tcl, geometry=geometry_text(cur.sch) if a.tcl else "", brief_text=ref,
                                 rules=a.rules, note=note, structure_rule=a.selection == "structure",
                                 picture_text=pics["text"])
            note = ""
            req = ModelRequest(system=sysp, messages=[Message("user", txt, images=pics["images"])],
                               tag=f"review{k}:{s.cid}:{a.name}")
            r = _call(s, client, req, f"review{k}")
            if not r.ok:
                log(f"[{s.cid}/{a.name}] review {k} failed: {r.error}")
                break
            act = (r.data or {}).get("action")
            s.events.append({"review_round": k, "action": act, "problems": (r.data or {}).get("problems", [])[:12],
                             "n_ops": len((r.data or {}).get("ops") or []) if isinstance((r.data or {}).get("ops"), list)
                             else 0})
            if act == "accept":
                log(f"[{s.cid}/{a.name}] review {k}: accept")
                break
            if act == "ops" and a.ops and isinstance((r.data or {}).get("ops"), list):
                try:
                    cur = wb.apply_ops(r.data["ops"], base=cur.idx, tag=f"ops{k}")
                except ValueError as e:             # nothing applicable: say so next round, keep the drawing
                    note = f"None of your operations could be applied: {str(e)[:600]}"
                    s.events.append({"review_round": k, "ops_rejected": str(e)[:600]})
                    log(f"[{s.cid}/{a.name}] review {k}: ops rejected")
                    continue
            elif act == "edit" and a.tcl and (r.data or {}).get("tcl"):
                cur = s.from_tcl(r.data["tcl"], f"edit{k}", base=cur)
            elif act in ("revise", "edit", "ops") and isinstance((r.data or {}).get("plan"), dict):
                newp = validate(r.data["plan"], s.eng.c, rails=rails, source="model")
                cur = wb.draw_plan(newp, tag=f"rev{k}", parent=cur.idx)
            else:
                log(f"[{s.cid}/{a.name}] review {k}: unusable action {act!r}")
                break
            log(f"[{s.cid}/{a.name}] review {k}: {act} ok={cur.electrical_ok} score={cur.score}")
        extra = {"arm_cfg": a.__dict__, "understanding": understanding, "model_failed": model_failed,
                 "driver": "fixed"}
        fin = _finish(s, wb, client, a, log) if a.finish else None
        if a.compact:                               # round 6c: close the bands finishing left
            last = fin if fin is not None else s.select(a.selection)
            if last is not None:
                c = _try_compact(s, wb, last, log, "compact1")
                if c is not last:
                    fin = c
        if fin is not None:
            rec = wb.finalize(version=fin.idx, extra=extra)
        elif judged is not None:
            extra["judge"] = judged
            rec = wb.finalize(version=judged["choice"], extra=extra) if judged.get("choice") is not None else \
                wb.finalize(a.selection, extra=extra)
        else:
            rec = wb.finalize(a.selection, extra=extra)
    finally:
        s.close()
    return rec


__all__ = ["Arm", "ARMS", "run", "autofix", "geometry_text"]
