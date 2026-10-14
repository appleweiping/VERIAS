"""I3 -- final acceptance contract for the label-selection controls (round 3, final design).

Supersedes test_I3_label_controls.py (asserted properties of the legacy heuristic_labels / rules_bonl, which the
design keeps unchanged as the legacy rows R1 / 'bonl_replay', so those tests can never pass) and
test_I3_saved_runs.py (asserted facts about immutable round-2 artifacts).  Every test here is passable under
refine-logs/round3/I3_design.md and FAILS on the round-2 code except the two GUARD tests, which pass today and must
keep passing after the I1/I2/I6/I7 merges.

Interfaces under test (I3_design.md section 4):
  n2s.labels : GATES, label_space(c, gate=None, mode="all"), net_role(c, n), rule_nets(c, rule, gate=None)
  n2s.search : PoolShape, ANCHOR_POOL, CandEval, pool_select(ev, S, shape=ANCHOR_POOL, sym_budget=None),
               CandidateEvaluator(c, st=None, time_limit=10.0)  (callable (S, seed) -> CandEval)
  scripts/run_bench.py : labels_* methods (NO_LLM), decision.json per label method, agent_labels through search
  scripts/analyze_v3_labels.py : paired_mean_ci, noninferiority_p, tost_mean_p, break_even_w

Groups
  A  unit, no placement (local or server, < 10 s)
  B  engine, small circuits, real placement (server, ~1-2 min)
  C  saved runs (server only; skipped elsewhere).  C2 replays 12 circuits by default, all 90 with N2S_SLOW=1.

Run (server): cd r3/I3 && PYTHONPATH=<dev>/src <python> -m pytest -q -p no:cacheprovider test_I3_final_contract.py
(no N2S_CACHE override: C1 reads the response cache; nothing is written and no LLM is called)
"""
import json
import os
import sys
from collections import Counter
from pathlib import Path

import pytest

_HERE = Path(__file__).resolve()
for cand in (os.environ.get("N2S_REPO"), str(_HERE.parents[2]) if len(_HERE.parents) > 2 else None,
             "/media/lenovo/data2/netlist2schematic/dev"):
    if cand and (Path(cand) / "scripts" / "run_bench.py").exists():
        sys.path.insert(0, str(Path(cand) / "src"))
        sys.path.insert(0, str(Path(cand) / "scripts"))
        break

import n2s.agent as A  # noqa: E402
from n2s.netlist import is_ground, is_supply, parse_netlist  # noqa: E402
from n2s.recognize import classify_port, recognize  # noqa: E402
from n2s.schematic import Schematic  # noqa: E402

RUNS = Path("/media/lenovo/data2/netlist2schematic/runs")

# Two-stage Miller op-amp (AnalogGenie-style names): bias line of fan-out 2 (vbias), reset clock (clk), named internal
# nodes (ntail, vcomp: class 'other'), auto-named nodes (n1, n2), differential inputs and an output.
TWO_STAGE = """* two-stage op-amp
M1 n1 vinn ntail 0 nmos
M2 n2 vinp ntail 0 nmos
M3 n1 n1 vdd vdd pmos
M4 n2 n1 vdd vdd pmos
M5 ntail vbias 0 0 nmos
M6 vout n2 vdd vdd pmos
M7 vout vbias 0 0 nmos
M8 vout clk 0 0 nmos
Cc n2 vcomp 1p
Rz vcomp vout 1k
CL vout 0 2p
.end"""

# Two islands (>= 3 devices each) joined only by the bias line vb: island_split cuts vb and auto-labels it
# (place.py:430-440) when vb is NOT in the requested label set; when vb IS requested the partition is the same but
# auto_labels is empty.  A placement cache keyed by partition must therefore recompute auto-labels per label set.
ISLANDS = """* two common-source stages sharing only a bias line
M1 o1 in1 s1 0 nmos
M2 s1 vb 0 0 nmos
M3 o1 o1 vdd vdd pmos
R1 o1 out1 10k
M4 o2 in2 s2 0 nmos
M5 s2 vb 0 0 nmos
M6 o2 o2 vdd vdd pmos
R2 o2 out2 10k
.end"""


def _c(text, name):
    return parse_netlist(text, name)


