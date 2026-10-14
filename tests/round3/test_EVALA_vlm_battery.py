"""EVAL-A (WP-L) -- the VLM task battery that replaces the retired human study (ROUND3_DECISIONS U2; ACCEPTANCE S9).

Carries over the battery-relevant assertions of the retired human-study tests and pins the WP-L tooling:
  * items have ground truth from the netlist or the annotation only; T1/T2 (connectivity) are netlist-sourced,
    T1 is balanced, question pins are terminals a reader can identify, T3 only when stable or annotated, T5 only from
    annotation pairs that pass the consistency rule, T6 only valid single-fault items (test_I4_study_design_v2 B);
  * the battery report has a positive-control gate, infers nothing when the gate fails, and never concludes
    'equivalent' (test_I4_study_design_v3 B, E);
  * orthogonal edit cells hold N1's wire geometry / label positions fixed (test_I4_study_design_v3 C);
  * read-back parse is lenient and explicit, preference reports consistency classes, cached read-backs are rescored
    offline, and stimulus generation refuses a different solver environment.
No test calls an API: every VLM answer is injected by monkeypatching n2s.evals.chat.
"""
from __future__ import annotations

import json
import os
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import n2s.evals as E  # noqa: E402
from n2s import comprehension as comp  # noqa: E402
from n2s.netlist import parse_netlist  # noqa: E402

AMP = """* two-stage amplifier
M1 x vinp tail 0 NMOS
M2 o1 vinn tail 0 NMOS
M3 x x vdd vdd PMOS
M4 o1 x vdd vdd PMOS
M5 tail vb 0 0 NMOS
M6 out o1 vdd vdd PMOS
M7 out vb 0 0 NMOS
M8 vb vb 0 0 NMOS
Ib vdd vb 10u
.end
"""


def _fake_chat(text):
    def chat(model, messages, **kw):  # noqa: ARG001
        return {"text": text, "usage": {"in": 0, "out": 0}, "latency": 0.0, "cached": True, "model": model}
    return chat


# --------------------------------------------------------------------------------------------- items
def test_items_have_netlist_or_annotation_ground_truth_and_connectivity_is_primary():
    import make_tasks as MT
    c = parse_netlist(AMP, name="amp")
    ann = {"diff_pairs": [["M1", "M2"], ["M3", "M5"]]}           # the second pair is inconsistent: never an item
    items = MT.make_items(c, "amp", "fixture", random.Random(0), n_t1=4, n_t2=2, n_t3=2, n_t6=2, annotation=ann)
    tasks = {it["task"] for it in items}
    assert {"trace_connection", "net_members"} <= tasks
    for it in items:
        assert it["answer_source"] in ("netlist", "annotation")
        if it["task"] in ("trace_connection", "net_members", "locate_error"):
            assert it["answer_source"] == "netlist"
    t1 = [it for it in items if it["task"] == "trace_connection"]
    assert {it["answer"] for it in t1} == {"yes", "no"}                    # balanced
    for it in t1:
        for dev, pin in (it["question"]["pin_a"], it["question"]["pin_b"]):
            assert pin in ("g", "b", "c", "e", "p", "n", "a", "k", "cp", "cn"), (dev, pin)   # identifiable terminals
        ans = comp.same_net(c, tuple(it["question"]["pin_a"]), tuple(it["question"]["pin_b"]))
        assert it["answer"] == ("yes" if ans else "no")
    for it in items:
        if it["task"] == "net_members":
            assert {tuple(m) for m in it["answer"]} == comp.net_members(c, c.device(it["question"]["pin"][0]).pins[
                it["question"]["pin"][1]])
        if it["task"] == "signal_path":
            assert comp.stable_answer(c, "signal_path", it["question"]["src"], it["question"]["dst"]) == it["answer"]
        if it["task"] == "identify_diff_pair":
            assert it["answer_source"] == "annotation" and sorted([it["question"]["device"], it["answer"]]) == ["M1", "M2"]
        if it["task"] == "locate_error":
            f = it["fault"]
            bad = parse_netlist(AMP, name="amp")
            bad.device(f["device"]).pins[f["pin"]] = f["to"]
            assert comp.fault_locations(c, bad) == {f["device"]} == {it["answer"]}
    assert sum(it["task"] == "identify_diff_pair" for it in items) == 1


def test_net_member_items_never_list_bulk_pins():
    import make_tasks as MT
    c = parse_netlist(AMP, name="amp")
    for it in MT.make_items(c, "amp", "fixture", random.Random(3), n_t1=0, n_t2=5, n_t3=0):
        for dev, pin in it["answer"]:
            assert not (c.device(dev).kind in ("nmos", "pmos") and pin == "b")


