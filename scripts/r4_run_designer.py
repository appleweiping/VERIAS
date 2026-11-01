"""Round 4 / E4: designer-search arms on the fixed ALIGN twelve (formal_v4 inputs, R3b unique budget).

An arm is `<intent>[+flag...]`:
  intent  rules | <dir>          rules = n2s.intent.rule_intent; <dir> = folder of validated intent records
                                 (<dir>/<cid>.json, e.g. written by scripts/r4_llm_intent.py)
  flags   coax                   coaxial band composition (off by default: no DEV benefit, kept as an ablation)
          dropport               labelled port nets lose their port terminal (round-3 behaviour)
          noctrl                 no control proposals (intent proposals + shared refill only)
          noprop                 no intent proposals (objective only; intent label seeding rides on them, so it goes too)
          nolabels               intent label nets not seeded
          jsel                   select by the R3b (K, S) key instead of the designer objective
          skills                 executable designer conventions applied to the intent (n2s.intent.apply_skills)
          e:<flag>               engine-component ablation (E3): a probe.m3.config FLAGS entry, e.g. e:nosym
          r5                     round 5 (ALIGN review): every round-5 drawing convention (rail buses, ...)
          railbus                round 5: rail pins of one row joined by one bus with one glyph
          seriescols             round 6 (ablation, off): a lone device stacked over its only same-kind series partner
          noporttap              round 6: output pins between stacked devices hung off a pin, not tapped mid-wire
          bodysource             round 6: every bulk tied to its own source drawn with the body-tied 3-terminal glyph
          xcinner                round 7: a cross-coupled pair of an axis group drawn nearest the axis (latch innermost)
          facelock               round 7: a facing current mirror is never flipped apart by a later flip move
          portaxis               round 7: port sides judged against the pins' own symmetry axis; bias gate bars keep their pin
          splitstack             round 7: a split transistor (two same-gate MOS in series, nothing else on the node) is one stack
          refmirror              round 7: a current-mirror reference drawn in its outputs' row, left of them, facing (objective)
          pairsizes              round 7: mirror pairs by canonical sizes (own-name size parameters), partners across kinds on drain nodes
          loadmirror             round 7: two stages joined by a load current mirror get no above/below relation (side by side)
          flowmiss               round 7: objective term - the upper device of a private series stack is drawn above the lower
          axispair               round 7: objective - axis_excess counts every pair off the main axis of its group
          outnotrail             round 7: a port named as an output is never inferred as a rail by topology
          railaware              round 7: the leaf placement sees the role map's rails (a topology supply like vps), not names only
          endsfree               round 7: objective - a two-terminal passive pair mirrored with swapped ends counts as mirrored
          r7                     round 7: every accepted round-7 flag (R7_FLAGS); 'no<flag>' leaves one out
          labelfree              round 7: intent proposals' leaves: the intent's label nets (clocks, phases) carry no wire length
          halves                 round 7: intent proposals' leaves: mirror pairs keep their halves (equal-cost re-solve, band blocks)
          bridgeaxis             round 7: intent proposals' leaves: an unpaired device on two mirror-image nets sits on the axis
                                 (the three: an intent proposal drawn by these conventions falls back to today's leaves when its
                                 drawing does not verify on the pitch ladder with the intent's label nets drawn as labels)
          railrun                round 7: a rail bus only over a run of rail pins with no other net's pin between them
          railtee                round 7: before the all-label fallback, the ladder with a local rail glyph per pin
          raillab                round 7: then (before the all-label fallback) rail pins as labels, signals wired
          railintent             round 7: railtee / raillab only for intent-compiled arrangements and their moves
Each job writes <out>/<cid>__<arm-tag>__s<seed>/{row.json, candidates.json, cand_<idx>.drawio, selected.drawio}; the
selected candidate is cand_<selected_idx>; selected.drawio (round 5) is the delivered drawing after the final left/right
mirror decision (before round 5 that mirror was not saved and deliverables were exported from cand_<selected_idx>).

usage: python scripts/r4_run_designer.py --out RUN --arms rules,rules+nocoax [--ids ...] [--seeds 0,100] [--workers 6]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "src", ROOT / "scripts"):
    sys.path.insert(0, str(p))

FV4 = ROOT / "results/round3b_final/formal_v4"


def tag_of(arm: str) -> str:
    return re.sub(r"[^A-Za-z0-9_+.-]", "_", arm.replace("/", "_").replace("\\", "_"))[-60:]


# round 7: the conventions and fixes accepted by the round-7 gate (refine-logs/round7/REVIEW_4.md); arm 'rules+r5+r7'
R7_FLAGS = ("facelock", "portaxis", "refmirror", "pairsizes", "loadmirror", "flowmiss", "axispair", "labelfree",
            "halves")


def job(cid: str, arm: str, seed: int, out: str, inputs: str = "") -> dict:
    from n2s.drawio import to_drawio
    from n2s.intent import apply_skills, rule_intent, validate
    from n2s.search import arrangement_context
    from probe.m3.designer_search import run_designer_method
    from probe.m3.unique_search import UniqueBudget
    from run_align_deepseek import load_item
    t0 = time.perf_counter()
    src, *flags = arm.split("+")
    if "r7" in flags:                   # round 7: every accepted round-7 convention ('no<flag>' switches one off)
        flags += [f for f in R7_FLAGS if f not in flags and "no" + f not in flags]
    d = Path(out) / f"{cid}__{tag_of(arm)}__s{seed}"
    d.mkdir(parents=True, exist_ok=True)
    try:
        item = load_item(Path(inputs or FV4 / "inputs") / (cid.removeprefix("al_") + ".sp"))
        if "r5" in flags and "notoposupply" not in flags:   # review 2: supplies that no name declares (vps)
            from n2s.intent import topology_supplies
            item["declared_supply"] = topology_supplies(item["circuit"])
        if "outnotrail" in flags:               # round 7: an output port is never inferred as a rail
            item["out_not_rail"] = True
        eflags = [f[2:] for f in flags if f.startswith("e:")]
        if eflags:  # E3 engine-component ablation: arrangement_context's config plus one probe flag per component,
            from probe.m3.config import ProbeConfig, with_flags  # applied before the context is built
            from probe.m3.context import build_ctx
            ctx = build_ctx(item, with_flags(ProbeConfig(seed_block=seed, gate="verified", production=True,
                                                         llm_pairs="on"), eflags))
        else:
            ctx = arrangement_context(item, seed_block=seed)
        if "r5" in flags:                      # round 5: mirror pairs the recognizer missed (n2s.mirror_pairs)
            from n2s.mirror_pairs import add_to_context
            ctx._r5_roles = rule_intent(ctx, "r5").port_roles
            ctx._r7_pairs = "pairsizes" in flags   # round 7: canonical sizes, cross-kind drain-node partners
            ctx._r7_loadmirror = "loadmirror" in flags   # round 7: load-mirror-linked stages not stacked
            add_to_context(ctx)
        if src == "rules":
            it = rule_intent(ctx, "r5" if "r5" in flags else "r4")
            if "r5" in flags and "nounify" not in flags:   # review 2: one axis per differential signal path
                from n2s.mirror_pairs import unify_axis_groups
                unify_axis_groups(ctx, it.axis_groups)
        else:
            rec = json.loads((Path(src) / f"{cid}.json").read_text(encoding="utf-8"))
            if rec.get("status", "ok") != "ok" or "raw" not in rec:
                raise RuntimeError(f"intent record unusable: {rec.get('status')} {rec.get('error', '')}")
            it = validate(rec["raw"], ctx.c, source=rec.get("source", "llm"))
        if "bridgeaxis" in flags:               # round 7 (cmp-place E): bridges across the halves on the axis
            from n2s.mirror_pairs import axis_bridges
            ctx._r7_bridges = axis_bridges(ctx)
        if "skills" in flags:
            it = apply_skills(it, ctx.c)
        if "refmirror" in flags:                # round 7: current-mirror references (candidate convention)
            from n2s.intent import reference_mirrors
            it.references = reference_mirrors(ctx.c, set(ctx.rm.supply) | set(ctx.rm.ground))
        if "flowmiss" in flags:                 # round 7: private series stacks drawn top-down (objective)
            from n2s.intent import series_stacks
            it.stacks = series_stacks(ctx)
        if "axispair" in flags:                 # round 7: axis excess counted per pair (objective)
            it.axis_per_pair = True
        if "endsfree" in flags:                 # round 7: a passive pair mirrored with swapped ends is mirrored
            it.ends_free = True
        # port_bar (2026-10-19, mentor): port terminals stay off gate bars; 'noportbar' reproduces the frozen r4_final run
        r5 = "r5" in flags                      # round 5 (ALIGN review): every round-5 drawing convention on
        # review 2: stacked differential stages share ONE symmetry axis (official drawings) -> coaxial on with r5
        cfg = replace(ctx.cfg, coaxial=("coax" in flags) or (r5 and "nocoax" not in flags),
                      label_port="drop" if "dropport" in flags else "keep",
                      port_bar="noportbar" not in flags, rail_bus=r5 or "railbus" in flags,
                      port_outward=r5 or "portout" in flags, inv_cols=r5 or "invcols" in flags,
                      glyphs=r5 or "glyphs" in flags, mirror_face=r5 or "mirrorface" in flags,
                      series_cols="seriescols" in flags,      # round 6: tried, not kept (gate: HSC -0.04 x2)
                      xc_inner="xcinner" in flags,            # round 7: candidate convention (gate pending)
                      face_lock="facelock" in flags,          # round 7: candidate convention (gate pending)
                      port_axis="portaxis" in flags,          # round 7: candidate convention (gate pending)
                      split_stack="splitstack" in flags,      # round 7: candidate convention (gate pending)
                      rail_aware="railaware" in flags,        # round 7: candidate fix (gate pending)
                      label_free="labelfree" in flags,        # round 7 (cmp-place A): candidate convention
                      keep_halves="halves" in flags,          # round 7 (cmp-place B): candidate convention
                      bridge_axis="bridgeaxis" in flags,      # round 7 (cmp-place E): candidate convention
                      port_tap=(r5 and "noporttap" not in flags) or "porttap" in flags,
                      body_source="bodysource" in flags)       # round 6: candidate convention (gate pending)
        # round 7 (rails-fallback): rail buses cut at other nets' pins; rail-drawing rungs before the all-label fallback
        cfg = replace(cfg, rail_runs="railrun" in flags, rail_tees="railtee" in flags,
                      rail_label_rungs="raillab" in flags, rail_intent="railintent" in flags)
        man = json.loads((FV4 / "manifest.json").read_text(encoding="utf-8"))
        row = run_designer_method(ctx, cfg, it, budget=UniqueBudget(**man["budget"]), tag=tag_of(arm),
                                  control_proposals="noctrl" not in flags, intent_proposals="noprop" not in flags,
                                  intent_labels="nolabels" not in flags,
                                  selection="j" if "jsel" in flags else "designer", conventions="r5" if "r5" in flags else "r4")
        pool = row.pop("_pool")
        final = row.pop("_final_sch", None)
        if final is not None:      # round 5: the delivered drawing (after the mirror decision), not only cand_<idx>
            (d / "selected.drawio").write_text(to_drawio(final), encoding="utf-8")
        cands = []
        for c in pool.cands:
            text = to_drawio(c.ev.sch)
            (d / f"cand_{c.idx:03d}.drawio").write_text(text, encoding="utf-8")
            m = {k: v for k, v in c.m.items() if isinstance(v, (int, float, str, bool, type(None), list))}
            dco = pool.dco(c) if c.m.get("verified") else None
            cands.append({"idx": c.idx, "source": c.source, "stage": c.stage, "parent": c.parent,
                          "labels": sorted(c.labels), "sha256": hashlib.sha256(text.encode()).hexdigest(),
                          "DCO": dco, **m})
        keep = {k: v for k, v in row.items() if isinstance(v, (int, float, str, bool, type(None), list, dict))}
        keep.update(arm=arm, cid=cid, seed=seed, wall_job=round(time.perf_counter() - t0, 2), intent=json.loads(it.to_json()))
        (d / "candidates.json").write_text(json.dumps(cands, indent=1, default=repr), encoding="utf-8")
        (d / "row.json").write_text(json.dumps(keep, indent=1, default=repr), encoding="utf-8")
        return {"cid": cid, "arm": arm, "seed": seed, "ok": True, "n": len(cands), "selected": row.get("selected_idx"),
                "J": row.get("J"), "DCO": (row.get("DCO") or {}).get("DCO"), "wall": keep["wall_job"]}
    except Exception as e:  # noqa: BLE001 - recorded, never hidden
        (d / "error.txt").write_text(traceback.format_exc(), encoding="utf-8")
        return {"cid": cid, "arm": arm, "seed": seed, "ok": False, "error": f"{type(e).__name__}: {e}"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--arms", required=True)
    ap.add_argument("--ids", default="")
    ap.add_argument("--seeds", default="0,100")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--inputs", default="", help="alternative input decks (e.g. anonymized copies)")
    a = ap.parse_args()
    man = json.loads((FV4 / "manifest.json").read_text(encoding="utf-8"))
    ids = [e["id"] for e in man["items"]]
    if a.ids:
        want = ["al_" + s.removeprefix("al_") for s in a.ids.split(",")]
        # with --inputs, circuits outside the fixed twelve are allowed (e.g. extra ALIGN-public examples)
        ids = want if a.inputs else [i for i in ids if i in set(want)]
    jobs = [(cid, arm, int(s)) for cid in ids for arm in a.arms.split(",") for s in a.seeds.split(",")]
    Path(a.out).mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        futs = [ex.submit(job, cid, arm, s, a.out, a.inputs) for cid, arm, s in jobs]
        for f in as_completed(futs):
            r = f.result()
            with open(Path(a.out) / "jobs.jsonl", "a", encoding="utf-8") as fh:
                fh.write(json.dumps(r) + "\n")
            print(json.dumps(r), flush=True)


if __name__ == "__main__":
    main()