def _item(text, cid):
    return {"id": cid, "circuit": _c(text, cid), "caption": "two-stage op-amp", "source": "test"}


# ============================================================================================ A. unit (no placement)
def test_A1_g_name_gate_is_the_round2_validate_intent_rule():
    """label_space(gate='g_name') reproduces the round-2 eligibility (agent.py:140-142) so published runs replay."""
    from n2s import labels as LB
    c = _c(TWO_STAGE, "two")
    r2 = {n for n in c.nets() if not (is_ground(n) or is_supply(n)) and classify_port(n) is not None}
    assert set(LB.label_space(c, gate="g_name")) == r2 == {"ntail", "vinn", "vinp", "vbias", "vout", "clk", "vcomp"}


def test_A2_g_free_gate_is_I8_A_of_c():
    """label_space(gate='g_free') = I8 section 4.5: non-rail nets with >= 2 device-pin incidences, MOS bulk excluded."""
    from n2s import labels as LB
    c = _c(TWO_STAGE, "two")
    assert set(LB.label_space(c, gate="g_free")) == {"n1", "n2", "ntail", "vbias", "vout", "vcomp"}


@pytest.mark.parametrize("gate", ["g_name", "g_free"])
def test_A3_validate_intent_uses_label_space(monkeypatch, gate):
    """One admissibility function for the LLM and every control: validate_intent filters label_nets with
    labels.label_space under the configured gate (env N2S_LABEL_GATE), not with its own rule."""
    from n2s import labels as LB
    monkeypatch.setenv("N2S_LABEL_GATE", gate)
    c = _c(TWO_STAGE, "two")
    got = set(A.validate_intent({"label_nets": c.nets()}, c)["label_nets"])
    assert got == set(LB.label_space(c, gate=gate)), f"validate_intent admits {sorted(got)} under gate {gate}"


def test_A4_net_roles():
    from n2s import labels as LB
    c = _c(TWO_STAGE, "two")
    roles = {n: LB.net_role(c, n) for n in ("vinp", "vinn", "vout", "vbias", "clk", "ntail", "vcomp", "n1")}
    assert roles == {"vinp": "signal_in", "vinn": "signal_in", "vout": "signal_out", "vbias": "bias", "clk": "clock",
                     "ntail": "other", "vcomp": "other", "n1": "auto"}, roles


def test_A5_convention_space_excludes_signal_nets():
    """mode='conv' = the convention-admissible space: never an input or output signal net."""
    from n2s import labels as LB
    c = _c(TWO_STAGE, "two")
    assert set(LB.label_space(c, gate="g_name", mode="conv")) == {"vbias", "clk", "ntail", "vcomp"}


def test_A6_rule_selectors_match_their_definitions_and_stay_in_the_space():
    """R1 = round-2 heuristic (legacy), R2 = in/bias/clk, R3 = bias/clk (pre-registered headline, from the prompt's own
    convention text agent.py:41), R4 = bias/clk/other (post hoc), R5 = whole space; any fan-out."""
    from n2s import labels as LB
    c = _c(TWO_STAGE, "two")
    want = {"R1": set(), "R2": {"vinn", "vinp", "vbias", "clk"}, "R3": {"vbias", "clk"},
            "R4": {"vbias", "clk", "ntail", "vcomp"}, "R5": {"ntail", "vinn", "vinp", "vbias", "vout", "clk", "vcomp"}}
    for rule, nets in want.items():
        got = set(LB.rule_nets(c, rule, gate="g_name"))
        assert got == nets, f"{rule}: {sorted(got)}"
        assert got <= set(LB.label_space(c, gate="g_name"))


class _FakeEval:
    """Stands in for search.CandidateEvaluator: records requests, no placement."""
    calls = []

    def __init__(self, c, st=None, time_limit=10.0, **kw):
        self.c = c
        self.n_placements = self.n_evals = 0

    def __call__(self, S, seed):
        from n2s import search as SR
        S = frozenset(S)
        _FakeEval.calls.append((tuple(sorted(S)), seed))
        self.n_evals += 1
        ev = {"exact_strict": True, "symbol_overlaps": 0, "wire_through_symbol": 0, "collinear_overlaps": 0,
              "dangling_ends": 0, "crossings": 3 - (1 if S else 0) + (seed % 2), "bends": 10, "wirelength": 1000.0,
              "convention_score": 1.0, "n_labels": 2 * len(S), "area_per_dev": 1e4, "n_dev": len(self.c.devices),
              "label_wire_syms": 2 * len(S)}
        return SR.CandEval(score=A.score(ev), ev=ev, sch=Schematic(name="stub"), pkey=("p", seed))


