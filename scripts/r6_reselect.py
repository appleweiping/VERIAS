"""Round 6: derive the selection-policy arms from the kept versions of a finished loop arm (no new drawing).

  python scripts/r6_reselect.py --run runs/r6_final [--from plan_loop] [--arms plan,plan_loop_housesel,plan_loop_last]

Why this is exact: `plan`, `plan_loop_housesel` and `plan_loop_last` run the same loop as `plan_loop` with the same
prompts (the review prompt and the version history do not depend on the selection policy) and the same replay cache,
and the engine path is deterministic, so a separate run would rebuild the identical versions; only the delivered
version differs. Policies:
  plan                the first version only (the model's first floor plan; no review round), failed if not exact
  plan_loop_housesel  lowest house score among the electrically exact versions (the pre-fix dev selection)
  plan_loop_last      the last electrically exact version
  rules_redraw        (--from rules_fix) the better of the rules draft and its unmodified redraw through the plan path
Hierarchical designs: every cell is re-selected with the same policy (a child's drawing does not change its symbol
or its parent's versions). Cost / wall time of `plan`: the plan call and the first version only.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))
from n2s.engineer.session import deliverable, selection_key  # noqa: E402  the live Session.select rule

POLICY = {"plan": "plan", "plan_loop_housesel": "best", "plan_loop_last": "last", "rules_redraw": "redraw",
          # round 6b (v2): the method's samples without the review loop - the consensus sample (the anchor the loop
          # reviews), the best house score among the samples (the plan_bo4 rule), the first sample alone
          "v2_noloop": "anchor", "v2_house": "house_sample", "v2_first": "plan",
          # round 6b (v3): the same derivations of the v3 method
          "v3_noloop": "anchor", "v3_house": "house_sample", "v3_first": "plan",
          # round 6b (v4): the same, plus the method without script finishing (the drawing finishing started from)
          "v4_noloop": "anchor", "v4_house": "house_sample", "v4_first": "plan", "v4_nofinish": "nofinish",
          # round 6c (v5): house pick among the samples (no consensus); without loop, without sampling, without finishing
          "v5_noloop": "house_sample", "v5_first": "plan", "v5_nofinish": "nofinish"}
SAMPLE_TAGS = ("plan", "plan_s")


def _is_sample(v) -> bool:
    t = str(v.get("tag", ""))
    return v.get("origin", "engine") == "engine" and (t == "plan" or t.startswith("plan_s"))


def _resolve(p, src: Path) -> Path:
    """A path recorded in a session: absolute, or relative to the repository the run was made from (the run
    directory's ancestors, then this checkout)."""
    p = Path(p)
    if p.is_absolute():
        return p
    for base in [*src.resolve().parents, ROOT]:
        if (base / p).exists():
            return base / p
    return ROOT / p


def _circuit(s: dict, cell, src: Path):
    from n2s.engineer.loader import load_deck
    deck = _resolve(s.get("deck") or "", src)
    if cell is None:
        return load_deck(deck)["circuit"]
    from n2s.engineer.design import cell_views
    return {c: v for c, _top, v in cell_views(deck)}[cell]


def anchor_choice(s: dict, cell, src: Path):
    """The consensus sample (n2s.engineer.consensus, the live Session.consensus_anchor rule) among the exact sample
    drawings of a session record; one sample -> it."""
    from n2s.engineer.consensus import consensus_pick, net_devices_of
    from n2s.engineer.evaluate import layout_from_xsch
    smp = [v for v in s.get("versions", []) if _is_sample(v) and _ok(v)]
    if len(smp) <= 1:
        return (smp[0] if smp else None)
    c = _circuit(s, cell, src)
    lays = {}
    for v in smp:
        pth = src / "steps" / Path(v["sch"]).parent.name / Path(v["sch"]).name    # the session's own step files
        if not pth.exists():
            pth = _resolve(v["sch"], src)
        try:
            lays[v["idx"]] = layout_from_xsch(pth, c)
        except Exception:  # noqa: BLE001 - as live: a sample whose layout cannot be read does not vote
            continue
    if not lays:
        return None
    best, _ = consensus_pick(lays, net_devices_of(c),
                             tiebreak={v["idx"]: (v.get("score") if v.get("score") is not None else 1e9) for v in smp})
    return next(v for v in smp if v["idx"] == best)


def _key(v):
    """Session.select's 'best' key on a version summary (score, then the smaller drawing, then the latest)."""
    return selection_key(v.get("score"), v.get("metrics"), v["idx"])


def _ok(v) -> bool:
    # round 6b v4: a finished version is delivered by name only (Session.select excludes it from every policy)
    return deliverable(v.get("electrical_ok"), v.get("engine_info")) and v.get("origin") != "finish"


def choose(versions, policy):
    """The delivered version under `policy`, with the live rule (n2s.engineer.session.selection_key / deliverable:
    exact versions that are not an operations action's intermediate redraw)."""
    if policy == "redraw":                  # from rules_fix: best of the rules draft and its unmodified redraw
        kept = [v for v in versions if v.get("tag") in ("rules", "redraw")]
        ok = [v for v in kept if _ok(v)]
        if not ok:
            return None, kept
        return min(ok, key=_key), kept
    if policy == "plan":
        v0 = versions[:1]
        ok = v0 and v0[0].get("electrical_ok") and v0[0].get("tag") == "plan"     # a rules fallback is no model plan
        return (v0[0] if ok else None), v0
    ok = [v for v in versions if _ok(v)]
    if not ok:
        return None, versions
    if policy == "last":
        return ok[-1], versions
    return min(ok, key=_key), versions


def reselect_session(src: Path, dst: Path, arm: str, cell: str | None) -> dict:
    s = json.loads((src / "session.json").read_text(encoding="utf-8"))
    policy = POLICY[arm]
    calls = s.get("model_calls") or []
    if policy in ("anchor", "house_sample"):
        kept = [v for v in s.get("versions", []) if _is_sample(v)]
        ok = [v for v in kept if _ok(v)]
        v = anchor_choice(s, cell, src) if policy == "anchor" else (min(ok, key=_key) if ok else None)
        calls = [m for m in calls if str(m.get("tag", "")).split(":")[0].rstrip("0123456789") == "plan"]
        last = max((x["idx"] for x in kept), default=0)
        t1 = next((e.get("t") for e in s.get("events", []) if e.get("version") == last and "t" in e), None)
    elif policy == "nofinish":
        # the drawing script finishing started from (event finish_base; the live rule chose it); without a finishing
        # step the session's own delivery is kept
        kept = [x for x in s.get("versions", []) if x.get("origin") != "finish"]
        base = next((e["finish_base"] for e in s.get("events", []) if "finish_base" in e), None)
        if base is None:
            v = next((x for x in kept if x["idx"] == s.get("selected")), None)
        else:
            v = next((x for x in kept if x["idx"] == base and _ok(x)), None)
        calls = [m for m in calls if not str(m.get("tag", "")).startswith("finish")]
        t1 = next((e.get("t") for e in s.get("events", []) if "finish_base" in e), None)
    else:
        v, kept = choose(s.get("versions", []), policy)
    if policy == "redraw":
        calls = []
        idx = max((v["idx"] for v in kept), default=0)
        t1 = next((e.get("t") for e in s.get("events", []) if e.get("version") == idx and "t" in e), None)
    if policy == "plan":
        calls = [m for m in calls if str(m.get("tag", "")).startswith("plan:")]
        t0 = next((e.get("t") for e in s.get("events", []) if e.get("version") == 0 and "t" in e), None)
        wall = t0 if t0 is not None else s.get("wall_s")
    elif policy in ("redraw", "anchor", "house_sample", "nofinish"):
        wall = t1 if t1 is not None else s.get("wall_s")
    else:
        wall = s.get("wall_s")
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True)
    steps = dst / "steps"
    steps.symlink_to(Path("..") / src.name / "steps" if cell is None else Path("../../..") / src.parent.parent.name
                     / "cells" / src.name / "steps")
    for f in ("brief.md", "facts.json", "input.sp", "understanding.json", "session_meta.json"):
        if (src / f).exists():
            shutil.copy2(src / f, dst / f)
    rec = {k: s.get(k) for k in ("cid", "deck", "understanding", "arm_cfg", "model_failed", "code_version")}
    rec.update(arm=arm, policy=policy, derived_from=str(src), derivation="reselect (scripts/r6_reselect.py)",
               n_versions=len(kept), versions=kept, events=[e for e in s.get("events", [])
                                                           if policy != "plan" or e.get("version") == 0],
               model_calls=calls, wall_s=wall)
    rec["arm_cfg"] = dict(rec.get("arm_cfg") or {}, name=arm, selection=policy,
                          rounds=0 if policy in ("plan", "anchor", "house_sample") else
                          (rec.get("arm_cfg") or {}).get("rounds"),
                          **({"samples": 1} if policy == "plan" else {}))
    fin = dst / "final"
    fin.mkdir()
    if v is None:
        rec.update(selected=None, electrical_ok=False)
    else:
        vd = src / "steps" / Path(v["sch"]).parent.name
        for f in vd.iterdir():
            if f.suffix in (".sch", ".sym") or f.name in ("drawing.png", "drawing.svg", "xschem_netlist.spice",
                                                          "plan.json", "version.json", "xschemrc"):
                shutil.copy2(f, fin / f.name)
        side = next((src / "final").glob("*.n2s.json"), None) if (src / "final").exists() else None
        if side is not None:
            shutil.copy2(side, fin / side.name)
        rec.update(selected=v["idx"], selected_tag=v.get("tag"), electrical_ok=v.get("electrical_ok"),
                   score=v.get("score"), sha256=v.get("sha256"), metrics=v.get("metrics", {}), lvs=v.get("lvs"))
    rec["model_cost_usd"] = round(sum((m.get("cost_usd") or 0) for m in calls), 4)
    rec["model_tokens"] = {k: sum((m.get("usage") or {}).get(k, 0) or 0 for m in calls)
                           for k in ("input_tokens", "output_tokens", "cache_read", "cache_write")}
    (dst / "session.json").write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
    return rec


