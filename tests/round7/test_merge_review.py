"""Review of the r7-llm merge (refine-logs/round7/DEV_LOG.md, "Merge review of r7-llm"): the harness and analyzer
findings, checked offline with scripted model replies (no model call).

- 5: the learned prior of a dev run is the hold-out prior unless the run says otherwise, records name it relative to
  the repository, and analyze7 refuses an arm (or arms side by side) of several priors;
- 6: the no-draft ablation (llm_plan / llm_loop + exemplars) shows the method's version-2 exemplar section and
  records the brief and exemplar versions;
- 7: the oracle selection (o2) leaves out the versions an arm can never deliver (B_unmirrored);
- 9: run_direct labels its rules variants, records no rules sha without rules, and takes --out-root / --cache-dir;
- 10: run7 resumes by code version and failure, refuses a dirty tree and a leaking prior, and names its harness;
- 13: analyze7's paired table has the exact sign test and Holm-adjusted p values per family.
(Findings 1-4, 8, 11 and 16 are tested next to the code they touch: test_role_blocks, test_merge_llm /
test_conventions_r9, test_eeschematic7, test_studio_draft, test_dfx_rescore, test_holdout.)"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from n2s.model import ScriptedClient  # noqa: E402

BENCH = ROOT / "data/external/r7_bench"
PID = "ar-4369"                   # dev_probe30; its top exemplar is ag-71 (sim 0.672, outside the hold-out)


def _load_script(name):
    spec = importlib.util.spec_from_file_location(f"r7mr_{name}", ROOT / "scripts/r7" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class NoPrior:
    """No predict_pairs: the proposal has the dev statistics' decisions only."""


# ============================================================================================ 5: the learned prior
def test_dev_runs_refuse_a_prior_that_may_have_seen_the_evaluation_pairs(capsys):
    rs = _load_script("run_studio")
    assert rs.prior_leak("dev", rs.PRIOR_DEV) is None and rs.prior_leak("val", rs.PRIOR) is None
    why = rs.prior_leak("dev", rs.PRIOR)
    assert "models/r7/layout_prior_devholdout.pkl, not models/r7/layout_prior.pkl" in why
    assert rs.rel_path(rs.PRIOR_DEV) == "models/r7/layout_prior_devholdout.pkl"
    rc = rs.main(["--split", "dev", "--arm", "prior_full", "--ids", PID, "--prior", str(rs.PRIOR), "--allow-dirty",
                  "--out-root", "/nonexistent/never-written"])
    assert rc == 2 and "refused: on dev the prior must be the hold-out prior" in capsys.readouterr().out
    r7 = _load_script("run7")
    assert r7.prior_leak("dev", r7.PRIOR_DEV) is None and r7.prior_leak("dev", ROOT / "models/r7/layout_prior.pkl")


def test_analyze7_refuses_mixed_or_leaking_priors():
    an = _load_script("analyze7")
    a = {"pair": "p1", "code_version": "c", "harness": "run_studio", "prior_sha": "2e596e1a2cc6b83d",
         "prior_file": "models/r7/layout_prior_devholdout.pkl"}
    b = dict(a, pair="p2", prior_sha="01c9a7d2058aa181", prior_file="models/r7/layout_prior.pkl")
    probs = an.mixing_problems("prior_full", {"p1": a, "p2": b})
    assert len(probs) == 1 and "2 learned priors" in probs[0] and "layout_prior.pkl" in probs[0]
    assert an.mixing_problems("prior_full", {"p1": a}) == []
    assert "prior_leak" in an.mixing_problems("x", {"p1": dict(a, prior_leak="on dev ...")})[0]
    cross = an.cross_arm_problems({"prior_full": {"p1": a}, "draft_only": {"p1": b},
                                   "llm_direct": {"p1": {"pair": "p1", "code_version": "c"}}})
    assert cross == ["learned priors differ across arms (prior_sha): prior_full 2e596e1a2cc6b83d; draft_only "
                     "01c9a7d2058aa181"]
    assert an.cross_arm_problems({"prior_full": {"p1": a}, "draft_only": {"p1": dict(a)}}) == []


# ============================================================================================ 6: no-draft ablation
def test_no_draft_ablation_shows_the_methods_exemplar_section(tmp_path):
    from n2s.studio import drivers as D
    from n2s.studio import tools as T
    from n2s.studio.session import Session

    s = Session((BENCH / PID / "input.sp").read_text(), tmp_path / "plan", PID, render=False)
    cl = ScriptedClient([json.dumps({"edits": [], "notes": "keep"})])
    r = D.run_fixed(s, cl, "llm_plan", T.Budget(), prior=NoPrior(), exemplars=3)
    cfg = r["config"]
    assert (cfg["exemplars_k"], cfg["exemplars_version"], cfg["ex_min_sim"]) == (3, 2, D.EX_MIN_SIM)
    # round 8: the no-draft ablation shows no brief either, as the method (it differs by the draft only)
    assert cfg["brief_version"] is None and cfg["exemplar_transfer"]["exemplar"] == "ag-71"
    calls = [json.loads(x) for x in (Path(s.out) / "tools.jsonl").read_text().splitlines()]
    ex = [c for c in calls if c["tool"] == "exemplars"]
    assert ex and ex[0]["args"] == {"k": 3, "min_sim": D.EX_MIN_SIM}
    user = cl.calls[0].messages[-1].text
    assert "# Arrangement of a similar official drawing, transferred onto your devices" in user
    assert "\n# Exemplars\n" not in user                      # the version-1 section
    assert r["exemplars"] and r["exemplars"][0]["id"] == "ag-71"