def test_A7_pool_select_shape_tiebreak_and_symbol_budget():
    """ANCHOR's published pool: S at seeds (0,1,2), then the unlabeled default at seed 0; first minimum wins (labeled
    first on ties, as run_agent's stable sort); a symbol budget removes candidates whose drawing uses more
    wire-replacing label symbols than the budget, never the unlabeled default."""
    from n2s import search as SR
    c = _c(TWO_STAGE, "two")
    _FakeEval.calls = []
    ev = _FakeEval(c)
    best, cands = SR.pool_select(ev, frozenset({"vbias", "clk"}))
    assert SR.ANCHOR_POOL == SR.PoolShape(lab_seeds=(0, 1, 2), unl_seeds=(0,))
    assert _FakeEval.calls == [(("clk", "vbias"), 0), (("clk", "vbias"), 1), (("clk", "vbias"), 2), ((), 0)]
    assert (best.kind, best.seed) == ("lab", 0)
    best_b, _ = SR.pool_select(ev, frozenset({"vbias", "clk"}), sym_budget=3)      # 4 symbols > 3: only default left
    assert (best_b.kind, best_b.seed) == ("unl", 0)


def _run(RB, item, method, tmp_path, monkeypatch, label_nets=("vbias", "clk")):
    from n2s import search as SR

    def fake_chat(model, msgs, **kw):
        plan = {"circuit_type": "two-stage op-amp", "ports": {"inputs": ["vinp", "vinn"], "outputs": ["vout"],
                                                              "bias": ["vbias"], "clocks": ["clk"]},
                "rails": {"supply": ["vdd"], "ground": ["0"]}, "label_nets": list(label_nets)}
        return {"text": json.dumps(plan), "usage": {"in": 0, "out": 0}, "latency": 12.5, "cached": True}

    monkeypatch.setattr(SR, "CandidateEvaluator", _FakeEval)
    monkeypatch.setattr(A, "chat", fake_chat)
    _FakeEval.calls = []
    row = RB.run_one(item, method, "stub-llm", tmp_path, False, 2, 4)
    assert "error" not in row, f"{method}: {row.get('error')}"
    return Counter(_FakeEval.calls), row


def test_A8_llm_and_rule_with_the_same_set_request_identical_pools(tmp_path, monkeypatch):
    """Same label set => same realizations, for the LLM path (agent_labels -> run_agent label-only path) and the
    rule path (labels_rule, R3 = {vbias, clk}).  Both must go through search.CandidateEvaluator + pool_select."""
    import run_bench as RB
    monkeypatch.setenv("N2S_LABEL_GATE", "g_name")
    monkeypatch.setenv("N2S_LABEL_RULE", "R3")
    item = _item(TWO_STAGE, "two")
    agent, _ = _run(RB, item, "agent_labels", tmp_path, monkeypatch, label_nets=("vbias", "clk"))
    rule, _ = _run(RB, item, "labels_rule", tmp_path, monkeypatch)
    assert agent == rule, f"agent_labels requests {sorted(agent)}, labels_rule requests {sorted(rule)}"


@pytest.mark.parametrize("method", ["labels_rule", "labels_topo", "labels_cong", "labels_greedy", "labels_greedy_dx",
                                    "labels_ls", "agent_labels"])
