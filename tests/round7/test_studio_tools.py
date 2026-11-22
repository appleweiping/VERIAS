"""Studio tools (round 7, builder C): workbench registry, budget, logging, finalize, MCP server, CLI, prompts/SKILL.md,
drivers (fixed / API agent / Claude Code command), selection and the decision ledger.

Deterministic, offline, no real model calls (n2s.model ScriptedClient). The operation and analysis modules of the
other builders (n2s.studio.ops, n2s.studio.brief) are replaced by small fakes where a test needs fixed behaviour; the
last test runs the real modules and is skipped unless both import with their interfaces.
"""
from __future__ import annotations

import copy
import importlib
import json
import os
import subprocess
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s.drawing import DDevice, DLabel, DPin, DWire, Drawing
from n2s.model import ScriptedClient
from n2s.studio import drivers as D
from n2s.studio import ledger as L
from n2s.studio import prompts as P
from n2s.studio import tools as T

# A generic cascode stage with a PMOS current-source load (written for this test).
DECK = """.subckt dut VDD VSS Vb2 Vb1 Vin Vout
XM3 Vout Vb2 VDD VDD sky130_fd_pr__pfet_01v8 l=0.15 w=1 nf=1 m=1
XM1 n1 Vin VSS VSS sky130_fd_pr__nfet_01v8 l=0.15 w=1 nf=1 m=1
XM2 Vout Vb1 n1 VSS sky130_fd_pr__nfet_01v8 l=0.15 w=1 nf=1 m=1
.ends dut
.end
"""
PROPOSAL = {"relations": [["XM3", "above", "XM2", 20], ["XM2", "above", "XM1", 20], ["XM2", "same_col", "XM1", 10]],
            "label_nets": [], "port_side": {"Vin": "L", "Vout": "R"}}
EDITS = [{"op": "label_net", "net": "Vb1", "reason": "bias line drawn by name"}]
EXPECTED_TOOLS = ("apply_ops", "brief", "draw_plan", "edit_tcl", "exemplars", "finalize", "house_rules", "propose",
                  "show", "status")


class NoPrior:
    """A prior stand-in without predict_pairs: proposals come from the fake brief, selection skips prior_ll."""


# ============================================================================================== fakes
def _fake_ops() -> types.ModuleType:
    m = types.ModuleType("n2s.studio.ops")
    obj = lambda props, req: {"type": "object", "properties": {"op": {"type": "string"}, **props},
                              "required": list(req), "additionalProperties": False}
    m.OPS = {
        "label_net": {"name": "label_net", "kind": "plan", "help": "draw a net as labels",
                      "schema": obj({"net": {"type": "string"}}, ["net"])},
        "wire_net": {"name": "wire_net", "kind": "plan", "help": "draw a net as one wire tree",
                     "schema": obj({"net": {"type": "string"}}, ["net"])},
        "relate": {"name": "relate", "kind": "plan", "help": "a relation between two devices",
                   "schema": obj({"a": {"type": "string"}, "rel": {"type": "string", "enum": list(T.REL_OPS)},
                                  "b": {"type": "string"}}, ["a", "rel", "b"])},
        "flip": {"name": "flip", "kind": "edit", "help": "mirror a device",
                 "schema": obj({"dev": {"type": "string"}}, ["dev"])},
        "tcl": {"name": "tcl", "kind": "edit", "help": "expert script",
                "schema": obj({"script": {"type": "string"}}, ["script"])},
    }

    def apply_ops(session, base, ops):
        if [o["op"] for o in ops] == ["tcl"]:                     # an unchanged copy of the saved file
            v = session.from_sch(session.versions[base].sch, tag="tcl", parent=base, ops=list(ops))
            return v, [{"op": ops[0], "status": "applied", "reason": "", "blame": None}]
        plan = copy.deepcopy(session.versions[base].plan or {})
        res, n = [], 0
        for o in ops:
            if o["op"] == "label_net":
                plan.setdefault("label_nets", [])
                plan["label_nets"] = sorted(set(plan["label_nets"]) | {o["net"]})
            elif o["op"] == "wire_net":
                plan["label_nets"] = [x for x in plan.get("label_nets", []) if x != o["net"]]
            elif o["op"] == "relate":
                plan.setdefault("relations", []).append([o["a"], o["rel"], o["b"]])
            else:
                res.append({"op": o, "status": "refused", "reason": "not in the fake", "blame": None})
                continue
            res.append({"op": o, "status": "applied", "reason": "", "blame": None})
            n += 1
        if not n:
            return None, res
        v = session.from_plan(plan, tag="ops", parent=base)
        v.ops = list(ops)
        return v, res

    m.apply_ops = apply_ops
    return m


def _fake_brief() -> types.ModuleType:
    m = types.ModuleType("n2s.studio.brief")
    m.brief = lambda session: "BRIEF: cascode XM2 over XM1, PMOS load XM3; input Vin, output Vout"
    m.house_rules = lambda: "RULES: PMOS above NMOS; inputs left, outputs right"
    m.propose = lambda session, prior=None: {"plan": copy.deepcopy(PROPOSAL), "decisions": [],
                                             "text": "P1 relation XM3 above XM2 conf=0.99 - PMOS over NMOS"}
    m.exemplars = lambda session, k=3: [{"text": f"[{i}] exemplar"} for i in range(k)]
    return m


@pytest.fixture
def fakes(monkeypatch):
    import n2s.studio as pkg

    o, b = _fake_ops(), _fake_brief()
    b2 = types.ModuleType("n2s.studio.brief2")      # the default brief (version 2, R5) gives the fake's text too
    b2.brief = b.brief
    monkeypatch.setitem(sys.modules, "n2s.studio.ops", o)
    monkeypatch.setitem(sys.modules, "n2s.studio.brief", b)
    monkeypatch.setitem(sys.modules, "n2s.studio.brief2", b2)
    monkeypatch.setattr(pkg, "ops", o, raising=False)
    monkeypatch.setattr(pkg, "brief", b, raising=False)
    return o, b


@pytest.fixture
def deck(tmp_path):
    p = tmp_path / "deck.sp"
    p.write_text(DECK)
    return p


def _session(tmp_path, name="job"):
    return T.open_job(tmp_path / name, tmp_path / "deck.sp")


# ============================================================================================== registry and schemas
def _closed(schema, path="$"):
    bad = []
    if schema.get("type") == "object" and "properties" in schema and schema.get("additionalProperties") is not False \
            and path.count(".") <= 1 and "items" not in path:
        bad.append(path)
    for k, v in (schema.get("properties") or {}).items():
        if isinstance(v, dict) and v.get("type") == "object" and "properties" in v:
            bad += _closed(v, f"{path}.{k}")
    return bad


def test_tool_list_is_constant_sorted_and_closed():
    defs = T.tool_defs()
    assert tuple(d["name"] for d in defs) == EXPECTED_TOOLS == T.TOOL_NAMES
    assert defs == T.tool_defs()                                     # constant
    for d in defs:
        s = d["inputSchema"]
        assert s["type"] == "object" and s["additionalProperties"] is False, d["name"]
        assert not _closed(s), d["name"]
        assert set(d["annotations"]) >= {"readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint"}
        assert len(d["description"]) <= 900
    plan = next(d for d in defs if d["name"] == "draw_plan")["inputSchema"]["properties"]["plan"]
    assert plan["additionalProperties"] is False and set(plan["properties"]) == set(T.MODEL_PLAN_KEYS)
    ro = {d["name"] for d in defs if d["annotations"]["readOnlyHint"]}
    assert ro == {"brief", "house_rules", "propose", "exemplars", "show", "status"}


