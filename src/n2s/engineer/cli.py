"""Command line of the engineering framework (round 6): how Claude Code (or a person) operates the editor.

  python -m n2s.engineer brief  DECK                      analysis brief (facts + recognizer hints)
  python -m n2s.engineer rules                            house rules + floor-plan format + editor helpers
  python -m n2s.engineer start  DECK --out DIR [--cid ID] [--draft]   new session (optionally the rule-engine draft)
  python -m n2s.engineer plan   DIR PLAN.json [--tag T]   draw a floor plan -> new version (saved, re-netlisted, checked)
  python -m n2s.engineer edit   DIR EDIT.tcl [--base N]   run an xschem editor script on a version -> new version
  python -m n2s.engineer show   DIR [N]                   picture path, electrical check, house-rule findings, plan grid
  python -m n2s.engineer status DIR                       all versions
  python -m n2s.engineer finalize DIR [--policy best|last|N]   deliver a version (DIR/final)
  python -m n2s.engineer run    DECK --arm ARM --out DIR [--model PROFILE]   automated loop (any configured model)
Every version is built by xschem, re-opened, netlisted by xschem and checked against DECK; the PNG shown is rendered
from the saved file (its sha256 is printed).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _print_version(s, v):
    from .checks import findings_text
    from .plan import grid_text
    print(f"version {v.idx} ({v.tag}, {v.origin}) sha256={v.sha256[:16]}")
    print(f"picture: {v.png}")
    print(f"saved file: {v.sch}")
    print(f"electrical: {(v.lvs or {}).get('summary', v.error)}")
    if v.lvs and v.lvs.get("name_bound") and v.lvs["name_bound"].get("issues"):
        print("  issues: " + "; ".join(v.lvs["name_bound"]["issues"][:8]))
    if v.fidelity:
        print(f"plan fidelity: {json.dumps({k: x for k, x in v.fidelity.items() if x})}")
    if v.review:
        print(findings_text(v.review))
    if v.plan is not None:
        print(grid_text(v.plan, s.eng.c))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m n2s.engineer")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("brief"); a.add_argument("deck")
    sub.add_parser("rules")
    a = sub.add_parser("start"); a.add_argument("deck"); a.add_argument("--out", required=True)
    a.add_argument("--cid"); a.add_argument("--draft", action="store_true")
    a = sub.add_parser("plan"); a.add_argument("dir"); a.add_argument("plan"); a.add_argument("--tag", default="plan")
    a = sub.add_parser("edit"); a.add_argument("dir"); a.add_argument("tcl"); a.add_argument("--base", type=int)
    a.add_argument("--tag", default="edit")
    a = sub.add_parser("show"); a.add_argument("dir"); a.add_argument("n", nargs="?", type=int)
    a = sub.add_parser("status"); a.add_argument("dir")
    a = sub.add_parser("finalize"); a.add_argument("dir"); a.add_argument("--policy", default="best")
    a = sub.add_parser("run"); a.add_argument("deck"); a.add_argument("--arm", default="plan_loop")
    a.add_argument("--out", required=True); a.add_argument("--model", default=None); a.add_argument("--cid")
    a.add_argument("--cache", default=None); a.add_argument("--ledger", default=None)
    x = ap.parse_args(argv)

    if x.cmd == "brief":
        from .analysis import brief
        from .engine import Engine
        e = Engine(x.deck)
        print(brief(e, Path(x.deck).read_text(encoding="utf-8", errors="replace"))["text"])
        return
    if x.cmd == "rules":
        from .prompts import PLAN_SCHEMA, TCL_HELP, house_rules
        print(house_rules() + "\n" + PLAN_SCHEMA + "\n\n" + TCL_HELP)
        return
    if x.cmd == "run":
        from ..model import get_client
        from .loop import ARMS, run
        arm = ARMS[x.arm]
        client = None
        if arm.start == "model" or arm.reviewer == "model":
            client = get_client(x.model, cache_dir=x.cache, ledger=x.ledger or str(Path(x.out) / "ledger.jsonl"))
        rec = run(x.deck, x.out, x.arm, client=client, cid=x.cid)
        print(json.dumps({k: rec.get(k) for k in ("cid", "arm", "selected", "electrical_ok", "score", "lvs",
                                                  "model_cost_usd", "wall_s")}, indent=1))
        return
    from .session import Session
    if x.cmd == "start":
        s = Session(x.deck, x.out, x.cid, "interactive")
        print(f"session {x.out} for {s.cid}: brief at {s.out / 'brief.md'}")
        if x.draft:
            from .plan import from_placement
            d = s.eng.rules_draft()
            p = from_placement(d.pl, d.labels, {n: ("left" if v == "L" else "right") for n, v in d.port_sides.items()},
                               source="rules")
            v = s.from_draft(d, "rules", plan=p)
            _print_version(s, v)
        s.close()
        return
    s = Session.load(x.dir)
    try:
        if x.cmd == "plan":
            from .plan import validate
            raw = json.loads(Path(x.plan).read_text(encoding="utf-8"))
            raw = raw.get("plan", raw)
            p = validate(raw, s.eng.c, rails=s.facts.get("supply", []) + s.facts.get("ground", []), source="cli")
            if p.repairs:
                print("plan repairs: " + "; ".join(p.repairs))
            d = s.eng.draw_plan(p)
            v = s.from_draft(d, x.tag, plan=p)
            _print_version(s, v)
        elif x.cmd == "edit":
            base = s.versions[x.base] if x.base is not None else (s.versions[-1] if s.versions else None)
            v = s.from_tcl(Path(x.tcl).read_text(encoding="utf-8"), x.tag, base=base)
            _print_version(s, v)
        elif x.cmd == "show":
            v = s.versions[x.n] if x.n is not None else s.versions[-1]
            _print_version(s, v)
        elif x.cmd == "status":
            for v in s.versions:
                print(f"v{v.idx:02d} {v.tag:12s} electrical={'exact' if v.electrical_ok else 'FAIL':5s} "
                      f"score={v.score:8.3f} {v.png}")
            best = s.select("best")
            print(f"best: v{best.idx}" if best else "no electrically exact version")
        elif x.cmd == "finalize":
            pol = x.policy
            if pol.isdigit():
                keep = s.versions[int(pol)]
                s.versions = [v for v in s.versions if v.idx == keep.idx] + [v for v in s.versions if v.idx != keep.idx]
                pol = "first"
            rec = s.finalize(pol)
            print(json.dumps({k: rec.get(k) for k in ("selected", "electrical_ok", "score", "lvs")}, indent=1))
    finally:
        (s.out / "model_calls.json").write_text(json.dumps(s.model_calls, indent=1), encoding="utf-8")
        s.close()


if __name__ == "__main__":
    main(sys.argv[1:])