def reselect_job(src_arm: Path, arm: str) -> dict:
    dst_arm = src_arm.parent / arm
    dj = src_arm / "design.json"
    if not dj.exists():
        r = reselect_session(src_arm, dst_arm, arm, None)
        return {"pair": src_arm.parent.name, "arm": arm, "electrical_ok": r.get("electrical_ok"),
                "selected": r.get("selected")}
    d = json.loads(dj.read_text(encoding="utf-8"))
    if dst_arm.exists():
        shutil.rmtree(dst_arm)
    (dst_arm / "cells").mkdir(parents=True)
    recs = {}
    for cell in d.get("cells", []):
        sd = src_arm / "cells" / cell
        if (sd / "session.json").exists():
            recs[cell] = reselect_session(sd, dst_arm / "cells" / cell, arm, cell)
        else:
            recs[cell] = {"electrical_ok": False, "error": "no session"}
    # design-level delivered copy: the source design's files with every cell's selected drawing
    if (src_arm / "final").exists():
        shutil.copytree(src_arm / "final", dst_arm / "final")
        for cell, r in recs.items():
            sch = dst_arm / "cells" / cell / "final" / f"{cell}.sch"
            if sch.exists():
                shutil.copy2(sch, dst_arm / "final" / f"{cell}.sch")
    top = recs.get(d.get("top"), {})
    rec = dict(d, arm=arm, derived_from=str(src_arm), derivation="reselect (scripts/r6_reselect.py)",
               electrical_ok=all(r.get("electrical_ok") for r in recs.values()),
               score=sum((r.get("score") or 0) for r in recs.values()),
               model_cost_usd=round(sum((r.get("model_cost_usd") or 0) for r in recs.values()), 4),
               wall_s=round(sum((r.get("wall_s") or 0) for r in recs.values()), 2),
               lvs=top.get("lvs"), selected=top.get("selected"),
               cell_records={k: {x: v.get(x) for x in ("selected", "electrical_ok", "score", "lvs", "model_cost_usd",
                                                       "wall_s", "n_versions")} for k, v in recs.items()})
    (dst_arm / "design.json").write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
    return {"pair": src_arm.parent.name, "arm": arm, "electrical_ok": rec["electrical_ok"], "selected": rec["selected"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--from", dest="src", default="plan_loop")
    ap.add_argument("--arms", default="plan,plan_loop_housesel,plan_loop_last")
    ap.add_argument("--ids", default="")
    a = ap.parse_args()
    run = Path(a.run)
    ids = set(filter(None, a.ids.split(",")))
    n = 0
    for pd in sorted(p for p in run.iterdir() if p.is_dir()):
        if ids and pd.name not in ids:
            continue
        src = pd / a.src
        if not ((src / "session.json").exists() or (src / "design.json").exists()) or (src / "job.lock").exists():
            continue
        for arm in a.arms.split(","):
            r = reselect_job(src, arm)
            n += 1
            print(json.dumps(r), flush=True)
    print(f"{n} derived jobs")


if __name__ == "__main__":
    sys.exit(main())
