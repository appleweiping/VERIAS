"""Development-only comparison against the frozen search module, without routing or API calls.

The real leaf solver and final placement run in both versions. A placement-only
evaluator isolates search admission/refill behavior; it is not electrical validation.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

from probe.m3 import hierarchy as H
from probe.m3 import search as after
from probe.m3.config import ProbeConfig
from probe.m3.testing import ctx_of


def load_before(path):
    spec = importlib.util.spec_from_file_location("probe.m3.search_before", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def trace(module):
    ctx, cfg, calls = ctx_of("fx_multi"), ProbeConfig(), []
    actual = module.make_state

    def tracked(ctx, arrangement, pairs, seed, cache, cfg):
        state = actual(ctx, arrangement, pairs, seed, cache, cfg)
        pl, _, _ = module.placement(ctx, state, cfg)
        calls.append(dict(arr_key=arrangement.key(), seed=seed, hard=pairs.hard_hash(),
                          soft=pairs.soft_hash(), placement=module.placement_hash(pl),
                          leaf_specs=sorted(lf.spec_key for lf in state.leaves.values())))
        return state

    class PlacementOnly:
        def __call__(self, ctx, state, labels, cfg):
            pl, geometry, blocks = module.placement(ctx, state, cfg)
            return module.Eval(module.placement_hash(pl), frozenset(labels),
                               {"verified": True, "K": 0, "S": 0}, None, "", {}, pl, geometry, blocks, 0)

    module.make_state = tracked
    try:
        pool = module.Pool(ctx, cfg, PlacementOnly(), "control")
        base = H.decorate(ctx.z.ZS, ctx, ctx.side_fn)
        pool.add_arr(base, ctx.pairs0, (0, 1), "zs")
        pool.add_arr(base, ctx.pairs0, (0, 1), "repeat")
        streams = module.SlotStreams(ctx, cfg, pool)
        streams._rand = [base] + H.gen_rand(ctx, 5)
        for index in range(2):
            arrangement = streams.next("rand")
            if arrangement is not None:
                pool.add_arr(arrangement, ctx.pairs0, (0, 1), f"rand{index}")
        pool.beam_eval(ctx.pairs0, n=2)
        return dict(make_state=calls, candidates=[dict(slot=c.slot, source=c.source, seed=c.state.seed,
                    hard=c.state.pairs.hard_hash(), soft=c.state.pairs.soft_hash(), placement=c.ev.ph)
                    for c in pool.cands], reserve_drawn=pool.reserve.drawn,
                    n_refill_dup=pool.n_refill_dup, n_refill_short=pool.n_refill_short,
                    n_dup_eval=pool.n_dup_eval, n_eval=pool.n_eval, n_structures=len(pool.keys))
    finally:
        module.make_state = actual


folder = Path(__file__).resolve().parent
old_path = folder / "search_before.py"
new_path = Path(after.__file__)
old, new = trace(load_before(old_path)), trace(after)
same = old == new
result = dict(scope="development fixture, real placement, no routing and no API", fixture="fx_multi",
              frozen_search_sha256=hashlib.sha256(old_path.read_bytes()).hexdigest(),
              fixed_search_sha256=hashlib.sha256(new_path.read_bytes()).hexdigest(),
              unchanged=same, before=old, after=new)
(folder / "noedit_comparison.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(dict(unchanged=same, make_state_calls=len(new["make_state"]),
                     candidates=len(new["candidates"]), reserve_draws=len(new["reserve_drawn"]))))
assert same, "No-edit control search trace changed"