def test_A9_every_label_method_writes_a_decision_record(tmp_path, monkeypatch, method):
    """decision.json: what was decided, from which space, at which cost (evaluations, placements, LLM calls and
    recorded LLM latency), and which selected labels sit on signal nets (convention violation)."""
    import run_bench as RB
    monkeypatch.setenv("N2S_LABEL_GATE", "g_name")
    item = _item(TWO_STAGE, "two")
    _run(RB, item, method, tmp_path, monkeypatch)
    recs = list(tmp_path.glob(f"two__{method}__*.decision.json"))
    assert recs, f"{method}: no decision.json in {sorted(p.name for p in tmp_path.iterdir())}"
    d = json.loads(recs[0].read_text())
    need = {"nets", "selector", "gate", "mode", "budget_syms", "n_evals", "n_placements", "llm_calls", "llm_latency_s",
            "wall_s", "signal_labels", "pool", "selected"}
    assert need <= set(d), f"missing {sorted(need - set(d))}"
    assert set(d["nets"]) <= set(__import__("n2s.labels", fromlist=["x"]).label_space(item["circuit"], gate="g_name"))
    assert (d["llm_calls"] > 0) == (method == "agent_labels")


def test_A10_methods_are_registered_with_the_right_llm_flag():
    import run_bench as RB
    for m in ("labels_rule", "labels_topo", "labels_cong", "labels_greedy", "labels_greedy_dx", "labels_ls",
              "labels_oracle", "labels_suite"):
        assert m in RB.NO_LLM, f"{m} must be a no-LLM method"
    assert "agent_labels_ls" not in RB.NO_LLM


def test_A11_equivalence_statistics_are_mean_based():
    """Zero-inflated integer differences: inference on the MEAN (paired t / bootstrap), not a shifted signed-rank
    test of the pseudo-median (I3_summary.py:tost, which the review showed mis-states greedy_conv)."""
    import numpy as np
    from scipy import stats
    import analyze_v3_labels as AZ
    d = np.array([1.0] * 10 + [-1.0] * 4 + [0.0] * 76)
    lo, hi = AZ.paired_mean_ci(d, alpha=0.10)
    se = d.std(ddof=1) / np.sqrt(len(d))
    t = stats.t.ppf(0.95, len(d) - 1)
    assert abs(lo - (d.mean() - t * se)) < 1e-9 and abs(hi - (d.mean() + t * se)) < 1e-9
    p_ni = AZ.noninferiority_p(d, 0.25)
    assert abs(p_ni - stats.ttest_1samp(d - 0.25, 0, alternative="less").pvalue) < 1e-12
    p_tost = AZ.tost_mean_p(d, 0.25)
    assert abs(p_tost - max(p_ni, stats.ttest_1samp(d + 0.25, 0, alternative="greater").pvalue)) < 1e-12
    # break-even exchange rate: dX = +0.23 crossings bought back by dLw = -0.78 symbols -> w_be ~ 0.295
    assert abs(AZ.break_even_w(np.array([0.23]), np.array([-0.78])) - 0.23 / 0.78) < 1e-9


# ============================================================================================ B. engine (placement)
@pytest.mark.parametrize("text,name,sets", [
    (TWO_STAGE, "two", [(), ("vbias",), ("clk", "vbias")]),
    (ISLANDS, "isl", [(), ("vb",), ("in1", "vb")]),
], ids=["two_stage", "islands"])
def test_B1_candidate_evaluator_reproduces_realize_intent(text, name, sets):
    """CandidateEvaluator(S, seed) == agent.realize_intent(c, st, {'label_nets': S} or {}, seed): same crossings,
    same selection score, byte-identical draw.io; on a single-island and on a multi-island circuit."""
    from n2s import search as SR
    from n2s.drawio import to_drawio
    c = _c(text, name)
    ev = SR.CandidateEvaluator(c, time_limit=3.0)
    for S in sets:
        for seed in (0, 1):
            ce = ev(frozenset(S), seed)
            sch, e = A.realize_intent(c, recognize(c), {"label_nets": list(S)} if S else {}, time_limit=3.0, seed=seed)
            assert ce.ev["crossings"] == e["crossings"], (S, seed)
            assert abs(ce.score - A.score(e)) < 1e-9, (S, seed)
            assert to_drawio(ce.sch) == to_drawio(sch), f"drawing differs for S={S} seed={seed}"