def test_score_task_uses_visible_pin_classes():
    c = parse_netlist(AMP, name="amp")
    item = {"task": "net_members", "question": {"pin": ["M5", "g"]}}
    # vb: M5.g, M7.g, M8.g, M8.d, Ib.n -- a reader cannot tell M8's drain from its source
    ok = E.score_task(c, item, ["M5:gate", "M7:gate", "M8:gate", "M8:drain/source", "Ib:- terminal"])
    assert ok["correct"] and ok["f1"] == 1.0
    miss = E.score_task(c, item, ["M5:gate", "M7:gate"])
    assert not miss["correct"] and 0 < miss["f1"] < 1
    t1 = {"task": "trace_connection", "question": {"pin_a": ["M5", "g"], "pin_b": ["M7", "g"]}}
    assert E.score_task(c, t1, "yes")["correct"] and not E.score_task(c, t1, "no")["correct"]


def test_ask_task_parses_json_answers_offline(monkeypatch):
    c = parse_netlist(AMP, name="amp")
    item = {"task": "trace_connection", "question": {"pin_a": ["M5", "g"], "pin_b": ["M7", "g"]}}
    monkeypatch.setattr(E, "chat", _fake_chat('```json\n{"answer": "yes", "confidence": 4}\n```'))
    r = E.ask_task(b"png", item, "offline-reader", c)
    assert r["parse_ok"] and r["answer"] == "yes" and r["confidence"] == 4
    monkeypatch.setattr(E, "chat", _fake_chat("I cannot tell."))
    r = E.ask_task(b"png", item, "offline-reader", c)
    assert not r["parse_ok"] and r["answer"] is None
    assert E.score_task(c, item, r["answer"])["correct"] is False


# --------------------------------------------------------------------------------------------- report
def _answers(tmp_path, pc_easy_right, pc_hard_right, main_a, main_b):
    recs = []
    for k in range(12):
        recs.append({"item_id": f"pc{k}", "circuit": f"c{k % 6}", "block": "positive_control", "reader": "r",
                     "condition": "posctl_easy", "correct": k < pc_easy_right})
        recs.append({"item_id": f"pc{k}", "circuit": f"c{k % 6}", "block": "positive_control", "reader": "r",
                     "condition": "posctl_hard", "correct": k < pc_hard_right})
    for k in range(20):
        recs.append({"item_id": f"m{k}", "circuit": f"d{k % 10}", "block": "main", "reader": "r",
                     "condition": "agent_labels", "correct": k < main_a})
        recs.append({"item_id": f"m{k}", "circuit": f"d{k % 10}", "block": "main", "reader": "r",
                     "condition": "agent_labels_wired", "correct": k < main_b})
    p = tmp_path / "battery.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in recs))
    return p


def test_report_gates_on_the_positive_control_and_never_concludes_equivalence(tmp_path):
    import run_evals as RE
    lines = []
    p = _answers(tmp_path, pc_easy_right=12, pc_hard_right=2, main_a=10, main_b=10)
    gate = RE.report(str(p), "agent_labels:agent_labels_wired", boot=200, out=lines.append)
    text = "\n".join(lines).lower()
    assert gate["r"] is True and "positive control r" in text and "detected" in text
    dec = [ln.lower() for ln in lines if ln.lower().startswith("decision")]
    assert dec and not any("equivalent" in d for d in dec) and "inconclusive" in dec[0]
    lines.clear()
    p = _answers(tmp_path, pc_easy_right=6, pc_hard_right=6, main_a=20, main_b=2)
    gate = RE.report(str(p), "agent_labels:agent_labels_wired", boot=200, out=lines.append)
    dec = [ln.lower() for ln in lines if ln.lower().startswith("decision")]
    assert gate["r"] is False and "no inference" in dec[0]
    lines.clear()
    p = _answers(tmp_path, pc_easy_right=12, pc_hard_right=1, main_a=20, main_b=2)
    RE.report(str(p), "agent_labels:agent_labels_wired", boot=200, out=lines.append)
    dec = [ln.lower() for ln in lines if ln.lower().startswith("decision")]
    assert "better" in dec[0] and "below 48" in dec[0]


def test_mcnemar_exact_values():
    import run_evals as RE
    assert RE.mcnemar_exact(0, 0) == 1.0
    assert abs(RE.mcnemar_exact(10, 0, one_sided=True) - 1 / 1024) < 1e-12
    assert abs(RE.mcnemar_exact(10, 0) - 2 / 1024) < 1e-12


# --------------------------------------------------------------------------------------------- read-back / judges
def test_lenient_parse_reports_rejected_statements():
    rc, info = E.parse_reading("```spice\nM1 x vinp tail 0 NMOS\nthis line is prose\nR1 a\n.end\n```")
    assert len(rc.devices) == 1 and info["unparsed"] == 2 and info["parse_error"] is None
    out = E.score_reading("no netlist here", parse_netlist(AMP, name="amp"))
    assert out["vrt_exact"] is False and out["vrt_error_class"] == "unreadable" and out["vrt_unparsed"] >= 1


def test_legacy_record_is_the_round2_record():
    c = parse_netlist(AMP, name="amp")
    swapped = AMP.replace("vinp", "@@").replace("vinn", "vinp").replace("@@", "vinn")
    leg = E.score_reading(f"```spice\n{swapped}```", c, legacy=True)
    assert set(leg) == {"vrt_model", "vrt_n_read", "vrt_in", "vrt_out", "vrt_exact", "vrt_ged", "vrt_f1"}
    assert leg["vrt_exact"] is True                                  # round 2 credited the swapped reading
    new = E.score_reading(f"```spice\n{swapped}```", c)
    assert new["vrt_exact"] is False and new["vrt_exact_iso"] is True and new["vrt_error_class"] == "port_binding"