def test_validate_lists_every_problem_with_suggestions(deck, tmp_path):
    s = _session(tmp_path)
    errs = T.validate({"plan": {}, "colour": 1}, T.TOOL_DOCS[4][2])
    assert any("unknown key 'colour'" in e for e in errs)
    errs = T.plan_problems(s, {"relations": [["M1", "beside", "XM2"]], "label_nets": ["vb1"], "lables": []})
    assert any("did you mean 'label_nets'" in e for e in errs)
    errs = T.plan_problems(s, {"relations": [["M1", "beside", "XM2"]], "label_nets": ["vb1"],
                               "orient": {"XM3": {"gate": "L"}}})
    assert any("unknown device 'M1'" in e and "XM1" in e for e in errs)
    assert any("'beside'" in e for e in errs)
    assert any("unknown net 'vb1'" in e and "case-sensitive" in e for e in errs)
    assert len(errs) == 3
    # the engine's pairs / wire_nets keys are plan keys too (ops.mirror_pair / wire_net write them)
    errs = T.plan_problems(s, {"pairs": [["XM1", "XM3"], ["XM2", "XM9"]], "label_nets": ["Vb1"],
                               "wire_nets": ["Vb1", "vb2"]})
    assert any("pairs[0]" in e and "one kind" in e for e in errs)
    assert any("pairs[1]" in e and "unknown device 'XM9'" in e for e in errs)
    assert any("unknown net 'vb2'" in e and "plan.wire_nets" in e for e in errs)
    assert any("both label_nets and wire_nets" in e for e in errs) and len(errs) == 4
    assert T.plan_problems(s, {"pairs": [["XM1", "XM2"]], "wire_nets": ["n1"]}) == []
    assert T.plan_problems(s, {"pairs": [["XM1", "XM2"], ["XM2", "XM1"]]})[0].endswith("(one pair per device)")


# ============================================================================================== workbench on a real session
def test_workbench_draw_show_status_and_log(deck, tmp_path):
    s = _session(tmp_path)
    wb = T.Workbench(s, T.Budget(max_actions=3, max_calls=20), prior=NoPrior())
    o = wb.call("draw_plan", {"plan": {}, "tag": "rules"})
    assert not o.is_error and o.version == 0 and s.versions[0].deliverable
    sh = wb.call("show", {"version": 0})
    assert not sh.is_error and sh.version == 0
    assert sh.images and Path(sh.images[0]).exists() and sh.images[0] == s.versions[0].png
    assert sh.images[0].endswith(".png") and Path(sh.images[0]).parent == Path(s.versions[0].sch).parent
    assert T.EVIDENCE in sh.text and "A picture is not a check" in sh.text
    assert "name-bound exact" in sh.text and "isomorphism exact" in sh.text
    fs = sh.data["findings"]
    for k, f in enumerate(fs, 1):
        assert f"f{k} [" in sh.text and f["id"] == f"f{k}" and len(f["box"]) == 4
    st = wb.call("status")
    assert "v0 'rules'" in st.text and "would be delivered now: v0" in st.text and "1/3 drawing actions" in st.text
    log = [json.loads(x) for x in (s.out / "tools.jsonl").read_text().splitlines()]
    assert [r["tool"] for r in log] == ["draw_plan", "show", "status"]
    assert log[0]["args"] == {"plan": {}, "tag": "rules"} and log[0]["version"] == 0 and log[0]["action"] is True
    assert all({"time", "result", "s", "budget"} <= set(r) for r in log)
    prov = [json.loads(x) for x in (s.out / "provenance.jsonl").read_text().splitlines()]
    assert prov[0]["version"] == 0 and prov[0]["tool"] == "draw_plan"


def test_budget_enforcement(deck, tmp_path):
    s = _session(tmp_path)
    wb = T.Workbench(s, T.Budget(max_actions=1, max_calls=5), prior=NoPrior())
    bad = wb.call("draw_plan", {"plan": {"rows": {"M9": 0}}})       # invalid: no drawing action used
    assert bad.is_error and "unknown device 'M9'" in bad.text and wb.actions == 0
    assert not wb.call("draw_plan", {"plan": {}}).is_error and wb.actions == 1
    o = wb.call("draw_plan", {"plan": {"label_nets": ["Vb1"]}})
    assert o.is_error and "drawing budget spent" in o.text and len(s.versions) == 1
    wb.call("status")
    wb.call("status")                                                 # call 5
    o = wb.call("house_rules")                                       # call 6 > max_calls
    assert o.is_error and "tool-call budget spent" in o.text
    assert not wb.call("show").is_error                              # show / finalize stay available
    assert not wb.call("finalize").is_error and s.final is not None
    log = [json.loads(x) for x in (s.out / "tools.jsonl").read_text().splitlines()]
    assert len(log) == 8 and sum(r["action"] for r in log) == 1


def test_finalize_refuses_non_deliverable(deck, tmp_path):
    s = _session(tmp_path)
    wb = T.Workbench(s, T.Budget(), prior=NoPrior())
    wb.call("draw_plan", {"plan": {}})
    dr = s.drawing(0)
    del dr.devices["XM1"]                                             # a drawing missing a device
    bad = s.from_drawing(dr, tag="broken", parent=0)
    assert not bad.deliverable
    o = wb.call("finalize", {"version": bad.idx})
    assert o.is_error and "not deliverable" in o.text and s.final is None and not (s.out / "final").exists()
    sh = wb.call("show", {"version": bad.idx})                       # a non-deliverable version is a normal result
    assert not sh.is_error and "NOT deliverable" in sh.text and "name-bound" in sh.text
    o = wb.call("finalize", {})                                       # selection picks the deliverable one
    assert not o.is_error and o.version == 0 and s.final.idx == 0
    assert (s.out / "final" / "design.sch").read_bytes() == Path(s.versions[0].sch).read_bytes()
    rec = json.loads((s.out / "final" / "record.json").read_text())
    assert rec["finalized_by"] == "llm" and len(rec["scores"]) == 2
    sel = [json.loads(x) for x in (s.out / "selection.jsonl").read_text().splitlines()]
    assert sel[-1]["selected"] == 0 and sel[-1]["scores"][1]["score"] is None
    o = wb.call("draw_plan", {"plan": {}})
    assert o.is_error and "finalized" in o.text


def test_apply_ops_and_edit_tcl_go_through_the_ops_module(deck, tmp_path, fakes):
    s = _session(tmp_path)
    wb = T.Workbench(s, T.Budget(max_actions=4), prior=NoPrior())
    wb.call("draw_plan", {"plan": {}})
    o = wb.call("apply_ops", {"base": 0, "ops": [{"op": "teleport"}, {"op": "label_net", "nett": "Vb1"}]})
    assert o.is_error and "unknown operation 'teleport'" in o.text and "unknown key 'nett'" in o.text
    assert wb.actions == 1 and len(s.versions) == 1                  # refused before anything ran
    o = wb.call("apply_ops", {"base": 0, "ops": [{"op": "flip", "dev": "XM1"}]})
    assert o.is_error and "refused" in o.text and "no new version" in o.text and wb.actions == 2
    o = wb.call("apply_ops", {"base": 0, "ops": [{"op": "label_net", "net": "Vb2", "reason": "bias"}]})
    assert not o.is_error and o.version == 1 and "applied" in o.text and s.versions[1].plan["label_nets"] == ["Vb2"]
    o = wb.call("edit_tcl", {"base": 1, "script": "n2s_move XM1 10 0"})
    assert not o.is_error and o.version == 2 and s.versions[2].source == "tcl"
    prov = [json.loads(x) for x in (s.out / "provenance.jsonl").read_text().splitlines()]
    assert [p["tool"] for p in prov] == ["draw_plan", "apply_ops", "edit_tcl"]
    assert prov[1]["ops"] == [{"op": "label_net", "net": "Vb2"}] and prov[1]["reasons"] == ["bias"]
    assert prov[2]["ops"] == [{"op": "tcl", "script": "n2s_move XM1 10 0"}] and prov[2]["base"] == 1
    dec = L.record_decisions(s, 2)
    assert [d["source"] for d in dec if d["kind"] == "label"] == ["op"]
    assert [d["kind"] for d in dec if d["source"] == "op"] == ["label", "edit"]


