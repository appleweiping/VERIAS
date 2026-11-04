"""Round 7 (NSX generality test): DIAGNOSTIC - why a cell's drawings fall back to the all-label rung.

Rebuilds the job context exactly as `scripts/r4_run_designer.py job()` does for the arm `rules+r5` (topology
supplies, r5 mirror pairs, rule intent, unified axis groups, the r5 drawing conventions), takes the search's first
candidate (the zero-shot `zsrc` arrangement, seed block 0) and realizes it rung by rung as
`probe/m3/drawing.draw` does: the pitch ladder (rungs 0-3, every net routed), rung 4 (every signal net as labels),
rung 5 (rail pins as labels too). For every rung that fails the strict equivalence gate it lists how the extracted
drawing differs from the input circuit: source nets split into several drawn nets (opens), drawn nets that join
several source nets (shorts), devices missing / extra, pin roles that changed. Nothing is changed in the framework.

usage: python scripts/r7_nsx/diag_rungs.py --inputs <nsx>/inputs --ids c_x [c_y ...] [--rungs 0,4,5]
(run with the framework checkout of the run on PYTHONPATH, e.g. the code snapshot)
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from dataclasses import replace
from pathlib import Path


def context(deck: Path):
    from n2s.intent import rule_intent, topology_supplies
    from n2s.mirror_pairs import add_to_context, unify_axis_groups
    from n2s.search import arrangement_context
    from run_align_deepseek import load_item
    item = load_item(deck)
    item["declared_supply"] = topology_supplies(item["circuit"])
    ctx = arrangement_context(item, seed_block=0)
    ctx._r5_roles = rule_intent(ctx, "r5").port_roles
    add_to_context(ctx)
    it = rule_intent(ctx, "r5")
    unify_axis_groups(ctx, it.axis_groups)
    cfg = replace(ctx.cfg, coaxial=True, label_port="keep", port_bar=True, rail_bus=True, port_outward=True,
                  inv_cols=True, glyphs=True, mirror_face=True, series_cols=False, port_tap=True, body_source=False)
    return item, ctx, cfg


def net_diff(c, ext) -> dict:
    """Pin-by-pin net correspondence (MOS drain / source matched as an unordered pair, as electrically equal)."""
    src = {(d.name.lower(), r): n for d in c.devices for r, n in d.pins.items()}
    drw = {(d.name.lower(), r): n for d in ext.devices for r, n in d.pins.items()}
    kinds = {d.name.lower(): d.kind for d in c.devices}
    for name, kind in kinds.items():
        if kind in ("nmos", "pmos") and (name, "d") in drw and (name, "s") in drw:
            sd, ss, dd, ds = src.get((name, "d")), src.get((name, "s")), drw[(name, "d")], drw[(name, "s")]
            if (sd, ss) != (dd, ds) and (sd, ss) == (ds, dd):
                drw[(name, "d")], drw[(name, "s")] = ds, dd
    s2d, d2s = defaultdict(set), defaultdict(set)
    for k, n in src.items():
        if k in drw:
            s2d[n].add(drw[k])
            d2s[drw[k]].add(n)
    names_s = {d.name.lower() for d in c.devices}
    names_d = {d.name.lower() for d in ext.devices}
    where = defaultdict(list)                      # drawn piece of an open net -> the source pins on it
    for k, n in src.items():
        if k in drw and len(s2d[n]) > 1:
            where[f"{n} -> {drw[k]}"].append(f"{k[0]}.{k[1]}")
    return {"opens": {n: sorted(v) for n, v in s2d.items() if len(v) > 1},
            "open_pins": {k: sorted(v) for k, v in where.items()},
            "shorts": {n: sorted(v) for n, v in d2s.items() if len(v) > 1},
            "missing_devices": sorted(names_s - names_d), "extra_devices": sorted(names_d - names_s),
            "pins_missing": sorted(f"{a}.{r}" for (a, r) in src if (a, r) not in drw and a in names_d)[:12]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--ids", nargs="+", required=True)
    ap.add_argument("--rungs", default="0,4,5")
    a = ap.parse_args()
    from n2s.drawio import read_drawio
    from n2s.extract import extract
    from n2s.graph import equivalent
    from n2s.netlist import is_ground, is_supply, rail_context
    from n2s.realize import realize
    from probe.m3 import hierarchy as H
    from probe.m3.drawing import PITCH_LADDER, _patched, verify
    from probe.m3.place import make_state, placement
    want = [int(x) for x in a.rungs.split(",")]
    for cid in a.ids:
        item, ctx, cfg = context(Path(a.inputs) / f"{cid}.sp")
        zs = H.decorate(ctx.z.ZS, ctx, ctx.side_fn)
        state = make_state(ctx, zs, ctx.pairs0, ctx.seed_block, ctx.cache, cfg)
        pl, geom, block_of = placement(ctx, state, cfg)
        rails = sorted({n for n in ctx.c.nets() if is_ground(n) or is_supply(n)})
        out = {"id": cid, "rails_seen": rails, "rungs": {}}
        # the same realize keyword arguments as probe/m3/drawing.draw (production representation flags)
        from n2s.config import profile
        ecfg = profile("r3").replace(containers="off").replace(representation={
            "label_port": "keep", "port_bar": True, "rail_bus": True, "lone_labels": True, "port_outward": True,
            "port_tap": True, "cell_glyphs": True, "switches": True})
        with rail_context(ctx.rm.supply, ctx.rm.ground), _patched(cfg):
            sig = {n for n in ctx.c.nets() if not (is_ground(n) or is_supply(n))}
            for k in want:
                if k < len(PITCH_LADDER):
                    sch = realize(ctx.c, pl, ctx.st, label_nets=set(), pitch=PITCH_LADDER[k],
                                  route_kw={"rrr_iters": 4}, cfg=ecfg)
                else:
                    sch = realize(ctx.c, pl, ctx.st, label_nets=sig, pitch=PITCH_LADDER[-1],
                                  rail_labels=(k == len(PITCH_LADDER) + 1), route_kw={"rrr_iters": 4}, cfg=ecfg)
                sch.meta.update(writer="object", profile="r3")
                ok, text = verify(ctx, sch, cfg.gate if hasattr(cfg, "gate") else "strict")
                rec = {"verified": ok}
                if not ok:
                    ext, _ = extract(read_drawio(text))
                    rec.update(net_diff(ctx.c, ext))
                    rec["strict_equivalent"] = bool(equivalent(ctx.c, ext, "strict"))
                out["rungs"][k] = rec
        print(json.dumps(out, indent=1, default=str), flush=True)


if __name__ == "__main__":
    sys.exit(main())