def test_preference_consistency_classes(monkeypatch):
    assert E.consistency("A", "B") == "win" and E.consistency("B", "A") == "loss"
    assert E.consistency("tie", "tie") == "tie" and E.consistency("A", "A") == "position_biased"
    assert E.consistency("A", "tie") == "mixed"
    monkeypatch.setattr(E, "chat", _fake_chat('{"winner": "A", "reason": "x"}'))
    s, votes, cons = E.preference(b"x", b"y", "offline-judge", with_consistency=True)
    assert votes == ("A", "A") and s == 0.5 and cons == "position_biased"
    assert E.preference(b"x", b"y", "offline-judge") == (0.5, ("A", "A"))   # round-2 signature unchanged


def test_rescore_readback_reads_the_cache_offline(tmp_path, monkeypatch):
    import rescore_readback as RR
    import n2s.llm as LLM
    c = parse_netlist(AMP, name="amp")
    png = b"\x89PNG fake"
    msgs = [{"role": "user", "content": [{"type": "text", "text": E.READ_PROMPT}, LLM.image_part(png)]}]
    k = LLM._key("reader", msgs, RR.READ_PARAMS, 0)
    (tmp_path / k[:2]).mkdir()
    (tmp_path / k[:2] / f"{k}.json").write_text(json.dumps({"text": f"```spice\n{AMP}```", "usage": {"in": 1, "out": 2}}))
    assert RR.cached_reply(png, "reader", cache_dir=tmp_path)["usage"]["out"] == 2
    assert RR.cached_reply(b"other", "reader", cache_dir=tmp_path) is None
    run = tmp_path / "run"
    (run / "artifacts").mkdir(parents=True)
    for m in ("rules_bon", "rules"):                                  # two methods, byte-identical picture
        (run / "artifacts" / f"amp__{m}__{m}.png").write_bytes(png)
    (run / "evals.jsonl").write_text("\n".join(json.dumps({"key": ["vrt", "amp", m, "reader"], "vrt_exact": True})
                                               for m in ("rules_bon", "rules")))
    recs = list(RR.rescore(run, {"amp": c}, "claude-sonnet-5", cache_dir=tmp_path))
    assert len(recs) == 1 and recs[0]["multiplicity"] == 2 and recs[0]["vrt_exact"] is True
    assert recs[0]["methods"] == ["rules", "rules_bon"]


# --------------------------------------------------------------------------------------------- stimuli
def test_stimulus_scripts_refuse_a_different_solver_environment(tmp_path):
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), N2S_CPSAT_WORKERS="4", N2S_CPSAT_DET="1", PYTHONHASHSEED="0")
    out = subprocess.run([sys.executable, str(ROOT / "scripts" / "make_stimuli.py"), "--run", str(tmp_path),
                          "--out", str(tmp_path / "s")], capture_output=True, text=True, timeout=300, env=env)
    assert out.returncode != 0 and "solver environment" in (out.stderr + out.stdout).lower()


def test_orthogonal_edit_cells_hold_n1_geometry_fixed():
    pytest.importorskip("ortools")
    import make_stimuli as MS
    from n2s.recognize import recognize
    from n2s.stimuli import StimulusError, bridge_crossings, edit_summary, label_net, net_crossings
    c = parse_netlist(AMP.replace("M7 out vb 0 0 NMOS", "M7 out vb2 0 0 NMOS\nM9 vb2 vb2 0 0 NMOS\nIb2 vdd vb2 10u"),
                      name="amp2")
    st = recognize(c)
    c1, r1 = MS.realize_variant(c, st, ["vb", "vb2"], 0, wire_label_nets=False)
    c1w, r2 = MS.realize_variant(c, st, ["vb", "vb2"], 0, wire_label_nets=True)
    assert MS.placement_hash(c1) == MS.placement_hash(c1w)
    done = 0
    for n1 in ("vb", "vb2"):
        try:
            lw = label_net(c1w, c, n1, like=c1)
        except StimulusError:
            continue
        s_ww, s_lw = edit_summary(c1w, c1w, n1), edit_summary(c1w, lw, n1)
        assert s_lw["crossings"] == 0 and s_lw["label_hops"] >= 1 and s_ww["label_hops"] == 0
        assert s_lw["placement_hash"] == s_ww["placement_hash"]
        if net_crossings(c1w, n1):
            wb = bridge_crossings(c1w, c, n1)
            lb = label_net(wb, c, n1, like=c1)
            s_wb, s_lb = edit_summary(c1w, wb, n1), edit_summary(c1w, lb, n1)
            assert s_ww["n1_path_hash"] == s_wb["n1_path_hash"] and s_ww["crossings"] > s_wb["crossings"] == 0
            assert s_lw["n1_label_hash"] == s_lb["n1_label_hash"]
        done += 1
    assert done >= 1