def test_job_reopen_restores_versions_and_counts(deck, tmp_path):
    s = _session(tmp_path)
    wb = T.Workbench(s, T.Budget(max_actions=2), prior=NoPrior())
    wb.call("draw_plan", {"plan": {}})
    s2 = T.open_job(tmp_path / "job")
    assert [v.sha for v in s2.versions] == [v.sha for v in s.versions] and s2.versions[0].deliverable
    wb2 = T.Workbench(s2, T.Budget(max_actions=2), prior=NoPrior())
    assert wb2.actions == 1 and wb2.calls == 1
    o = wb2.call("draw_plan", {"plan": {"label_nets": ["Vb1"], "wire_nets": ["n1"], "pairs": [["XM1", "XM2"]]}})
    assert not o.is_error and s2.versions[1].plan["pairs"] == [["XM1", "XM2"]]
    assert json.loads((tmp_path / "job" / "plans" / "v1.json").read_text())["wire_nets"] == ["n1"]
    assert wb2.call("draw_plan", {"plan": {}}).is_error              # budget carried over
    other = tmp_path / "other.sp"
    other.write_text(DECK.replace("l=0.15 w=1", "l=0.3 w=2"))
    with pytest.raises(ValueError, match="another deck"):
        T.open_job(tmp_path / "job", other)


def test_cli_in_process(deck, tmp_path, capsys):
    from n2s.studio.cli import main

    out = tmp_path / "cli"
    assert main(["start", "--deck", str(deck), "--out", str(out), "--budget", "2"]) == 0
    assert main(["draw_plan", "--out", str(out), "--plan", "{}"]) == 0
    assert "DELIVERABLE" in capsys.readouterr().out
    assert main(["draw_plan", "--out", str(out), "--plan", '{"label_nets": ["VB1"]}']) == 2
    assert "did you mean 'Vb1'" in capsys.readouterr().out
    assert main(["status", "--out", str(out), "--json"]) == 0
    st = json.loads(capsys.readouterr().out)
    assert st["data"]["actions"] == 1 and st["data"]["budget"]["max_actions"] == 2
    assert main(["finalize", "--out", str(out), "--version", "0"]) == 0
    assert "delivered v0" in capsys.readouterr().out and (out / "final" / "design.sch").exists()
    assert main(["tools", "--json"]) == 0
    assert [d["name"] for d in json.loads(capsys.readouterr().out)] == list(EXPECTED_TOOLS)


# ============================================================================================== prompts
def test_skill_md_equals_prompts_text():
    text = P.SKILL_PATH.read_text(encoding="utf-8")
    assert text == P.skill_text(), "SKILL.md is stale: python -m n2s.studio skill --write"
    assert P.ENGINEER_SYSTEM.rstrip() in text
    for tool in EXPECTED_TOOLS:
        assert f"- `{tool}`:" in text
    s = P.ENGINEER_SYSTEM
    order = [s.index(x) for x in ("(brief)", "(house_rules)", "(propose)", "Edit the plan", "(draw_plan)",
                                  "(show)", "(apply_ops)", "Verify", "(finalize)")]
    assert order == sorted(order)
    assert "Only deliverable versions count" in s and "Budget" in s and "xschem" in s
    sysp = P.engineer_system(T.Budget(4, 30), rules="RULE X")
    assert "4 drawing actions and 30 tool calls" in sysp and sysp.endswith("RULE X\n")


# ============================================================================================== drivers
def _agent_script(plan, edits):
    draw = {"plan": plan} if plan is not None else {"from": "proposal"}
    return [{"tool_calls": [{"name": "brief"}, {"name": "house_rules"}]},
            {"tool_calls": [{"name": "propose"}]},
            {"tool_calls": [{"name": "draw_plan", "input": draw}]},
            {"tool_calls": [{"name": "show", "input": {"version": 0}}]},
            {"tool_calls": [{"name": "apply_ops", "input": {"base": 0, "ops": edits}}]},
            {"tool_calls": [{"name": "finalize", "input": {}}]},
            "done"]


def test_parity_fixed_llm_plan_and_api_agent(deck, tmp_path, fakes):
    s1 = _session(tmp_path, "fixed")
    c1 = ScriptedClient([json.dumps({"edits": EDITS, "notes": "cascode amplifier"})])
    r1 = D.run_fixed(s1, c1, "llm_plan", T.Budget(), prior=NoPrior())
    s2 = _session(tmp_path, "agent")
    c2 = ScriptedClient(_agent_script(None, EDITS))                   # the agent draws the proposal by reference
    r2 = D.run_agent_api(s2, c2, T.Budget(), prior=NoPrior())
    assert [v.sha for v in s1.versions] == [v.sha for v in s2.versions] and len(s1.versions) == 2
    assert s2.versions[0].plan == s1.versions[0].plan == PROPOSAL
    prov2 = [json.loads(x) for x in (s2.out / "provenance.jsonl").read_text().splitlines()]
    assert prov2[0]["from"] == "proposal" and prov2[1]["base"] == 0 and prov2[1]["ops"] == [{"op": "label_net",
                                                                                              "net": "Vb1"}]
    assert s1.versions[0].sha != s1.versions[1].sha                   # the edit changed the drawing
    assert r1["sha"] == r2["sha"] and r1["selected"] == r2["selected"] and r1["sha"] is not None
    assert r2["finalized_by"] == "agent" and r1["n_model_calls"] == 1 and not r1["fallbacks"]
    assert s1.versions[1].plan["label_nets"] == ["Vb1"]
    # the fixed driver's request carries the proposal and the operation catalogue (round 8: no analysis brief, as the
    # draft arms; the agent keeps the brief tool); the agent got the tools
    req = c1.calls[0]
    assert "BRIEF: cascode" not in req.messages[0].text and "# Analysis brief" not in req.messages[0].text
    assert '"XM3"' in req.messages[0].text
    assert "label_net(" in req.messages[0].text and "RULES: PMOS above NMOS" in req.system
    assert [t.name for t in c2.calls[0].tools] == list(EXPECTED_TOOLS)
    # every call of both drivers went through the logged registry
    for s in (s1, s2):
        tools = [json.loads(x)["tool"] for x in (s.out / "tools.jsonl").read_text().splitlines()]
        assert "draw_plan" in tools and "apply_ops" in tools and tools[-1] == "finalize"
    # ledger: proposal decisions -> prior, the edit -> op (actor llm)
    dec = L.record_decisions(s1, r1["selected"])
    lab = [d for d in dec if d["kind"] == "label"]
    rel = [d for d in dec if d["kind"] == "relation"]
    if r1["selected"] == 1:
        assert lab and lab[0]["source"] == "op" and lab[0]["actor"] == "llm" and lab[0]["subject"] == "Vb1"
    assert rel and all(d["source"] == "prior" for d in rel)
    assert {d["subject"] for d in rel} == {"XM2|XM3|y", "XM1|XM2|y", "XM1|XM2|x"}


