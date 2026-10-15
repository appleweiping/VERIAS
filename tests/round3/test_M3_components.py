"""WP-M3: acceptance rule, promotion, frozen splits, decision transfer / prompt-hash gate, result-row fields
(METHOD_V3 §4.4, §4.5, §5.2, §6.1; §7.2 test_M3_components.py). Targets `probe.m3.stats` / `probe.m3.splits`;
WP-K ports them to `scripts/analyze_components.py`, `scripts/transfer_check.py` and the split writer."""
from __future__ import annotations

import hashlib
import json
import os
import random

import pytest

from probe.m3 import splits as SP
from probe.m3 import stats as ST

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SPLITS = os.path.join(ROOT, "data", "splits", "dev_splits_r3.json")


def _deltas(mean, n, sd=0.3, seed=0):
    rng = random.Random(seed)
    return [mean + rng.gauss(0, sd) for _ in range(n)]


def test_acceptance_rule_cases():
    n = 60
    good = _deltas(0.8, n)
    ch = [True] * n
    assert ST.keep_component(good, ch, 0.27, B=2000)["keep"]
    # inactive -> fail
    r = ST.keep_component(good, [True] * 5 + [False] * (n - 5), 0.27, B=2000)
    assert not r["keep"] and "inactive" in r["reasons"]
    # LB <= 0 -> fail
    r = ST.keep_component(_deltas(0.05, n, sd=1.5), ch, 0.0, B=2000)
    assert not r["keep"] and "lb<=0" in r["reasons"]
    # mean < m_k -> fail (significant but small)
    r = ST.keep_component(_deltas(0.15, n, sd=0.05), ch, 0.27, B=2000)
    assert not r["keep"] and r["lb"] > 0 and "mean<m_k" in r["reasons"]
    # a guard breach -> fail
    r = ST.keep_component(good, ch, 0.27, guards={"B": (_deltas(2.0, n, sd=0.2), 1.0)}, B=2000)
    assert not r["keep"] and "guard:B" in r["reasons"]
    # fragile under leave-one-out at n < 40 -> fail
    frag = [0.0] * 19 + [12.0]
    r = ST.keep_component(frag, [True] * 20, 0.27, B=2000)
    assert not r["keep"]
    # robust small sample passes
    r = ST.keep_component(_deltas(1.0, 25, sd=0.1), [True] * 25, 0.27, B=2000)
    assert r["keep"] and r["loo_ok"]


def test_screen_promotion_rule():
    twin = 5.0
    assert ST.promote({"C_rand": 5.5, "C_beam": 5.2, "C_part": 6.0, "C_proxy": 4.9, "C_level": 5.26}, twin) == \
        ["C_proxy", "C_beam"]
    assert ST.promote({"C_rand": 5.4}, twin) == []
    assert ST.promote({"C_rand": 5.26}, twin) == ["C_rand"]