# ============================================================================================ 7: o2
def test_o2_leaves_out_versions_the_arm_can_never_deliver():
    from test_fidelity import ladder

    from n2s.fidelity import random_baseline

    rs = _load_script("run_studio")
    ref = ladder()
    cand = random_baseline(ref, 0)
    drawings = [cand, ref, cand]                               # v1 (a B_unmirrored, say) matches the reference
    s = SimpleNamespace(versions=[SimpleNamespace(deliverable=True)] * 3, drawing=lambda i: drawings[i])
    full = rs.o2(s, [0, 1, 2], 2, ref)
    assert full["best"] == 1 and full["regret"] > 0 and full["excluded"] == []
    sel = rs.o2(s, [0, 1, 2], 2, ref, exclude=[1])
    assert sel["best"] == 0 and sel["regret"] == 0.0 and sel["n"] == 2 and sel["excluded"] == [1]
    assert "v1" not in sel["df"]


# ============================================================================================ 9: run_direct
def test_run_direct_labels_its_rules_variants_and_takes_an_out_root(tmp_path, capsys):
    rd = _load_script("run_direct")
    an = _load_script("analyze7")
    assert rd.arm_label("", "R") == "llm_direct-norules" and rd.arm_label("R", "R") == "llm_direct"
    assert rd.arm_label("other", "R") == f"llm_direct+rules{rd.rules_sha('other')[:8]}"
    assert rd.rules_sha("") is None
    rc = rd.main(["--split", "dev", "--ids", PID, "--no-rules", "--rounds", "0", "--jobs", "1", "--allow-dirty",
                  "--out-root", str(tmp_path)], client_factory=lambda: ScriptedClient(["no file here"]))
    assert rc == 0
    [rec] = [json.loads(x) for x in (tmp_path / "dev" / "llm_direct-norules.jsonl").read_text().splitlines()]
    assert rec["arm"] == "llm_direct-norules" and rec["rules_sha"] is None and rec["rules_chars"] == 0
    assert an._rules_sha(rec) == "none"
    assert (tmp_path / "dev" / "llm_direct-norules" / PID).is_dir()
    assert not (tmp_path / "dev" / "llm_direct.jsonl").exists()


# ============================================================================================ 10: run7
def test_run7_resumes_by_code_version_and_refuses_a_dirty_tree(tmp_path, monkeypatch, capsys):
    r7 = _load_script("run7")
    monkeypatch.setenv("N2S_RUN7_ROOT", str(tmp_path))       # main(--root) sets it; restored after the test
    log = tmp_path / "rules.jsonl"
    log.write_text("".join(json.dumps(r) + "\n" for r in (
        {"pair": "a", "code_version": "0000oldcode0"}, {"pair": "b", "code_version": "new"},
        {"pair": "c", "code_version": "new", "error": "RuntimeError: x"}, {"pair": "d", "code_version": "new"},
        {"pair": "d", "code_version": "old"})))
    assert r7.resume_done(log, "new") == {"b"}
    import n2s.provenance as P
    monkeypatch.setattr(P, "code_version", lambda *a, **k: {"code_version": "abc+dirty.x", "dirty": True})
    assert r7.main(["--split", "dev", "--arm", "rules", "--ids", "ag-972", "--root", str(tmp_path)]) == 2
    assert "refused: the tree differs from HEAD" in capsys.readouterr().out
    monkeypatch.setattr(P, "code_version", lambda *a, **k: {"code_version": "abc", "dirty": False})
    assert r7.main(["--split", "dev", "--arm", "prior", "--ids", "ag-972", "--root", str(tmp_path),
                    "--prior", str(ROOT / "models/r7/layout_prior.pkl")]) == 2
    assert "refused: on dev the prior must be the hold-out prior" in capsys.readouterr().out
    assert not (tmp_path / "dev").exists()


# ============================================================================================ 13: statistics
def test_paired_table_has_the_sign_test_and_holm_per_family():
    an = _load_script("analyze7")
    assert an.sign_p([0.1] * 5 + [0.0] * 25) == pytest.approx(0.0625)
    assert an.sign_p([0.0] * 4) == 1.0 and an.sign_p([0.1, -0.1]) == pytest.approx(1.0)
    h = an.holm({"a": 0.01, "b": 0.04, "c": 0.03, "d": None})
    assert h["a"] == pytest.approx(0.03) and h["c"] == pytest.approx(0.06) and h["b"] == pytest.approx(0.06)
    assert h["d"] is None and an.holm({}) == {}
    assert an.families(["x", "y", "z"], ["externals=x,y"]) == {"x": "externals", "y": "externals", "z": "all"}