def test_fixed_driver_invalid_json_retries_once_then_falls_back(deck, tmp_path, fakes):
    s = _session(tmp_path)
    c = ScriptedClient(["I would move XM3 a bit.", json.dumps({"edits": [{"op": "teleport", "dev": "XM3"}]})])
    r = D.run_fixed(s, c, "llm_plan", T.Budget(), prior=NoPrior())
    assert len(c.calls) == 2 and len(s.versions) == 1 and r["selected"] == 0
    assert r["fallbacks"] and r["fallbacks"][0]["step"] == "plan_edits" and r["fallbacks"][0]["used"] == "proposal"
    retry = c.calls[1].messages[-1].text
    assert "could not be used" in retry and "no JSON object" in retry
    assert r["model_calls"][1]["problems"] and "unknown operation 'teleport'" in r["model_calls"][1]["problems"][0]


def test_fixed_driver_strict_keys_and_retry_success(deck, tmp_path, fakes):
    s = _session(tmp_path)
    c = ScriptedClient([json.dumps({"edits": EDITS, "plan": {}}), json.dumps({"edits": EDITS})])
    r = D.run_fixed(s, c, "llm_plan", T.Budget(), prior=NoPrior())
    assert len(c.calls) == 2 and not r["fallbacks"] and len(s.versions) == 2
    assert "unknown key 'plan'" in r["model_calls"][0]["problems"][0]


def test_llm_loop_looks_at_the_picture_and_stops(deck, tmp_path, fakes):
    s = _session(tmp_path)
    replies = [json.dumps({"edits": []}),
               json.dumps({"ops": [{"op": "relate", "a": "XM3", "rel": "above", "b": "XM1"}], "done": False}),
               json.dumps({"ops": [{"op": "label_net", "net": "Vb2"}], "done": True, "notes": "last fix"}),
               json.dumps({"ops": [], "done": True})]                  # never asked: the review stopped
    c = ScriptedClient(replies)
    r = D.run_fixed(s, c, "llm_loop", T.Budget(), prior=NoPrior(), rounds=3)
    assert len(c.calls) == 3 and len(s.versions) == 3 and len(r["rounds"]) == 2
    assert [x["version"] for x in r["rounds"]] == [1, 2] and r["rounds"][1]["done"] is True
    assert s.versions[2].plan["label_nets"] == ["Vb2"] and s.versions[2].parent == 1    # the last fix was applied
    look = c.calls[1].messages[0]
    assert look.parts and look.parts[0][0] == "text" and look.parts[1] == ("image", s.versions[0].png)
    assert "Review round 1 of 3" in look.text and T.EVIDENCE in look.text
    assert "ops are applied in every case" in look.text


def test_rules_prior_and_bon_arms_need_no_model(deck, tmp_path, fakes):
    r = D.run_fixed(_session(tmp_path, "rules"), None, "rules", T.Budget())
    assert r["deliverable"] and r["versions"][0]["tag"] == "rules" and not r["model_calls"]
    s = _session(tmp_path, "bon")
    r = D.run_fixed(s, None, "prior_bon3", T.Budget(), prior=NoPrior())
    c = r["candidates"]
    assert len(c) == 3 and [x["seed"] for x in c] == [0, 1, 2] and r["deliverable"]
    assert r["n_distinct"] == len({v.sha for v in s.versions}) and r["n_versions"] == 3
    assert [x["sha"] for x in c] == [v.sha for v in s.versions] and c[0]["jitter"] == 0
    if c[1]["duplicate_of"] == 0:             # the seed did not change the drawing: the next candidate is jittered
        assert c[2]["jitter"] == 2 and s.versions[2].tag == "prior_s2_j2" and s.versions[2].plan != PROPOSAL
        assert any("jittered" in n for n in r["notes"])
    else:
        assert c[2]["jitter"] == 0 and [v.tag for v in s.versions] == ["prior_s0", "prior_s1", "prior_s2"]
    with pytest.raises(ValueError, match="evaluation-only"):
        D.run_fixed(s, None, "oracle", T.Budget())
    with pytest.raises(ValueError, match="needs a model"):
        D.run_fixed(s, None, "llm_plan", T.Budget())


def test_random_edits_are_valid_deterministic_and_matched(deck, tmp_path, fakes):
    s = _session(tmp_path)
    a = D.random_edit_ops(s, 3, seed=7)
    b = D.random_edit_ops(s, 3, seed=7)
    assert a == b and len(a) == 3
    devs, nets = {"XM1", "XM2", "XM3"}, set(s.circuit.nets())
    wb = T.Workbench(s, T.Budget(), prior=NoPrior())
    assert wb.op_problems(a, ("plan",)) == []
    for o in a:
        assert {v for k, v in o.items() if k in ("a", "b")} <= devs and o.get("net", "Vin") in nets
    r = D.run_fixed(s, None, "random_edits", T.Budget(), prior=NoPrior(), n_edits=2, seed=7)
    assert r["n_edits"] == 2 and r["edits"] == D.random_edit_ops(s, 2, seed=7)
    prov = [json.loads(x) for x in (s.out / "provenance.jsonl").read_text().splitlines()]
    assert prov[-1]["actor"] == "random" and prov[-1]["tool"] == "apply_ops"


def test_selection_score_and_record(deck, tmp_path):
    s = _session(tmp_path)
    wb = T.Workbench(s, T.Budget(), prior=NoPrior())
    wb.call("draw_plan", {"plan": {}})
    wb.call("draw_plan", {"plan": {"label_nets": ["Vb1", "Vb2"]}})
    sc = D.score_versions(s, conventions=CONV)
    assert all(r["deliverable"] and r["score"] is not None for r in sc)
    for r, v in zip(sc, s.versions):
        f = v.checks["findings"]
        assert r["parts"]["drawcheck"] == -(10 * f["errors"] + f["warnings"] + 0.1 * f["info"])
        assert r["parts"]["compactness"] <= 0 and r["parts"]["prior_ll"] is None
        assert set(r["compactness"]) == {"util", "z_util", "strip", "z_strip", "scale"}
    best = D.select_version(s, conventions=CONV)
    assert best.idx == max(sc, key=lambda r: (r["score"], -r["version"]))["version"]
    assert D.compactness_term({"util": 0.37}, None) is None
    assert D.compactness_term({"util": 0.37, "nn_med": 6.5, "strip": 1.4}, CONV) is None    # no extent: no term
    line = json.loads((s.out / "selection.jsonl").read_text().splitlines()[-1])
    assert line["selected"] == best.idx and len(line["scores"]) == 2


CONV = {"distributions": {"util": {"p25": 0.3, "p50": 0.37, "p75": 0.4},
                          "nn_med_grid": {"p25": 6, "p50": 6.5, "p75": 7.5},
                          "strip": {"p25": 1.2, "p50": 1.4, "p75": 1.9}}}