def test_B2_auto_labels_are_recomputed_per_label_set_not_read_from_the_cached_placement():
    """{vb} and {} give the same island partition (one cached placement) but different auto-labels: {} must still
    auto-label the bridge vb.  agent._realize_intent reads pl.auto_labels (agent.py:214); a cache that reuses the
    Placement built for {vb} would draw vb as a wire between the islands."""
    from n2s import search as SR
    from n2s.drawio import to_drawio
    c = _c(ISLANDS, "isl")
    ev = SR.CandidateEvaluator(c, time_limit=3.0)
    first = ev(frozenset({"vb"}), 0)
    second = ev(frozenset(), 0)
    assert ev.n_placements == 1, "same partition and seed must share one placement"
    sch, _ = A.realize_intent(c, recognize(c), {}, time_limit=3.0, seed=0)
    assert to_drawio(second.sch) == to_drawio(sch), "unlabeled request drew without the auto-labeled bridge"
    assert first.pkey == second.pkey


def test_B3_search_selectors_respect_space_and_symbol_budget():
    from n2s import labels as LB
    from n2s import search as SR
    c = _c(TWO_STAGE, "two")
    ev = SR.CandidateEvaluator(c, time_limit=3.0)
    conv = set(LB.label_space(c, gate="g_name", mode="conv"))
    for name in ("greedy_dx", "ls"):
        sel = LB.make_selector(name, gate="g_name", mode="conv", sym_budget=2)
        dec, best, cands = SR.run_selector(c, ev, sel)
        assert set(dec.nets) <= conv, (name, dec.nets)
        assert best.ev["label_wire_syms"] <= 2 or best.kind == "unl", (name, best.ev["label_wire_syms"])
        assert dec.n_evals >= 1 and dec.llm_calls == 0


# ============================================================================================ C. saved runs (server)
_SAVED = RUNS / "A3_test" / "results.jsonl"
server = pytest.mark.skipif(not _SAVED.exists(), reason="saved runs only on pw-server")


@server
def test_C1_GUARD_planner_prompt_still_hits_the_saved_response_cache():
    """GUARD (passes today, 90/90): the planner prompt (frozen prompt view + frozen legacy hints) must keep its bytes,
    otherwise every saved agent_labels intent is stale and 'anchor_replay' stops being ANCHOR (review must-fix 6)."""
    import run_bench as RB
    from n2s.llm import CACHE_DIR, _key
    try:
        from n2s.recognize_legacy import recognize as rec_prompt      # I6: hints from the frozen recognizer
    except ImportError:
        rec_prompt = recognize
    miss = []
    for it in RB.load_set("ag_test", 30, 1):
        c = it["circuit"]
        msgs = A.planner_messages(c, rec_prompt(c), it.get("caption"), sketch=True, hints=True)
        k = _key("claude-sonnet-5", msgs, {"temperature": 0.0, "max_tokens": 6000}, 0)
        if not (CACHE_DIR / k[:2] / f"{k}.json").exists():
            miss.append(it["id"])
    assert not miss, f"{len(miss)}/90 planner prompts changed bytes (cache miss), e.g. {miss[:5]}"


@server
def test_C2_labels_suite_replays_the_saved_anchor_drawings():
    """anchor_replay (saved label_nets, ANCHOR pool, one evaluator) reproduces the saved A3_test agent_labels
    crossings and selection score; 12 smallest circuits by default, all 90 with N2S_SLOW=1 (the pilot: 90/90)."""
    import run_bench as RB
    from n2s import search as SR
    saved = {}
    for l in _SAVED.read_text().splitlines():
        r = json.loads(l)
        if r.get("method") == "agent_labels" and not r.get("error") and not r.get("seed_offset") and not r.get("abl"):
            saved[r["id"]] = r
    items = sorted(RB.load_set("ag_test", 30, 1), key=lambda it: len(it["circuit"].devices))
    if os.environ.get("N2S_SLOW") != "1":
        items = items[:12]
    bad = []
    for it in items:
        L = SR.saved_label_set(RUNS / "A3_test", it["id"], "claude-sonnet-5")
        ev = SR.CandidateEvaluator(it["circuit"])
        best, _ = SR.pool_select(ev, L)
        s = saved[it["id"]]
        if best.ev["crossings"] != s["crossings"] or abs(best.score - s["sel_score"]) > 1e-6:
            bad.append((it["id"], best.ev["crossings"], s["crossings"]))
    assert not bad, f"replay differs on {len(bad)}/{len(items)}: {bad[:6]}"
