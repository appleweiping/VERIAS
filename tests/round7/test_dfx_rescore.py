"""Round 7, R0: DF-X version 2 in the analyzer (scripts/r7/analyze7.py --dfx) and the offline re-score of saved
records (scripts/r7/rescore_dfx.py)."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from n2s import fidelity as F  # noqa: E402
from test_fidelity import _label_case, gm_pair, sc_pair  # noqa: E402


def _load_script(name):
    spec = importlib.util.spec_from_file_location(f"r7_{name}", ROOT / "scripts/r7" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_analyzer_reads_either_version_and_refuses_v1_only_records():
    an = _load_script("analyze7")
    cand, ref = _label_case()
    s2 = F.score(cand, ref, {n: n for n in ref.devices})
    s1 = F.score(cand, ref, {n: n for n in ref.devices}, version=1)
    assert an.DFX_DEFAULT == F.DFX_VERSION
    assert an.term(s2, "DF_X", 2) == s2["DF_X"] and an.term(s2, "DF_X", 1) == pytest.approx(s1["DF_X"])
    assert an.term(s2, "label_f1", 2) is None and an.term(s2, "label_f1", 1) == 0.0
    assert an.term(s2, "tau_y_pos", 1) == s2["tau_y_pos"]            # a term both versions share
    old = {k: v for k, v in s1.items() if k != "dfx_version"}         # a record scored before version 2
    assert an.term(old, "DF_X", 1) == s1["DF_X"] and an.term(old, "DF_X", 2) is None
    rows = {"p1": {"pair": "p1", "df_named": old}, "p2": {"pair": "p2", "df_named": s2}, "p3": {"pair": "p3"}}
    an.DFX = 2
    assert len(an.version_problems("arm", rows)) == 1 and "p1" in an.version_problems("arm", rows)[0]
    an.DFX = 1
    assert an.version_problems("arm", rows) == []
    assert an.df(rows["p2"]) == pytest.approx(s1["DF_X"])
    an.DFX = an.DFX_DEFAULT


def test_rescore_reproduces_v1_and_attributes_the_shift(tmp_path, monkeypatch):
    rs = _load_script("rescore_dfx")
    bench, src = tmp_path / "bench", tmp_path / "runs" / "dev"
    recs = []
    for pid, (cand, ref) in {"lab": _label_case(), "sw": (sc_pair(True), sc_pair(False))}.items():
        (bench / pid).mkdir(parents=True)
        (bench / pid / "reference.json").write_text(ref.to_json())
        v = src / "llm_direct" / pid / "v1"
        v.mkdir(parents=True)
        (v / "drawing.json").write_text(cand.to_json())
        old = F.score(cand, ref, {n: n for n in cand.devices if n in ref.devices}, version=1)
        old.pop("dfx_version")
        recs.append({"pair": pid, "arm": "llm_direct", "deliverable": True, "scored_version": 1, "df_named": old})
    monkeypatch.setattr(rs, "BENCH", bench)
    rows = {}
    for r in recs:
        arm, out = rs.rescore_one(("llm_direct", r, src / "llm_direct", src))
        rows[out["pair"]] = out
        assert out["rescore"]["v1_match"] and out["rescore"]["found_by"] == "v1"
        assert out["df_named"]["dfx_version"] == 2 and out["df_named"]["DF_X"] > out["df_named"]["DF_X_v1"]
    man = {"lab": {"type": "amplifier", "complexity": "simple", "source": "x"},
           "sw": {"type": "switched_capacitor", "complexity": "simple", "source": "x"}}
    summ = rs.summarise({"llm_direct": rows}, man)["llm_direct"]
    assert summ["overall"]["up"] == 2 and summ["overall"]["down"] == 0 and summ["overall"]["shift"] > 0
    assert summ["causes"]["empty_ref_labels"]["pairs"] == ["lab"] and summ["causes"]["switch"]["pairs"] == ["sw"]
    assert summ["check"]["v1_match"] == 2 and not summ["check"]["errors"]
    # the re-scored records are what analyze7 --dfx 2 reads
    an = _load_script("analyze7")
    an.DFX = 2
    assert an.version_problems("llm_direct", rows) == [] and an.df(rows["sw"]) == rows["sw"]["df_named"]["DF_X"]
    an.DFX = an.DFX_DEFAULT
    # a record whose sha names the delivered file is found by it
    (src / "llm_direct" / "sw" / "v1" / "design.sch").write_text("x")
    r = dict(recs[1], sha=rs._sha(src / "llm_direct" / "sw" / "v1" / "design.sch"))
    assert rs.find_drawing(r, src / "llm_direct", src)[1] == "sha"
    assert json.loads(json.dumps(rows["sw"], default=str))["rescore"]["switch_devices"] == ["S1"]


def test_analyzer_refuses_records_of_the_earlier_v2_definition(tmp_path, monkeypatch):
    """Version 2 drops the control pins of vccs / vcvs as well as a switch's: a version-2 record scored before (no
    dfx_control_kinds, i.e. switch only) is refused under --dfx 2 and read under --dfx 1; the re-score attributes the
    shift to the controlled source."""
    an = _load_script("analyze7")
    assert an.DFX_CONTROL_KINDS == sorted(F.CONTROL_PINS)
    cand, ref = gm_pair(), gm_pair(four_pin=False)
    s2 = F.score(cand, ref, {n: n for n in ref.devices})
    early = {k: v for k, v in s2.items() if k != "dfx_control_kinds"}        # a version-2 score of the switch only
    rows = {"p1": {"pair": "p1", "df_named": early}, "p2": {"pair": "p2", "df_named": s2},
            "p3": {"pair": "p3", "df_named": dict(s2, dfx_control_kinds=["switch"])}}
    an.DFX = 2
    probs = an.version_problems("arm", rows)
    assert len(probs) == 1 and "2 records" in probs[0] and "earlier DF-X v2 definition" in probs[0]
    assert "p1" in probs[0] and "p3" in probs[0] and "p2" not in probs[0]
    assert an.version_problems("arm", {"p2": rows["p2"]}) == []
    an.DFX = 1
    assert an.version_problems("arm", rows) == [] and an.df(rows["p1"]) == pytest.approx(s2["DF_X_v1"])
    an.DFX = an.DFX_DEFAULT
    # the offline re-score: v1 reproduced, the source named, the cause 'controlled_source'
    rs = _load_script("rescore_dfx")
    bench, src = tmp_path / "bench", tmp_path / "runs" / "dev"
    (bench / "gm").mkdir(parents=True)
    (bench / "gm" / "reference.json").write_text(ref.to_json())
    (src / "llm_direct" / "gm" / "v1").mkdir(parents=True)
    (src / "llm_direct" / "gm" / "v1" / "drawing.json").write_text(cand.to_json())
    old = F.score(cand, ref, {n: n for n in ref.devices}, version=1)
    old.pop("dfx_version")
    rec = {"pair": "gm", "arm": "llm_direct", "deliverable": True, "scored_version": 1, "df_named": old}
    monkeypatch.setattr(rs, "BENCH", bench)
    _arm, out = rs.rescore_one(("llm_direct", rec, src / "llm_direct", src))
    info = out["rescore"]
    assert info["v1_match"] and info["controlled_source_devices"] == ["G1"] and info["switch_devices"] == []
    assert info["dfx_control_kinds"] == ["switch", "vccs", "vcvs"] and rs.causes(out) == ["controlled_source"]
    assert out["df_named"]["DF_X"] > out["df_named"]["DF_X_v1"]


def test_analyzer_refuses_arms_of_different_commits_or_house_rules(tmp_path, monkeypatch, capsys):
    """Review r7-llm: LLM-direct's saved records (code 70299bc6, rules d8366a9d) and a draft arm at HEAD (rules
    f09c1aff) must not be tabulated side by side unnoticed; --allow-cross-version names the mismatch in the table."""
    an = _load_script("analyze7")
    P = "ar-4369"                                                       # a dev pair of the manifest
    cand, ref = _label_case()
    s2 = F.score(cand, ref, {n: n for n in ref.devices})
    direct = {P: {"pair": P, "harness": "run_direct", "code_version": "70299bc6b3b8+dirty", "claude_version": "x",
                  "rules_sha": "d8366a9d0b6ac366", "deliverable": True, "df_named": s2}}
    draft = {P: {"pair": P, "harness": "run_studio", "code_version": "37e9a12a20a3", "claude_version": "x",
                 "config": {"rules_sha": "f09c1aff7ad66030"}, "deliverable": True, "df_named": s2}}
    probs = an.cross_arm_problems({"llm_direct": direct, "draft_only": draft})
    assert len(probs) == 2 and "code versions differ" in probs[0] and "f09c1aff7ad66030" in probs[1]
    same = {P: dict(draft[P], code_version="70299bc6b3b8+dirty", config={"rules_sha": "d8366a9d0b6ac366"})}
    assert an.cross_arm_problems({"llm_direct": direct, "draft_only": same}) == []
    # -norules (no rules: 'none') and engine arms (no model call) are not house-rule mismatches
    norules = {P: dict(same[P], config={"rules_sha": None})}
    engine = {P: {"pair": P, "code_version": "70299bc6b3b8+dirty", "deliverable": True}}
    assert an.cross_arm_problems({"a": direct, "b": norules, "c": engine}) == []
    old = {P: {"pair": P, "code_version": "70299bc6b3b8+dirty", "claude_version": "x"}}   # before the field
    assert "unrecorded" in an.cross_arm_problems({"a": direct, "b": old})[0]
    root = tmp_path / "runs"
    (root / "dev").mkdir(parents=True)
    for arm, rows in (("llm_direct", direct), ("draft_only", draft)):
        (root / "dev" / f"{arm}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows.values()))
    argv = ["analyze7", "--split", "dev", "--root", str(root), "--arms", "llm_direct,draft_only"]
    monkeypatch.setattr(sys, "argv", argv)
    assert an.main() == 2 and "refused" in capsys.readouterr().out
    out = tmp_path / "t.md"
    monkeypatch.setattr(sys, "argv", argv + ["--allow-cross-version", "--out", str(out)])
    assert an.main() == 0 and "--allow-cross-version" in out.read_text() and "house rules differ" in out.read_text()


def test_rescore_of_version2_records_checks_their_own_v1_and_recomputes_o2_v1(tmp_path, monkeypatch):
    """Merge review finding 8: re-scoring a version-2 record compared the recomputed DF_X_v1 with the record's DF_X
    (the v2 value), a false v1 mismatch, and stored the old (version-2) o2 under o2['v1']."""
    rs = _load_script("rescore_dfx")
    cand, ref = _label_case()
    bench, src = tmp_path / "bench", tmp_path / "runs" / "dev"
    (bench / "lab").mkdir(parents=True)
    (bench / "lab" / "reference.json").write_text(ref.to_json())
    arm = src / "prior_full"
    for k in (0, 1):
        (arm / "lab" / f"v{k}").mkdir(parents=True)
        (arm / "lab" / f"v{k}" / "drawing.json").write_text(cand.to_json())
    s2 = F.score(cand, ref, {n: n for n in ref.devices})
    assert s2["DF_X"] != pytest.approx(s2["DF_X_v1"])                    # the two versions differ on this case
    o2v2 = {"df": {"v0": round(s2["DF_X"], 4), "v1": round(s2["DF_X"], 4)}, "best": 0, "selected": 1, "regret": 0.0,
            "n": 2, "excluded": [2]}
    rec = {"pair": "lab", "arm": "prior_full", "deliverable": True, "scored_version": 1, "df_named": s2, "o2": o2v2}
    monkeypatch.setattr(rs, "BENCH", bench)
    _a, out = rs.rescore_one(("prior_full", rec, arm, src))
    info = out["rescore"]
    assert info["input_version"] == 2 and info["v1_record"] == s2["DF_X_v1"] and info["v1_match"]
    assert out["o2"]["v1"]["df"] == {"v0": round(s2["DF_X_v1"], 4), "v1": round(s2["DF_X_v1"], 4)}
    assert out["o2"]["df"]["v0"] == round(s2["DF_X"], 4) and out["o2"]["excluded"] == [2]
    # a version-1 record keeps being checked against its DF_X
    s1 = F.score(cand, ref, {n: n for n in ref.devices}, version=1)
    s1.pop("dfx_version")
    _a, out1 = rs.rescore_one(("prior_full", dict(rec, df_named=s1), arm, src))
    assert out1["rescore"]["input_version"] == 1 and out1["rescore"]["v1_match"]