def test_compactness_is_scale_normalised():
    # an engine-scale drawing (pitch 14 grid) and the same arrangement at the official scale (6.5 grid) score the same
    eng = {"n": 6, "pitch": 60.0, "nn_med": 14.0, "dx": 560.0, "dy": 280.0}
    off = {"n": 6, "pitch": 60.0, "nn_med": 6.5, "dx": 260.0, "dy": 130.0}
    d1, d2 = {}, {}
    t1, t2 = D.compactness_term(eng, CONV, d1), D.compactness_term(off, CONV, d2)
    assert t1 == pytest.approx(t2) and d1["util"] == pytest.approx(d2["util"], abs=1e-3)
    assert d1["scale"] == pytest.approx(6.5 / 14, abs=1e-3) and d2["scale"] == 1.0
    assert d1["z_util"] < D.Z_CAP and d1["z_strip"] < D.Z_CAP                  # not pinned at the cap
    row = {"n": 6, "pitch": 60.0, "nn_med": 14.0, "dx": 700.0, "dy": 0.0}       # one long row: worse
    assert D.compactness_term(row, CONV) < t1
    nc = D.normalised_compactness(eng, CONV)
    W, H = 560 * 6.5 / 14 + 80, 280 * 6.5 / 14 + 80
    assert nc["util"] == pytest.approx(6 * 3600 / (W * H)) and nc["strip"] == pytest.approx(W / H)
    assert D.normalised_compactness(eng, {"distributions": {}}) is None


def test_jitter_plan_is_deterministic_and_keeps_the_names():
    plan = {"relations": [["A", "left_of", "B", 10], ["B", "above", "C", 4], ["A", "same_row", "C", 2],
                          ["C", "left_of", "D"]], "label_nets": ["x"]}
    a, b = D.jitter_plan(plan, "k1"), D.jitter_plan(plan, "k1")
    assert a == b and a != plan and a["label_nets"] == ["x"] and plan["relations"][0] == ["A", "left_of", "B", 10]
    assert ["C", "left_of", "D"] in a["relations"]                              # unweighted relations are kept
    assert all(isinstance(r[3], int) and r[3] >= 1 for r in a["relations"] if len(r) > 3)
    assert {tuple(r[:3]) for r in a["relations"]} <= {tuple(r[:3]) for r in plan["relations"]}
    assert D.jitter_plan({}, "k") == {}


def test_memo_prior_shares_one_prediction_per_circuit(tmp_path):
    class Counting:
        n = 0

        def predict_pairs(self, c, st=None):
            Counting.n += 1
            return [("A", "B", [1.0, 0.0, 0.0], [0.0, 1.0, 0.0])]

    m = T.memo_prior(Counting())
    assert isinstance(m, T.MemoPrior) and T.memo_prior(m) is m and T.memo_prior(NoPrior()).__class__ is NoPrior
    c1 = types.SimpleNamespace(name="x", devices=[types.SimpleNamespace(name="A", kind="nmos", pins={"d": "n1"})])
    c2 = types.SimpleNamespace(name="x", devices=[types.SimpleNamespace(name="A", kind="nmos", pins={"d": "n1"})])
    c3 = types.SimpleNamespace(name="x", devices=[types.SimpleNamespace(name="A", kind="nmos", pins={"d": "n2"})])
    assert m.predict_pairs(c1, 1) == m.predict_pairs(c2, 2) and Counting.n == 1     # same content: one prediction
    m.predict_pairs(c3, 1)
    assert Counting.n == 2
    wb = T.Workbench(FakeSession(tmp_path / "f"), T.Budget(), prior=m)
    assert wb.prior is m and wb.loaded_prior() is m


def test_claude_code_command_is_built_not_run(deck, tmp_path, monkeypatch):
    from n2s.model.providers import ClaudeCodeClient

    def boom(*a, **k):
        raise AssertionError("no process may be started in tests")

    monkeypatch.setattr(ClaudeCodeClient, "_run", boom)
    cc = ClaudeCodeClient(cli="claude", max_turns=40)
    out = tmp_path / "cc"
    rec = D.run_agent_claude_code(deck, out, T.Budget(5, 40), client=cc, dry_run=True)
    cmd = rec["cmd"]
    assert cmd[:2] == ["claude", "-p"] and "--strict-mcp-config" in cmd and "--no-session-persistence" in cmd
    assert cmd[cmd.index("--mcp-config") + 1] == str((out / "mcp_config.json").resolve())
    assert cmd[cmd.index("--allowedTools") + 1] == "mcp__n2s__*" and cmd[cmd.index("--tools") + 1] == "Read"
    assert "Only deliverable versions count" in cmd[cmd.index("--system-prompt") + 1]
    cfg = json.loads((out / "mcp_config.json").read_text())
    srv = cfg["mcpServers"]["n2s"]
    assert srv["args"][:2] == ["-m", "n2s.studio.mcp_server"] and srv["args"][srv["args"].index("--budget") + 1] == "5"
    assert srv["args"][srv["args"].index("--deck") + 1] == str(deck.resolve())
    assert "mcp__n2s__" in rec["prompt"] and "XM2 Vout Vb1 n1" in rec["prompt"]
    with pytest.raises(TypeError, match="not a Claude Code profile"):
        D.claude_code_command(deck, out, client=ScriptedClient())


def test_repo_mcp_json_registers_the_server():
    cfg = json.loads((ROOT / ".mcp.json").read_text())
    srv = cfg["mcpServers"]["n2s"]
    assert "n2s.studio.mcp_server" in srv["args"] and "--deck" in srv["args"] and "--out" in srv["args"]


# ============================================================================================== MCP server
def _rpc(proc, msg):
    proc.stdin.write(json.dumps(msg) + "\n")
    proc.stdin.flush()
    if "id" not in msg:
        return None
    line = proc.stdout.readline()
    assert line, proc.stderr.read()
    return json.loads(line)


