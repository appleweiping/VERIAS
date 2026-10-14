"""I3 -- acceptance contract for the label-selection controls, round 3 after the SECOND review.

Supersedes (to be deleted or skip-marked in the implementation PR):
  test_I3_label_controls.py, test_I3_saved_runs.py  (analysis stage: asserted that the legacy heuristic_labels /
      rules_bonl change; the design keeps them unchanged as legacy rows, so they can never pass -- review must-fix 11)
  test_I3_final_contract.py  (first final design: name-based 'conv' space, LLM-derived budgets)
Design: refine-logs/round3/I3_design.md.  Every test FAILS on the round-2 code except the GUARD tests (A16, C1, C3),
which pass today and must keep passing.

Interfaces under test (design section 6):
  n2s.labels : label_space(c, gate, mode in {all, conv_s, conv_name}), struct_roles(c, use_names), violations,
               rule_nets(c, rule) for R1..R5 and R_prompt, RULES (a-priori / post-hoc flags), make_selector(...)
  n2s.search : PoolShape, ANCHOR_POOL, CandEval, CandidateEvaluator (callable (S, seed) -> CandEval, .pkey(S, seed)),
               ComputeBudget, pool_select, pool_value, run_selector
  scripts/run_bench.py : labels_* methods, NO_LLM, LLM_BUDGETED, decision.json
  scripts/analyze_v3_labels.py : paired_mean_ci, noninferiority_p, tost_mean_p, holm, seed_block_margin, break_even_w

Groups: A unit (no placement, < 10 s) | B engine (real placement on two tiny circuits, server ~2 min) |
        C saved runs (pw-server only; skipped elsewhere).
Run (server): cd r3/I3 && PYTHONPATH=<dev>/src <python> -m pytest -q -p no:cacheprovider test_I3_contract_r3.py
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

# Two-stage Miller op-amp: bias line of fan-out 2 (vbias), reset clock (clk), NAMED channel-driven internal nodes
# (ntail = diff-pair tail, vcomp = Miller zero node: both class 'other' by name), auto-named nodes (n1 = mirror node on
# the signal path, n2 = first-stage output inside the Miller loop), differential inputs and an output.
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
TWO_STAGE_FAN3 = TWO_STAGE.replace(".end", "M9 vout vbias 0 0 nmos\n.end")

# Bias generator (diode references nref, nb fed by a current source / a mirror) and a CS stage with resistive feedback.
BIAS_FB = """* bias generator + resistive-feedback CS stage
I1 vdd nref 10u
M1 nref nref 0 0 nmos
M2 nb nref 0 0 nmos
M3 nb nb vdd vdd pmos
M4 out nb vdd vdd pmos
M5 out inp 0 0 nmos
Rf out inp 100k
.end"""

# Two islands joined only by the bias line vb (island_split auto-labels vb when it is not requested).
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
    from n2s import labels as LB
    c = _c(TWO_STAGE, "two")
    r2 = {n for n in c.nets() if not (is_ground(n) or is_supply(n)) and classify_port(n) is not None}
    assert set(LB.label_space(c, gate="g_name")) == r2 == {"ntail", "vinn", "vinp", "vbias", "vout", "clk", "vcomp"}


def test_A2_g_free_gate_is_I8_A_of_c():
    from n2s import labels as LB
    c = _c(TWO_STAGE, "two")
    assert set(LB.label_space(c, gate="g_free")) == {"n1", "n2", "ntail", "vbias", "vout", "vcomp"}


@pytest.mark.parametrize("gate", ["g_name", "g_free"])
def test_A3_validate_intent_uses_label_space(monkeypatch, gate):
    from n2s import labels as LB
    monkeypatch.setenv("N2S_LABEL_GATE", gate)
    c = _c(TWO_STAGE, "two")
    got = set(A.validate_intent({"label_nets": c.nets()}, c)["label_nets"])
    assert got == set(LB.label_space(c, gate=gate)), f"validate_intent admits {sorted(got)} under gate {gate}"


def test_A4_structural_roles():
    """Review must-fix 3: roles from device-pin incidences.  ntail and vcomp are named 'other' by classify_port but
    are channel-driven internal nodes; n1 is a diode node ON the signal path (mirror load), so not a bias reference;
    n2 sits in the Miller loop (feedback); nref/nb are bias references; inp is the feedback node of the CS stage."""
    from n2s import labels as LB
    want = {"vinn": "sig_in", "vinp": "sig_in", "vbias": "gate_ext", "clk": "gate_ext", "ntail": "chan",
            "vcomp": "chan", "vout": "chan", "n1": "chan", "n2": "fb"}
    for use_names in (True, False):
        assert LB.struct_roles(_c(TWO_STAGE, "two"), use_names=use_names) == want
    assert LB.struct_roles(_c(BIAS_FB, "bfb")) == {"nref": "bias_ref", "nb": "bias_ref", "out": "chan", "inp": "fb"}


def test_A4b_name_free_roles_are_invariant_under_renaming():
    """use_names=False must not read names: renaming every non-rail net leaves the roles unchanged."""
    from n2s import labels as LB
    c = _c(TWO_STAGE, "two")
    ren = {n: f"q{k}" for k, n in enumerate(sorted(n for n in c.nets() if not (is_ground(n) or is_supply(n))))}
    lines = []
    for ln in TWO_STAGE.splitlines():
        t = ln.split()
        if t and t[0][0] in "MRC":                    # device lines: rename the net tokens only
            t = [t[0]] + [ren.get(x, x) for x in t[1:]]
        lines.append(" ".join(t))
    text = "\n".join(lines)
    r1 = LB.struct_roles(c, use_names=False)
    r2 = LB.struct_roles(_c(text, "ren"), use_names=False)
    assert {ren[n]: r for n, r in r1.items()} == r2


def test_A5_structural_convention_space():
    """mode='conv_s': only gate-only lines that are not signal inputs, bias references and named clock phases.
    The name-based space of the first design ('conv_name' = bias/clk/other names) admitted ntail and vcomp."""
    from n2s import labels as LB
    c = _c(TWO_STAGE, "two")
    assert set(LB.label_space(c, gate="g_name", mode="conv_s")) == {"vbias", "clk"}
    assert set(LB.label_space(c, gate="g_name", mode="conv_name")) == {"vbias", "clk", "ntail", "vcomp"}
    assert set(LB.label_space(c, gate="g_free", mode="conv_s")) == {"vbias"}       # clk has one pin: not in g_free
    assert LB.violations(["vbias", "ntail", "vout", "vinp"], LB.struct_roles(c)) == ["ntail", "vinp", "vout"]


def test_A6_rules_and_their_status():
    """R_prompt = the literal prompt text agent.py L59 'externally named nets (bias, clock, port)' -> bias/clk/in/out
    names, any fan-out: the a-priori name rule (review must-fix 4).  R3 = bias/clk (L41 examples).  R4 = bias/clk/other
    is POST HOC (fitted to LLM outputs).  R1 = round-2 heuristic (legacy).  topo_s = the structural convention space."""
    from n2s import labels as LB
    c = _c(TWO_STAGE, "two")
    want = {"R1": set(), "R_prompt": {"vinn", "vinp", "vbias", "vout", "clk"}, "R2": {"vinn", "vinp", "vbias", "clk"},
            "R3": {"vbias", "clk"}, "R4": {"vbias", "clk", "ntail", "vcomp"},
            "R5": {"ntail", "vinn", "vinp", "vbias", "vout", "clk", "vcomp"}, "topo_s": {"vbias", "clk"}}
    for rule, nets in want.items():
        got = set(LB.rule_nets(c, rule, gate="g_name"))
        assert got == nets, f"{rule}: {sorted(got)}"
        assert got <= set(LB.label_space(c, gate="g_name"))
    assert LB.RULES["R_prompt"].a_priori and LB.RULES["R3"].a_priori and LB.RULES["topo_s"].a_priori
    assert not LB.RULES["R4"].a_priori


class _FakeEval:
    """Stands in for search.CandidateEvaluator: records requests, no placement.  Every label set is its own island
    partition (pkey), so placement accounting is exercised; score_fn(S, seed) -> crossings."""
    calls = []

    def __init__(self, c, st=None, time_limit=10.0, score_fn=None, **kw):
        self.c = c
        self.score_fn = score_fn or (lambda S, seed: 3 - (1 if S else 0) + (seed % 2))

    def pkey(self, S, seed):
        return (tuple(sorted(S)), seed)

    def __call__(self, S, seed):
        from n2s import search as SR
        S = frozenset(S)
        _FakeEval.calls.append((tuple(sorted(S)), seed))
        ev = {"exact_strict": True, "symbol_overlaps": 0, "wire_through_symbol": 0, "collinear_overlaps": 0,
              "dangling_ends": 0, "crossings": self.score_fn(S, seed), "bends": 10, "wirelength": 1000.0,
              "convention_score": 1.0, "n_labels": 2 * len(S), "area_per_dev": 1e4, "n_dev": len(self.c.devices),
              "label_wire_syms": 2 * len(S)}
        return SR.CandEval(score=A.score(ev), ev=ev, sch=Schematic(name="stub"), pkey=self.pkey(S, seed),
                           drawn_labels=sorted(S), drawn_wire=sorted(S), rollbacks=[], auto=[])


def test_A7_pool_select_shape_tiebreak_and_symbol_budget():
    from n2s import search as SR
    c = _c(TWO_STAGE, "two")
    _FakeEval.calls = []
    ev = _FakeEval(c)
    best, cands = SR.pool_select(ev, frozenset({"vbias", "clk"}))
    assert SR.ANCHOR_POOL == SR.PoolShape(lab_seeds=(0, 1, 2), unl_seeds=(0,))
    assert _FakeEval.calls == [(("clk", "vbias"), 0), (("clk", "vbias"), 1), (("clk", "vbias"), 2), ((), 0)]
    assert (best.kind, best.seed) == ("lab", 0)
    best_b, _ = SR.pool_select(ev, frozenset({"vbias", "clk"}), sym_budget=3)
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
    import run_bench as RB
    monkeypatch.setenv("N2S_LABEL_GATE", "g_name")
    monkeypatch.setenv("N2S_LABEL_RULE", "R3")
    item = _item(TWO_STAGE, "two")
    agent, _ = _run(RB, item, "agent_labels", tmp_path, monkeypatch, label_nets=("vbias", "clk"))
    rule, _ = _run(RB, item, "labels_rule", tmp_path, monkeypatch)
    assert agent == rule, f"agent_labels requests {sorted(agent)}, labels_rule requests {sorted(rule)}"


@pytest.mark.parametrize("method", ["labels_rule", "labels_topo", "labels_cong", "labels_greedy", "labels_greedy_pa",
                                    "labels_beam", "labels_greedy_cap", "labels_oracle", "agent_labels"])
def test_A9_every_label_method_writes_a_decision_record(tmp_path, monkeypatch, method):
    """decision.json: decided set, space, budget rule, cost, and the labels the drawing actually shows, with their
    structural violations (should-fix 1: drawn set incl. auto-labels and rollbacks, not the requested set)."""
    import run_bench as RB
    monkeypatch.setenv("N2S_LABEL_GATE", "g_name")
    item = _item(TWO_STAGE, "two")
    _run(RB, item, method, tmp_path, monkeypatch)
    recs = list(tmp_path.glob(f"two__{method}__*.decision.json"))
    assert recs, f"{method}: no decision.json in {sorted(p.name for p in tmp_path.iterdir())}"
    d = json.loads(recs[0].read_text())
    need = {"nets", "selector", "gate", "mode", "budget_rule", "llm_budgeted", "n_evals", "n_placements", "llm_calls",
            "llm_latency_s", "wall_s", "drawn_labels", "drawn_wire", "rollbacks", "struct_violations", "pool", "selected"}
    assert need <= set(d), f"missing {sorted(need - set(d))}"
    from n2s import labels as LB
    assert set(d["nets"]) <= set(LB.label_space(item["circuit"], gate="g_name"))
    assert (d["llm_calls"] > 0) == (method == "agent_labels")
    assert d["llm_budgeted"] is False


def test_A9b_llm_labels_on_channel_driven_nets_are_reported_as_violations(tmp_path, monkeypatch):
    import run_bench as RB
    monkeypatch.setenv("N2S_LABEL_GATE", "g_name")
    item = _item(TWO_STAGE, "two")
    _run(RB, item, "agent_labels", tmp_path, monkeypatch, label_nets=("vbias", "ntail", "vout"))
    d = json.loads(next(tmp_path.glob("two__agent_labels__*.decision.json")).read_text())
    assert d["struct_violations"] == ["ntail", "vout"], d["struct_violations"]


def test_A10_registry_llm_flags_and_llm_budgeted_variants():
    """Review must-fix 5: a selector whose budget comes from the LLM's output (|L|, Lw of ANCHOR's drawing) is not a
    no-LLM method; it is registered as LLM_BUDGETED and kept out of NO_LLM."""
    import run_bench as RB
    for m in ("labels_rule", "labels_topo", "labels_cong", "labels_greedy", "labels_greedy_pa", "labels_beam",
              "labels_greedy_cap", "labels_oracle", "labels_ls", "labels_suite"):
        assert m in RB.NO_LLM, f"{m} must be a no-LLM method"
    for m in ("labels_greedy_kL", "labels_ls_kL", "agent_labels_ls"):
        assert m not in RB.NO_LLM, m
    assert {"labels_greedy_kL", "labels_ls_kL"} <= set(RB.LLM_BUDGETED)
    assert "rules_bonl" in RB.NO_LLM                      # legacy row stays


def test_A11_statistics_are_mean_based_with_a_seed_block_margin():
    import numpy as np
    from scipy import stats
    import analyze_v3_labels as AZ
    d = np.array([1.0] * 10 + [-1.0] * 4 + [0.0] * 76)
    lo, hi = AZ.paired_mean_ci(d, alpha=0.05)
    se = d.std(ddof=1) / np.sqrt(len(d))
    t = stats.t.ppf(0.975, len(d) - 1)
    assert abs(lo - (d.mean() - t * se)) < 1e-9 and abs(hi - (d.mean() + t * se)) < 1e-9
    p_ni = AZ.noninferiority_p(d, 0.27)
    assert abs(p_ni - stats.ttest_1samp(d - 0.27, 0, alternative="less").pvalue) < 1e-12
    assert abs(AZ.tost_mean_p(d, 0.27) - max(p_ni, stats.ttest_1samp(d + 0.27, 0, alternative="greater").pvalue)) < 1e-12
    assert list(AZ.holm([0.01, 0.04, 0.03])) == pytest.approx([0.03, 0.06, 0.06])
    # pre-registered margin: sqrt(2) * sigma_seed / sqrt(n), sigma_seed from ANCHOR's three round-2 seed blocks
    assert AZ.seed_block_margin(2.55, 180) == pytest.approx(0.2688, abs=1e-3)
    assert abs(AZ.break_even_w(np.array([0.23]), np.array([-0.78])) - 0.23 / 0.78) < 1e-9


def test_A12_compute_capped_search_never_exceeds_the_cap():
    """Review must-fix 5: the headline matched-search row honours ANCHOR's cost: <= 4 placements and <= E evaluations,
    INCLUDING the final pool; candidates in a fixed a-priori order (pins desc, then name)."""
    from n2s import labels as LB
    from n2s import search as SR
    c = _c(TWO_STAGE, "two")
    ev = _FakeEval(c, score_fn=lambda S, seed: 5 - len(S))          # every label helps: greedy wants everything
    for E in (5, 6, 8):
        sel = LB.make_selector("greedy", gate="g_name", mode="all",
                               compute=SR.ComputeBudget(max_placements=4, max_evals=E))
        dec, best, cands = SR.run_selector(c, ev, sel)
        assert dec.n_placements <= 4 and dec.n_evals <= E, (E, dec.n_placements, dec.n_evals)
        assert dec.llm_calls == 0 and not sel.llm_budgeted


def test_A13_budget_rules_are_llm_free_unless_flagged():
    from n2s import labels as LB
    c = _c(TWO_STAGE, "two")
    sel = LB.make_selector("greedy", gate="g_name", mode="conv_s", budget_rule="k_prompt")
    assert sel.net_budget(c) == len(LB.rule_nets(c, "R_prompt", gate="g_name")) == 5 and not sel.llm_budgeted
    with pytest.raises(ValueError):
        LB.make_selector("greedy", gate="g_name", mode="conv_s", budget_rule="k_llm")          # needs L
    sel_l = LB.make_selector("greedy", gate="g_name", mode="conv_s", budget_rule="k_llm", L=frozenset({"vbias"}))
    assert sel_l.llm_budgeted and sel_l.net_budget(c) == 1


def test_A14_pool_aware_greedy_optimises_the_pool_not_seed_0():
    """Review must-fix 6: seed-0 greedy stops when a label only helps at another pool seed (seed-0 myopia)."""
    from n2s import labels as LB
    from n2s import search as SR
    c = _c(TWO_STAGE, "two")
    ev = _FakeEval(c, score_fn=lambda S, seed: (1 if (S == frozenset({"vbias"}) and seed == 2) else 4 + len(S)))
    d0, _, _ = SR.run_selector(c, ev, LB.make_selector("greedy", gate="g_name", mode="conv_s"))
    dp, best, _ = SR.run_selector(c, ev, LB.make_selector("greedy_pa", gate="g_name", mode="conv_s"))
    assert d0.nets == [] and dp.nets == ["vbias"] and (best.kind, best.seed) == ("lab", 2)


def test_A15_oracle_is_an_upper_bound_of_every_search_in_its_space():
    from n2s import labels as LB
    from n2s import search as SR
    c = _c(TWO_STAGE, "two")
    ev = _FakeEval(c, score_fn=lambda S, seed: {frozenset(): 6, frozenset({"vbias"}): 7, frozenset({"clk"}): 7,
                                                 frozenset({"vbias", "clk"}): 2}[frozenset(S)] + seed % 2)
    vals = {}
    for name in ("greedy", "greedy_pa", "beam", "oracle"):
        dec, best, _ = SR.run_selector(c, ev, LB.make_selector(name, gate="g_name", mode="conv_s"))
        vals[name] = best.score
    assert vals["oracle"] <= min(vals.values()) + 1e-9 and vals["oracle"] < vals["greedy"], vals


def test_A16_GUARD_rules_bonl_is_the_unchanged_legacy_row(tmp_path, monkeypatch):
    """GUARD (passes today): the published Rules-BoN+L row is replicated, not repaired -- heuristic labels at seeds
    {2,3}, unlabeled seeds {0,1} (run_bench.py L110-127).  The fair controls are the new labels_* methods."""
    import run_bench as RB
    calls = []

    def fake_realize(c, st, intent, time_limit=10.0, seed=0):
        labels = tuple(sorted((intent or {}).get("label_nets") or ()))
        calls.append((labels, seed))
        ev = {"exact_strict": True, "symbol_overlaps": 0, "wire_through_symbol": 0, "collinear_overlaps": 0,
              "dangling_ends": 0, "crossings": 3, "bends": 10, "wirelength": 1000.0, "convention_score": 1.0,
              "n_labels": 2 * len(labels), "area_per_dev": 1e4, "n_dev": len(c.devices), "label_wire_syms": 0}
        return Schematic(name="stub"), ev

    monkeypatch.setattr(RB, "realize_intent", fake_realize)
    row = RB.run_one(_item(TWO_STAGE_FAN3, "two3"), "rules_bonl", "-", tmp_path, False, 2, 4)
    assert "error" not in row, row.get("error")
    assert calls == [((), 0), ((), 1), (("vbias",), 2), (("vbias",), 3)], calls


# ============================================================================================ B. engine (placement)
@pytest.mark.parametrize("text,name,sets", [
    (TWO_STAGE, "two", [(), ("vbias",), ("clk", "vbias")]),
    (ISLANDS, "isl", [(), ("vb",), ("in1", "vb")]),
], ids=["two_stage", "islands"])
def test_B1_candidate_evaluator_reproduces_realize_intent(text, name, sets):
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


def test_B2_auto_labels_are_recomputed_per_label_set_and_recorded_as_drawn():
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
    assert "vb" in second.drawn_labels and second.auto == ["vb"] and first.auto == []


def test_B3_conv_space_searches_stay_in_space_and_cap_with_zero_llm_calls():
    from n2s import labels as LB
    from n2s import search as SR
    c = _c(TWO_STAGE, "two")
    ev = SR.CandidateEvaluator(c, time_limit=3.0)
    conv = set(LB.label_space(c, gate="g_name", mode="conv_s"))
    for name in ("greedy", "greedy_pa", "beam", "oracle", "greedy_cap"):
        cap = SR.ComputeBudget(max_placements=4, max_evals=8) if name == "greedy_cap" else None
        sel = LB.make_selector(name.replace("_cap", ""), gate="g_name", mode="conv_s", compute=cap)
        dec, best, cands = SR.run_selector(c, ev, sel)
        assert set(dec.nets) <= conv, (name, dec.nets)
        assert dec.llm_calls == 0 and dec.n_evals >= 1
        if cap:
            assert dec.n_placements <= 4 and dec.n_evals <= 8, (dec.n_placements, dec.n_evals)


# ============================================================================================ C. saved runs (server)
_SAVED = RUNS / "A3_test" / "results.jsonl"
server = pytest.mark.skipif(not _SAVED.exists(), reason="saved runs only on pw-server")


@server
def test_C1_GUARD_planner_prompt_still_hits_the_saved_response_cache():
    import run_bench as RB
    from n2s.llm import CACHE_DIR, _key
    try:
        from n2s.recognize_legacy import recognize as rec_prompt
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


@server
def test_C3_GUARD_margin_source_seed_blocks_are_reproducible():
    """GUARD (passes today): the pre-registered margin delta_X = sqrt(2)*sigma_seed/sqrt(180) uses sigma_seed = per-
    circuit SD of ANCHOR's crossings across its three round-2 seed blocks (A3_dev, R3_abl_s1, R3_abl_s2; 45 AG-dev
    circuits).  If these artifacts change, the pre-registered margin is no longer reproducible."""
    import itertools
    import numpy as np
    blocks = []
    for run in ("A3_dev", "R3_abl_s1", "R3_abl_s2"):
        b = {}
        for l in (RUNS / run / "results.jsonl").read_text().splitlines():
            r = json.loads(l)
            if r.get("method") == "agent_labels" and not r.get("abl"):
                b[r["id"]] = r
        blocks.append(b)
    ids = sorted(set(blocks[0]) & set(blocks[1]) & set(blocks[2]))
    ids = [i for i in ids if all(b[i].get("exact_strict") for b in blocks)]
    X = np.array([[b[i]["crossings"] for i in ids] for b in blocks], float)
    sds = [np.std(X[a] - X[b], ddof=1) for a, b in itertools.combinations(range(3), 2)]
    sigma = float(np.sqrt(np.mean(np.square(sds)) / 2))
    assert len(ids) == 45 and abs(sigma - 2.55) < 0.01, (len(ids), sigma)