def test_split_assignment_is_frozen():
    if not os.path.exists(SPLITS):
        pytest.skip("data/splits/dev_splits_r3.json not present")
    raw = open(SPLITS, "rb").read()
    sha = hashlib.sha256(raw).hexdigest()
    logged = open(SPLITS.replace(".json", ".sha256")).read().split()[0]
    assert sha == logged
    s = json.loads(raw)
    # P0 hash split
    p0 = json.load(open(os.path.join(ROOT, "data", "locked", "nsx_v1", "nsx_dev_pool.json"), encoding="utf-8"))["cells"]
    ids = sorted(c["id"] for c in p0)
    assert s["T"]["p0_t"] == [i for i in ids if SP.h8("m3-split|", i) % 3 == 0]
    assert s["C"]["p0_c"] == [i for i in ids if SP.h8("m3-split|", i) % 3 != 0]
    # AG-fresh: 40 per tier, H = 10 lowest holdout hashes per tier, C = the rest; equals the 10-15 dry run
    fr, tiers = s["ag_fresh"]["all"], s["ag_fresh"]["tier"]
    assert len(fr) == 120 and sorted(tiers.values()).count("M(11-25)") == 40
    assert s["ag_fresh_H"] == SP.holdout(fr, tiers)
    assert sorted(s["C"]["ag_fresh_c"]) == sorted(set(fr) - set(s["ag_fresh_H"]))
    assert s["ag_fresh"]["dryrun_ids_equal"] is True
    dry = json.load(open(os.path.join(ROOT, "probe", "m3", "ag_fresh_dryrun.json")))["ids"]
    assert sorted(dry) == fr
    # T and C disjoint; H disjoint from everything else
    T = set().union(*[set(v) for v in s["T"].values()])
    C = set(s["C"]["ag_fresh_c"]) | set(s["C"]["p0_c"])
    assert not (T & C) and not (set(s["ag_fresh_H"]) & (T | C))
    # MP exception = ALIGN/LTspice with m3-split hash != 0
    al = s["T"]["align"] + s["T"]["align_vco_descriptive"]
    assert s["mp_exception"]["align"] == sorted(i for i in al if SP.h8("m3-split|", i) % 3 != 0)
    assert s["mp_exception"]["ltspice"] == sorted(i for i in s["T"]["ltspice"] if SP.h8("m3-split|", i) % 3 != 0)
    # transfer set: 40 lowest m3-transfer hashes among the ranked candidates
    cand = s["transfer"]["candidates_ranked"]
    assert cand == sorted(cand, key=lambda i: SP.hfull("m3-transfer|", i))
    assert s["transfer"]["set"] == sorted(cand, key=lambda i: SP.hfull("m3-transfer|", i))[:40]
    assert set(s["transfer"]["set"]) <= set(s["C"]["ag_fresh_c"]) | set(s["C"]["p0_c"])
    assert s["counts"]["T_ag_dev_sl"] == 90 and s["counts"]["T_align"] == 33 and s["counts"]["T_ltspice"] == 52


def test_transfer_check_and_prompt_hash_gate():
    assert ST.transfer_ok(0.8, 0.5, 0.27, "keep")
    assert not ST.transfer_ok(0.8, 0.1, 0.27, "keep")           # same sign but < m_k / 2
    assert not ST.transfer_ok(0.8, -0.5, 0.27, "keep")
    assert ST.transfer_ok(-0.2, -0.05, 0.27, "remove")
    assert not ST.transfer_ok(0.0, 0.3, 0.27, "keep")
    ok, bad = ST.prompt_hash_gate({"a": "h1", "b": "h2"}, {"a": "h1", "b": "h2"})
    assert ok and bad == []
    ok, bad = ST.prompt_hash_gate({"a": "h1", "b": "h2"}, {"a": "h1", "b": "hX", "c": "h3"})
    assert not ok and bad == ["b", "c"]


M3_FIELDS = ("J", "Jp", "K", "S", "arr_source", "arr_key", "n_arr", "n_eval", "n_leafsets", "det_sum", "det_max",
             "t_prox", "move_acc", "bonus_used", "label_moves", "tie_fired", "dir_mirrored", "n_refill_dup",
             "n_refill_short", "pairs_hard_hash", "n_soft_edits", "llm_status", "t_first_verified", "draw_hash")


def test_result_rows_carry_m3_fields():
    pytest.importorskip("ortools")
    from probe.m3.config import ProbeConfig
    from probe.m3.search import Evaluator, run_method
    from probe.m3.testing import ctx_of
    ctx = ctx_of("fx_twostage")
    row = run_method(ctx, "anchor_v3_twin", ProbeConfig(), Evaluator())
    missing = [k for k in M3_FIELDS if k not in row]
    assert not missing, missing
    # tau fields appear when a designer reference exists (LTspice / NSX); R_eff is computed by the analysis from
    # det_sum, n_eval, t_prox and the tier's t_eval