def test_mcp_initialize_list_call_round_trip_over_pipes(deck, tmp_path):
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
    proc = subprocess.Popen([sys.executable, "-m", "n2s.studio.mcp_server", "--deck", str(deck), "--out",
                             str(tmp_path / "mcp"), "--budget", "2"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, env=env, cwd=str(tmp_path))
    try:
        r = _rpc(proc, {"jsonrpc": "2.0", "id": 1, "method": "initialize",
                        "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                                   "clientInfo": {"name": "test", "version": "0"}}})
        assert r["id"] == 1 and r["result"]["protocolVersion"] == "2025-06-18"
        assert r["result"]["capabilities"]["tools"] == {"listChanged": False} and r["result"]["serverInfo"]["name"] == "n2s"
        assert _rpc(proc, {"jsonrpc": "2.0", "method": "notifications/initialized"}) is None
        r = _rpc(proc, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        tools = r["result"]["tools"]
        assert [t["name"] for t in tools] == list(EXPECTED_TOOLS)
        assert all(t["inputSchema"]["additionalProperties"] is False and "annotations" in t for t in tools)
        r = _rpc(proc, {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                        "params": {"name": "draw_plan", "arguments": {"plan": {}}}})
        res = r["result"]
        assert res["isError"] is False and res["content"][0]["type"] == "text"
        assert "DELIVERABLE" in res["content"][0]["text"] and "A picture is not a check" in res["content"][0]["text"]
        img = [c for c in res["content"] if c["type"] == "image"]
        assert img and img[0]["mimeType"] == "image/png"
        import base64

        assert base64.b64decode(img[0]["data"])[:8] == b"\x89PNG\r\n\x1a\n"
        r = _rpc(proc, {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                        "params": {"name": "draw_plan", "arguments": {"plan": {"rows": {"M7": 1}}}}})
        assert r["result"]["isError"] is True and r["result"]["content"][0]["text"].startswith("ERROR:")
        r = _rpc(proc, {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "teleport"}})
        assert r["error"]["code"] == -32602
        r = _rpc(proc, {"jsonrpc": "2.0", "id": 6, "method": "nonsense/method"})
        assert r["error"]["code"] == -32601
        r = _rpc(proc, {"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": "status"}})
        assert "1/2 drawing actions" in r["result"]["content"][0]["text"]
        r = _rpc(proc, {"jsonrpc": "2.0", "id": 8, "method": "initialize", "params": {"protocolVersion": "2099-01-01"}})
        assert r["result"]["protocolVersion"] in ("2025-11-25", "2025-06-18")
        proc.stdin.write("{not json\n")
        proc.stdin.flush()
        assert json.loads(proc.stdout.readline())["error"]["code"] == -32700
        r = _rpc(proc, {"jsonrpc": "2.0", "id": 9, "method": "ping"})
        assert r == {"jsonrpc": "2.0", "id": 9, "result": {}}
        proc.stdin.close()
        assert proc.wait(timeout=30) == 0
        assert proc.stdout.read() == ""                               # nothing but responses on stdout
    finally:
        if proc.poll() is None:
            proc.kill()
    log = [json.loads(x) for x in (tmp_path / "mcp" / "tools.jsonl").read_text().splitlines()]
    assert [x["tool"] for x in log] == ["draw_plan", "draw_plan", "status"]


def test_mcp_handle_in_process_without_a_job():
    from n2s.studio.mcp_server import StudioServer, handle

    srv = StudioServer(None, None)
    r = handle(srv, {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    assert len(r["result"]["tools"]) == 10                            # the list needs no job
    r = handle(srv, {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "status"}})
    assert r["result"]["isError"] and "could not be opened" in r["result"]["content"][0]["text"]
    assert handle(srv, {"jsonrpc": "2.0", "method": "notifications/cancelled"}) is None
    assert handle(srv, {"id": 3, "method": "ping"})["error"]["code"] == -32600


# ============================================================================================== ledger
def _mos(name, kind, x, y, gate="L"):
    gx = x - 20 if gate == "L" else x + 20
    pins = {"d": DPin("d", x, y - 30), "g": DPin("g", gx, y), "s": DPin("s", x, y + 30)}
    if kind == "pmos":
        pins["d"], pins["s"] = DPin("d", x, y + 30), DPin("s", x, y - 30)
    return DDevice(name, kind, x, y, pins=pins)


def _drawing(pos: dict, gates: dict, ports: dict) -> Drawing:
    d = Drawing("syn")
    for n, (x, y) in pos.items():
        d.devices[n] = _mos(n, "pmos" if n.startswith("P") else "nmos", x, y, gates.get(n, "L"))
    for net, (x, y) in ports.items():
        d.labels.append(DLabel(net, x, y, "port", net, "in"))
    return d


def test_ledger_two_by_two_on_a_synthetic_case(monkeypatch):
    monkeypatch.setitem(sys.modules, "n2s.studio.ops", None)        # no ops.adherence: the ledger's own predicate
    delivered = _drawing({"P1": (0, 0), "N1": (0, 100), "N2": (100, 100)}, {"N2": "R"}, {"in": (-150, 100)})
    reference = _drawing({"P1": (0, 0), "N1": (100, 100), "N2": (0, 100)}, {"N2": "L"}, {"in": (250, 100)})
    dec = [
        {"source": "prior", "kind": "relation", "subject": "N1|P1|y", "value": "below"},     # honoured, correct
        {"source": "llm", "kind": "relation", "subject": "N1|N2|x", "value": "right_of"},    # not honoured, correct
        {"source": "llm", "kind": "orient", "subject": "N2", "value": {"gate": "R"}},         # honoured, wrong
        {"source": "op", "kind": "port_side", "subject": "in", "value": "R"},                 # not honoured, wrong?
        {"source": "op", "kind": "relation", "subject": "N1|N2|y", "value": "same_row"},     # honoured, correct
        {"source": "llm", "kind": "edit", "subject": "N1", "value": {"op": "flip", "dev": "N1"}},   # unchecked
        {"source": "llm", "kind": "relation", "subject": "N1|X9|x", "value": "left_of",
         "prior_value": "right_of"},                                                        # unknown device
    ]
    res = L.evaluate_ledger(dec, delivered, reference)
    rows = res["decisions"]
    assert [(r["honoured"], r["correct"]) for r in rows[:5]] == [(True, True), (False, True), (True, False),
                                                                  (False, True), (True, True)]
    assert rows[3]["remedy"] == "engine_or_selection_gap" and rows[2]["remedy"] == "understanding_gap"
    assert rows[5]["honoured"] is None and "cell" not in rows[5]
    t = res["by_source"]
    assert t["prior"] == {"honoured_correct": 1, "unhonoured_correct": 0, "honoured_wrong": 0, "unhonoured_wrong": 0,
                          "unchecked": 0, "n": 1, "honoured_rate": 1.0, "correct_rate": 1.0, "not_selected": 0,
                          "not_selected_correct": 0}
    assert (t["llm"]["honoured_correct"], t["llm"]["unhonoured_correct"], t["llm"]["honoured_wrong"],
            t["llm"]["unchecked"], t["llm"]["n"]) == (0, 1, 1, 2, 4)
    assert (t["op"]["honoured_correct"], t["op"]["unhonoured_correct"], t["op"]["n"]) == (1, 1, 2)
    # the 'wrong and not honoured' cell and the override comparison
    dec2 = [{"source": "llm", "kind": "orient", "subject": "N1", "value": {"gate": "R"}, "prior_value": {"gate": "L"}}]
    r2 = L.evaluate_ledger(dec2, delivered, reference)
    assert r2["decisions"][0]["cell"] == "unhonoured_wrong" and r2["decisions"][0]["prior_correct"] is True
    assert r2["overrides"] == {"n": 1, "better": 0, "worse": 1, "both_correct": 0, "both_wrong": 0}
    # baselines: does another drawing satisfy the same decision?
    r3 = L.evaluate_ledger(dec[:1], delivered, reference, baselines={"rules": reference})
    assert r3["decisions"][0]["baseline_honoured"] == {"rules": True}


def test_ledger_uses_ops_adherence_when_available(monkeypatch):
    m = types.ModuleType("n2s.studio.ops")
    seen = []

    def adherence(plan, drawing):
        seen.append(plan)
        return [{"decision": plan, "honoured": drawing.name == "delivered", "detail": ""}]

    m.adherence = adherence
    monkeypatch.setitem(sys.modules, "n2s.studio.ops", m)
    a = _drawing({"P1": (0, 0), "N1": (0, 100)}, {}, {})
    a.name = "delivered"
    b = _drawing({"P1": (0, 0), "N1": (0, 100)}, {}, {})
    res = L.evaluate_ledger([{"source": "llm", "kind": "relation", "subject": "N1|P1|y", "value": "below"}], a, b)
    r = res["decisions"][0]
    assert (r["honoured"], r["correct"], r["checker"]) == (True, False, "ops.adherence")
    assert seen[0] == {"relations": [["N1", "below", "P1"]]}


def test_plan_decisions_normalise_relations():
    d = L.plan_decisions({"relations": [["B", "left_of", "A", 3], ["A", "above", "B"]], "label_nets": ["x"],
                          "orient": {"A": {"gate": "R", "flip_v": True}}, "port_side": {"x": "L"}})
    assert d[("relation", "A|B|x")] == "right_of" and d[("relation", "A|B|y")] == "above"
    assert d[("label", "x")] is True and d[("orient", "A")] == {"gate": "R", "flip_v": True}


# ============================================================================================== fake session (no staging)
class FakeSession:
    """Versions without the gate: for provenance and ledger tests that need no drawing."""

    def __init__(self, out, devs=(("XM6", "pmos"), ("XM8", "pmos"), ("XM1", "nmos")), nets=("Q", "Qb", "n1")):
        from n2s.studio.session import Version

        self._V = Version
        self.out = Path(out)
        self.out.mkdir(parents=True, exist_ok=True)
        self.name = "fake"
        self.versions, self.final = [], None
        self.circuit = types.SimpleNamespace(devices=[types.SimpleNamespace(name=n, kind=k) for n, k in devs],
                                             nets=lambda: set(nets), ports=[])

    def add(self, tag, parent, source, plan=None, ops=None):
        v = self._V(idx=len(self.versions), tag=tag, parent=parent, source=source, plan=plan, ops=list(ops or []))
        self.versions.append(v)
        return v


def _fake_ops_mixed(monkeypatch, plan_fn):
    """An ops module whose apply_ops makes a plan version (applied plan ops) and an edit version (applied editor
    ops) and reports refused / failed ops, like n2s.studio.ops.apply_ops does for a mixed call."""
    m = types.ModuleType("n2s.studio.ops")
    m.OPS = {}

    def apply_ops(session, base, ops):
        res, plan_ops, edit_ops = [], [], []
        for o in ops:
            status = o.pop("_status", "applied")
            res.append({"op": o, "status": status, "reason": "" if status == "applied" else "no", "blame": []})
            if status == "applied":
                (edit_ops if o["op"] in ("flip", "swap", "move") else plan_ops).append(o)
        v = session.versions[base]
        if plan_ops:
            v = session.add("plan", base, "engine", plan_fn(session.versions[base].plan, plan_ops), plan_ops)
        if edit_ops:
            v = session.add("edit", v.idx, "tcl", v.plan, edit_ops)
        return v, res

    m.apply_ops = apply_ops
    monkeypatch.setitem(sys.modules, "n2s.studio.ops", m)
    return m


def test_provenance_records_each_versions_own_applied_ops(tmp_path, monkeypatch):
    _fake_ops_mixed(monkeypatch, lambda plan, ops: {**plan, "label_nets": [o["net"] for o in ops]})
    s = FakeSession(tmp_path / "f")
    wb = T.Workbench(s, T.Budget(), prior=NoPrior(), actor="prior")
    wb._record(s.add("prior", None, "engine", {"label_nets": []}), "draw_plan")
    wb.actor = "llm"
    ops = [{"op": "label_net", "net": "Q", "reason": "long net"}, {"op": "flip", "dev": "XM1", "reason": "gate in"},
           {"op": "orient", "dev": "XM9", "_status": "refused"}, {"op": "swap", "a": "XM1", "b": "XM6",
                                                                  "_status": "failed"}]
    v, res = wb.apply_ops(0, ops)
    assert v.idx == 2 and [r["status"] for r in res] == ["applied", "applied", "refused", "failed"]
    prov = [json.loads(x) for x in (s.out / "provenance.jsonl").read_text().splitlines()]
    assert [(p["version"], p["base"], p["call_base"]) for p in prov[1:]] == [(1, 0, 0), (2, 1, 0)]
    assert prov[1]["ops"] == [{"op": "label_net", "net": "Q"}] and prov[1]["reasons"] == ["long net"]
    assert prov[2]["ops"] == [{"op": "flip", "dev": "XM1"}] and prov[2]["reasons"] == ["gate in"]
    assert [r["status"] for r in prov[2]["results"]] == ["applied"] and len(prov[2]["call_results"]) == 4
    dec = L.record_decisions(s, 2)
    assert [(d["kind"], d["subject"]) for d in dec if d["source"] == "op"] == [("label", "Q"), ("edit", "XM1")]
    assert [d["reason"] for d in dec if d["source"] == "op"] == ["long net", "gate in"]
    assert all(d["in_final"] for d in dec)


def test_ledger_traces_wire_nets_pairs_and_unselected_versions(tmp_path, monkeypatch):
    def plan_fn(plan, ops):
        p = copy.deepcopy(plan)
        for o in ops:
            if o["op"] == "wire_net":
                p["label_nets"] = [n for n in p["label_nets"] if n != o["net"]]
                p.setdefault("wire_nets", []).append(o["net"])
            elif o["op"] == "mirror_pair":
                p.setdefault("pairs", []).append([o["a"], o["b"]])
                p["relations"].append([o["a"], "same_row", o["b"]])
        return p

    _fake_ops_mixed(monkeypatch, plan_fn)
    s = FakeSession(tmp_path / "f")
    prop = {"relations": [["XM6", "left_of", "XM8", 5]], "label_nets": ["Q", "Qb"]}
    (s.out / "proposal.json").write_text(json.dumps({"plan": prop}))
    wb = T.Workbench(s, T.Budget(), prior=NoPrior(), actor="prior")
    wb._record(s.add("prior", None, "engine", copy.deepcopy(prop)), "draw_plan")
    wb.actor = "llm"
    wb.apply_ops(0, [{"op": "mirror_pair", "a": "XM8", "b": "XM6", "reason": "PMOS mirror load"},
                     {"op": "wire_net", "net": "Q", "reason": "short output net"}])
    assert L.plan_decisions(s.versions[1].plan)[("label", "Q")] is False
    dec = {(d["kind"], d["subject"]): d for d in L.record_decisions(s, 1)}
    q = dec[("label", "Q")]
    assert (q["value"], q["source"], q["actor"], q["prior_value"], q["reason"]) == (False, "op", "llm", True,
                                                                                    "short output net")
    pair = dec[("pair", "XM6|XM8")]
    assert pair["value"] is True and pair["source"] == "op" and pair["reason"] == "PMOS mirror load"
    assert dec[("relation", "XM6|XM8|y")]["value"] == "same_row" and dec[("label", "Qb")]["source"] == "prior"
    # v0 delivered: the LLM's decisions of v1 stay in the ledger (scope all), marked not selected
    assert {(d["kind"], d["subject"]) for d in L.record_decisions(s, 0)} == \
        {("relation", "XM6|XM8|x"), ("label", "Q"), ("label", "Qb")}
    full = L.record_all_decisions(s, 0)
    extra = [d for d in full if not d["in_final"]]
    assert {(d["kind"], d["subject"], json.dumps(d["value"])) for d in extra} == \
        {("label", "Q", "false"), ("pair", "XM6|XM8", "true"), ("relation", "XM6|XM8|y", '"same_row"')}
    assert all(d["version"] == 1 and d["source"] == "op" for d in extra)
    # judged on drawings: delivered = v0's layout (XM8 right of XM6, one row, gates both left; Q wired), reference
    # = a mirrored pair with Q by labels
    monkeypatch.setitem(sys.modules, "n2s.studio.ops", None)
    delivered = _drawing({"XM6": (0, 0), "XM8": (100, 0), "XM1": (0, 200)}, {}, {})
    reference = _drawing({"XM6": (0, 0), "XM8": (100, 0), "XM1": (0, 200)}, {"XM8": "R"}, {})
    for dr, wired in ((delivered, True), (reference, False)):
        dr.devices["XM6"].pins["d"].net = dr.devices["XM1"].pins["d"].net = "Q"
        if wired:
            a, b = dr.devices["XM6"].pins["d"], dr.devices["XM1"].pins["d"]
            dr.wires.append(DWire("Q", [(a.x, a.y), (b.x, b.y)]))
        else:
            dr.labels += [DLabel("Q", p.x, p.y, "net", "Q") for p in (dr.devices["XM6"].pins["d"],
                                                                      dr.devices["XM1"].pins["d"])]
    res = L.evaluate_ledger(full, delivered, reference)
    rows = {(r["kind"], r["subject"], json.dumps(r["value"])): r for r in res["decisions"]}
    assert (rows[("pair", "XM6|XM8", "true")]["honoured"], rows[("pair", "XM6|XM8", "true")]["correct"]) == \
        (False, True)                                                    # a selection loss: the engine-or-selection cell
    assert (rows[("label", "Q", "false")]["honoured"], rows[("label", "Q", "false")]["correct"]) == (True, False)
    assert rows[("label", "Q", "false")]["prior_correct"] is True
    op = res["by_source"]["op"]
    assert op["not_selected"] == 3 and op["unhonoured_correct"] == 1 and op["not_selected_correct"] == 2


def _rows_drawing():
    return _drawing({"N1": (0, 0), "N2": (0, 100), "N3": (0, 200), "N4": (100, 200)}, {}, {})


def test_ledger_judges_row_targets_relative_to_each_other(tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, "n2s.studio.ops", None)            # the ledger's own predicate
    dr = _rows_drawing()                                                 # drawn ranks N1 0, N2 1, N3 2, N4 2
    tg = {"N1": 1, "N2": 2, "N3": 3}                                     # slots 1..3: the same order, other numbers
    decs = [{"source": "llm", "kind": "row", "subject": d, "value": v, "targets": tg} for d, v in tg.items()]
    decs.append({"source": "llm", "kind": "row", "subject": "N4", "value": 0, "targets": {"N4": 0, "N1": 1}})
    res = L.evaluate_ledger(decs, dr, dr)
    assert [r["honoured"] for r in res["decisions"]] == [True, True, True, False]
    # without targets, the row decisions of the list are judged together (as the readback judges one plan)
    bare = [{k: x for k, x in d.items() if k != "targets"} for d in decs[:3]]
    assert [r["honoured"] for r in L.evaluate_ledger(bare, dr, dr)["decisions"]] == [True, True, True]
    assert L.check_decision({"kind": "row", "subject": "N2", "value": 1}, dr) is True        # a lone target: absolute
    ops = _real("ops")
    if ops is not None and getattr(ops, "__file__", None) and hasattr(ops, "adherence"):
        monkeypatch.setitem(sys.modules, "n2s.studio.ops", ops)
        res = L.evaluate_ledger(decs, dr, dr)
        assert [r["honoured"] for r in res["decisions"]] == [True, True, True, False]
        assert all(r["checker"] == "ops.adherence" for r in res["decisions"])
        assert [a["honoured"] for a in ops.adherence({"rows": tg}, dr)] == [True, True, True]   # the readback agrees
    # a device missing from a drawing makes the decision uncheckable there, never False
    gone = _drawing({"N1": (0, 0), "N2": (0, 100)}, {}, {})
    r = L.evaluate_ledger([{"source": "llm", "kind": "relation", "subject": "N1|N9|x", "value": "left_of"}],
                          gone, gone)["decisions"][0]
    assert r["honoured"] is None and r["correct"] is None


def test_propose_keeps_long_plans_out_of_the_text_and_draw_plan_from(tmp_path, monkeypatch):
    big = {"relations": [["XM6", "left_of", "XM8", k + 1] for k in range(800)], "label_nets": ["Q"]}
    b = types.ModuleType("n2s.studio.brief")
    b.propose = lambda session, prior=None: {"plan": copy.deepcopy(big), "text": "P1 relation ... " * 2000}
    monkeypatch.setitem(sys.modules, "n2s.studio.brief", b)
    s = FakeSession(tmp_path / "f")
    wb = T.Workbench(s, T.Budget(max_actions=2), prior=NoPrior())
    o = wb.call("propose")
    assert not o.is_error and len(o.text) <= T.TEXT_CAP and "proposal_plan.json" in o.text
    assert '{"from": "proposal"}' in o.text and "[truncated; the whole proposal is in" in o.text
    assert json.loads((s.out / "proposal_plan.json").read_text()) == big == wb.plan_from("proposal")[0]
    for args, msg in (({"plan": {}, "from": "proposal"}, "exactly one"), ({}, "exactly one"),
                      ({"from": "v3"}, "no version yet"), ({"from": "best"}, 'must be "proposal"')):
        o = wb.call("draw_plan", args)
        assert o.is_error and msg in o.text, (args, o.text)
    assert wb.actions == 0 and not s.versions
    s.add("prior", None, "engine", {"label_nets": ["Q"]})
    assert wb.plan_from("v0") == ({"label_nets": ["Q"]}, 0)


# ============================================================================================== integration (real modules)
def _real(name):
    try:
        return importlib.import_module(f"n2s.studio.{name}")
    except Exception:  # noqa: BLE001 - not written yet, or broken: the test is skipped
        return None


def test_integration_with_real_ops_and_brief(deck, tmp_path):
    ops, brief = _real("ops"), _real("brief")
    if ops is None or brief is None or getattr(ops, "__file__", None) is None or \
            not all(hasattr(ops, a) for a in ("OPS", "apply_ops", "adherence")) or \
            not all(hasattr(brief, a) for a in ("brief", "propose", "house_rules", "exemplars")):
        pytest.skip("n2s.studio.ops / n2s.studio.brief not available with their interfaces yet")
    spec = ops.OPS.get("label_net")
    if spec is None:
        pytest.skip("no label_net operation")
    sch = T._spec_get(spec, "schema") or {}
    arg = next((p for p in (sch.get("required") or sch.get("properties") or []) if p != "op"), "net")
    edits = [{"op": "label_net", arg: "Vb1", "reason": "bias line"}]
    prior = T.Workbench(_session(tmp_path, "probe"), T.Budget()).prior
    s1 = _session(tmp_path, "fixed")
    r1 = D.run_fixed(s1, ScriptedClient([json.dumps({"edits": edits})]), "llm_plan", T.Budget(), prior=prior)
    plan = json.loads((s1.out / "proposal.json").read_text())["plan"]
    s2 = _session(tmp_path, "agent")
    r2 = D.run_agent_api(s2, ScriptedClient(_agent_script(T.proposal_plan({"plan": plan}), edits)), T.Budget(),
                         prior=prior)
    assert not r1["fallbacks"] and len(s1.versions) == 2 and "Vb1" in s1.versions[1].plan["label_nets"]
    assert [v.sha for v in s1.versions] == [v.sha for v in s2.versions]
    assert r1["sha"] == r2["sha"] and r1["deliverable"] and r2["finalized_by"] == "agent"
    dec = L.record_decisions(s1, r1["selected"], scope="all")
    lab = [d for d in dec if d["kind"] == "label" and d["subject"] == "Vb1"]
    assert len(lab) == 1 and lab[0]["value"] is True and lab[0]["source"] == "op" and lab[0]["reason"] == "bias line"
    assert lab[0]["in_final"] == (r1["selected"] == 1)
    res = L.evaluate_ledger(dec, s1.drawing(r1["selected"]), s1.drawing(0))
    assert set(res["by_source"]) <= {"prior", "llm", "op", "rules"}
    prov = [json.loads(x) for x in (s1.out / "provenance.jsonl").read_text().splitlines()]
    assert prov[1]["base"] == 0 and prov[1]["ops"] == [{"op": "label_net", arg: "Vb1"}]
    assert isinstance(prior, T.MemoPrior) and len(prior._memo) == 1           # one prediction for the whole test
