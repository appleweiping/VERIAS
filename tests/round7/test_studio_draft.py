"""Draft arms of the studio (round 7, LLM_DESIGN.md section 6: draft -> realise -> look -> fix): candidates A and B,
repair, selection, the look -> fix loop, the derived arms, the ablation knobs, cost accounting and the harness record
(scripts/r7/run_studio.py) that analyze7.py reads.

Deterministic, offline, no real model calls (n2s.model ScriptedClient). The scripted draft replies are xschem files
written by the project's own writer (n2s.io.xschem.write_xschem) for the dev pair ar-4369 (a resistively loaded NMOS
differential pair with a tail source); the wrong reply lacks every wire of the tail net n1. The real brief module is
used (house rules, brief, the proposal without a learned prior, dev exemplars); the operations module is replaced by a
small fake with the same interface (it is developed in parallel; only apply_ops / OPS matter here).
"""
from __future__ import annotations

import copy
import importlib.util
import json
import re
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s import fidelity as F
from n2s.drawing import Drawing
from n2s.model import ScriptedClient
from n2s.studio import drivers as D
from n2s.studio import prompts as P
from n2s.studio import tools as T
from n2s.studio.draft import plan_from_drawing, sanitize_plan
from n2s.studio.session import Session

PID = "ar-4369"                                                   # dev, simple
BENCH = ROOT / "data/external/r7_bench"
DECK = (BENCH / PID / "input.sp").read_text()
# the draft's arrangement: loads on top, the pair below them, the tail source at the bottom in the middle
DRAFT_PLAN = {"rows": {"RD1": 0, "RL": 0, "RD2": 0, "XM1": 1, "XM2": 1, "IQ": 2},
              "cols": {"RD1": 0, "XM1": 0, "RL": 1, "IQ": 1, "RD2": 2, "XM2": 2}}


class NoPrior:
    """A prior stand-in without predict_pairs: the proposal comes from the dev statistics only, selection has no
    prior log-likelihood term."""


class FakePrior:
    """A prior that predicts the draft arrangement (DRAFT_PLAN) for every device pair with p 0.8."""

    def predict_pairs(self, c, st=None):
        names = sorted(d.name for d in c.devices if d.name in DRAFT_PLAN["rows"])
        out = []
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                cls = []
                for key in ("cols", "rows"):
                    va, vb = DRAFT_PLAN[key][a], DRAFT_PLAN[key][b]
                    k = 1 if va == vb else (0 if va < vb else 2)
                    cls.append([0.8 if j == k else 0.1 for j in range(3)])
                out.append((a, b, cls[0], cls[1]))
        return out


class Metered(ScriptedClient):
    """ScriptedClient whose replies report tokens and latency, for the cost accounting."""

    def complete(self, req):
        r = super().complete(req)
        r.usage = {"input_tokens": 1000, "output_tokens": 100, "cache_read": 10, "cache_write": 5, "turns": 1}
        r.latency_s = 2.0
        return r


# ============================================================================================== fixtures
@pytest.fixture(scope="module")
def sch(tmp_path_factory):
    """(good, bad) draft files: the draft arrangement realised by the engine and written by our xschem writer; the
    bad one without the wires of net n1."""
    from n2s.engine7 import realize_plan
    from n2s.io import xschem as XS

    d = tmp_path_factory.mktemp("draft_files")
    s = Session(DECK, d / "gen", PID, render=False)
    r = realize_plan(s.circuit, DRAFT_PLAN, time_limit=5.0, seed=0, st=s.st)
    good = Path(XS.write_xschem(r.drawing, d / "good.sch", circuit=s.circuit)).read_text()
    bad = "\n".join(x for x in good.splitlines() if not re.match(r"N .*lab=n1[}\s]", x)) + "\n"
    assert bad != good
    return good, bad


def _fake_ops() -> types.ModuleType:
    m = types.ModuleType("n2s.studio.ops")
    obj = lambda props, req: {"type": "object", "properties": {"op": {"type": "string"}, **props},
                              "required": list(req), "additionalProperties": False}
    m.OPS = {
        "label_net": {"name": "label_net", "kind": "plan", "help": "draw a net as labels",
                      "schema": obj({"net": {"type": "string"}}, ["net"])},
        "relate": {"name": "relate", "kind": "plan", "help": "a relation between two devices",
                   "schema": obj({"a": {"type": "string"}, "rel": {"type": "string", "enum": list(T.REL_OPS)},
                                  "b": {"type": "string"}}, ["a", "rel", "b"])},
        "flip": {"name": "flip", "kind": "edit", "help": "mirror a device",
                 "schema": obj({"dev": {"type": "string"}}, ["dev"])},
    }

    def apply_ops(session, base, ops):
        plan = copy.deepcopy(session.versions[base].plan or {})       # as the real module: the base version's plan
        res, n = [], 0
        for o in ops:
            if o["op"] == "label_net":
                plan["label_nets"] = sorted(set(plan.get("label_nets") or []) | {o["net"]})
            elif o["op"] == "relate":
                plan.setdefault("relations", []).append([o["a"], o["rel"], o["b"]])
            else:
                res.append({"op": o, "status": "refused", "reason": "not in the fake", "blame": None})
                continue
            res.append({"op": o, "status": "applied", "reason": "", "blame": None})
            n += 1
        if not n:
            return session.versions[base], res
        v = session.from_plan(plan, tag="ops", parent=base)
        v.ops = [o for o in ops if o["op"] in ("label_net", "relate")]
        return v, res

    m.apply_ops = apply_ops
    import importlib

    try:                                    # the real readback, when the module (developed in parallel) imports
        real = importlib.import_module("n2s.studio.ops")
    except Exception:  # noqa: BLE001
        real = None
    if real is not None and hasattr(real, "annotate_adherence"):
        m.annotate_adherence, m.adherence = real.annotate_adherence, real.adherence
    return m


@pytest.fixture(autouse=True)
def _ab_only(monkeypatch):
    """These tests cover the A / B machinery as it was before candidate C (LLM_SPEC R1): no arm draws C here. C, its
    policies, its derived arms and the LLM-free exemplar_copy arm are tested in test_transfer.py."""
    monkeypatch.setattr(D, "C_ARMS", ())


@pytest.fixture
def fake_ops(monkeypatch):
    import n2s.studio as pkg

    o = _fake_ops()
    monkeypatch.setitem(sys.modules, "n2s.studio.ops", o)
    monkeypatch.setattr(pkg, "ops", o, raising=False)
    return o


def _session(tmp_path, name, render=False):
    return Session(DECK, tmp_path / name, PID, render=render)


def _reply(text):
    return json.dumps({"sch": text, "notes": "differential pair, loads on top, tail below"})


def _look(ops, done):
    return json.dumps({"ops": ops, "done": done, "notes": "look"})


def _prov(s):
    return [json.loads(x) for x in (Path(s.out) / "provenance.jsonl").read_text().splitlines()]


def _tools(s):
    return [json.loads(x)["tool"] for x in (Path(s.out) / "tools.jsonl").read_text().splitlines()]


def _rows_cols(plan):
    """Rows and columns as ordered partitions: the groups in slot order (top to bottom, left to right), so slot numbers
    may differ but neither the arrangement nor its direction may (a mirrored drawing does not pass)."""
    def part(m):
        return [sorted(n for n in m if m[n] == k) for k in sorted(set(m.values()))]
    return part(plan.get("rows") or {}), part(plan.get("cols") or {})


def _load_script(name):
    spec = importlib.util.spec_from_file_location(f"r7_{name}", ROOT / "scripts/r7" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ============================================================================================== arm names and plans
def test_arm_names_knobs_and_canonical_spelling():
    assert D._parse_arm("llm_draft_loop-norules-noprior") == ("llm_draft_loop", None, ("noprior", "norules"))
    assert D.canonical_arm("llm_draft_loop-norules-noprior") == "llm_draft_loop-noprior-norules"
    assert D._parse_arm("prior_bon8") == ("prior_bon", 8, ()) and D.canonical_arm("prior_bon") == "prior_bon4"
    assert D.canonical_arm("llm_plan") == "llm_plan" and set(D.DRAFT_ARMS) <= set(D.MODEL_ARMS) <= set(D.ARMS)
    for bad, msg in (("llm_draft-nonsense", "unknown knob"), ("llm_plan-norules", "apply to the draft arms"),
                     ("draft_plan_only-norealise", "no candidate")):
        with pytest.raises(ValueError, match=msg):
            D._parse_arm(bad)


def test_draft_plan_is_sanitised_and_accepted_by_the_workbench(tmp_path):
    s = _session(tmp_path, "plan")
    # the intent of official dev drawings (dev references only): accepted as it is, 'source' dropped and recorded
    for pid in (PID, "ar-510", "amsnet-607", "ag-1077"):
        sp = Session((BENCH / pid / "input.sp").read_text(), tmp_path / f"p_{pid}", pid, render=False)
        raw = plan_from_drawing(Drawing.from_json((BENCH / pid / "reference.json").read_text()), sp.circuit)
        assert T.validate(T.engine_plan(raw), T.PLAN_SCHEMA, "plan") == []
        plan, dropped = sanitize_plan(sp, raw)
        assert T.plan_problems(sp, plan) == [] and "source" not in plan and plan["rows"] and plan["cols"]
        assert set(dropped) == {"source"} and plan == T.engine_plan(raw)
    # what the workbench must never see: unknown devices / nets, a port side of an internal net, bad values
    raw = {"rows": {"XM1": 0, "M99": 1, "XM2": "1"}, "cols": {"XM1": 0}, "source": "draft",
           "orient": {"XM1": {"gate": "L", "flip_v": False}, "XM2": {"gate": "up"}, "M99": {"gate": "R"}},
           "label_nets": ["n1", "nope", "n1"], "port_side": {"v1": "L", "n1": "R", "zz": "T", "vO1": "X"}}
    plan, dropped = sanitize_plan(s, raw)
    assert T.plan_problems(s, plan) == []
    assert plan == {"rows": {"XM1": 0}, "cols": {"XM1": 0}, "orient": {"XM1": {"gate": "L", "flip_v": False}},
                    "label_nets": ["n1"], "port_side": {"v1": "L"}}
    why = {(k, x["item"]): x["why"] for k, xs in dropped.items() for x in xs}
    assert why[("port_side", "n1")] == "not a declared port of the cell" and why[("port_side", "zz")] == "unknown net"
    assert why[("rows", "M99")] == "unknown device" and "not an integer" in why[("rows", "XM2")]
    assert ("label_nets", "nope") in why and ("orient", "XM2") in why and ("source", "draft") in why


# ============================================================================================== the full draft arm
def test_llm_draft_loop_repairs_realises_selects_and_loops(tmp_path, fake_ops, sch):
    good, bad = sch
    s = _session(tmp_path, "loop", render=True)
    c = Metered([_reply(bad), _reply(good), _look([{"op": "label_net", "net": "vO1", "reason": "long output net"}],
                                                  False), _look([], True)])
    r = D.run_fixed(s, c, "llm_draft_loop-learnsel", T.Budget(), prior=NoPrior())     # as at 83eefe70
    tags = [v.tag for v in s.versions]
    assert tags == ["draft0", "draft1", "draftB", "ops"] and len(c.calls) == 4
    v0, a, b, lp = s.versions
    assert not v0.deliverable and a.deliverable and b.deliverable and b.parent == 1 and b.source == "engine"
    assert r["draft"]["A"] == 1 and r["draft"]["B"] == 2 and r["draft"]["plan_source"] == 1
    # repair: the direct baseline's message, the gate's blame of the split net, the picture of the saved file
    rep = c.calls[1].messages
    assert [m.role for m in rep] == ["user", "assistant", "user"] and rep[2].text.startswith(
        "The file was saved, reopened and netlisted by xschem. It is not yet correct:")
    fb = json.loads(rep[2].text.split("\n")[1])
    assert fb["named_ok"] is False and any("n1" in x and "split" in x for x in fb["differences"])
    assert rep[2].images == [Path(v0.png).read_bytes()] and "Fix every difference" in rep[2].text
    # candidate B is the draft's layout intent realised by the engine; the plan is attached to A as well
    plan = r["draft"]["plan"]
    assert a.plan == plan == b.plan and r["draft"]["plan_attached_to"] == [1]
    assert _rows_cols(plan) == _rows_cols(DRAFT_PLAN)
    assert _rows_cols(plan_from_drawing(s.drawing(2), s.circuit)) == _rows_cols(plan)   # B kept the arrangement
    assert r["draft"]["coverage"] == {"placed": 6, "devices": 6, "fraction": 1.0}
    if hasattr(fake_ops, "annotate_adherence"):                 # B's adherence to the draft plan, read back
        ad = r["draft"]["B_adherence"]
        assert ad["row"] == {"honoured": 6, "total": 6} and ad["col"] == {"honoured": 6, "total": 6}
    prov = {p["version"]: p for p in _prov(s)}                                     # last record per version
    assert [prov[i]["actor"] for i in range(3)] == ["llm"] * 3 and prov[1]["record"]["plan"] == plan
    assert [prov[i]["tool"] for i in range(3)] == ["import_sch", "import_sch", "draw_plan"]
    assert json.loads((s.out / "plans" / "v1.json").read_text()) == plan
    # selection between A and B: both scores recorded, the winner is the better one (ties: A)
    sel = r["selection"]
    assert set(sel["candidates"]) == {"A", "B"} and sel["how"] == "learned"
    sa, sb = sel["candidates"]["A"]["score"], sel["candidates"]["B"]["score"]
    assert sel["winner"] == ("A" if sa >= sb else "B") and sel["version"] == {"A": 1, "B": 2}[sel["winner"]]
    lines = [json.loads(x) for x in (s.out / "selection.jsonl").read_text().splitlines()]
    assert any(x["how"] == "draft_AB" and x["selected"] == sel["version"] for x in lines)
    # look -> fix on the selected candidate: the picture, ops applied (plan ops re-realise the draft plan), done
    look = c.calls[2].messages[0]
    assert look.parts[1] == ("image", s.versions[sel["version"]].png) and "Review round 1 of 2" in look.text
    assert lp.parent == sel["version"] and lp.plan["label_nets"] == ["vO1"]
    assert _rows_cols(lp.plan) == _rows_cols(plan)
    assert [x["version"] for x in r["rounds"]] == [3, None] and r["rounds"][1]["done"] is True
    assert r["final_selection"]["version"] == r["selected"] and r["deliverable"]
    # derived arms: versions and costs at their checkpoints
    dv = r["derived"]
    assert {k: x["version"] for k, x in dv.items()} == {"draft_only": 1, "draft_plan_only": 2,
                                                        "llm_draft": sel["version"], "llm_draft_loop": r["selected"]}
    assert [dv[k]["spent"]["calls"] for k in ("draft_only", "draft_plan_only", "llm_draft", "llm_draft_loop")] == \
        [2, 2, 2, 4]
    assert dv["draft_only"]["spent"]["output_tokens"] == 200 and dv["llm_draft_loop"]["spent"]["output_tokens"] == 400
    assert dv["draft_only"]["spent"]["actions"] == 0 and dv["draft_plan_only"]["spent"]["actions"] == 1
    assert dv["draft_only"]["sha"] == a.sha and dv["draft_plan_only"]["sha"] == b.sha
    assert {x["arm"] for x in dv.values()} == {a + "-learnsel" for a in D.DRAFT_ARMS}
    # cost per step
    st = r["steps"]
    assert list(st) == ["draft", "repair1", "look1", "look2"] and all(x["calls"] == 1 for x in st.values())
    assert st["draft"]["input_tokens"] == 1000 and st["look2"]["latency_s"] == 2.0
    assert r["spent"]["calls"] == 4 and r["spent"]["cache_read"] == 40 and r["spent"]["cost_usd"] == 0.0
    # the exemplars shown never share the query's family
    assert len(r["draft"]["exemplars"]) == 3 and not any(x["same_family"] for x in r["draft"]["exemplars"])
    assert (s.out / "draft_request.txt").exists() and (s.out / "final" / "design.png").exists()


def test_standalone_draft_arms_equal_the_derived_entries(tmp_path, fake_ops, sch):
    good, bad = sch
    s = _session(tmp_path, "loop")
    r = D.run_fixed(s, ScriptedClient([_reply(bad), _reply(good), _look([], True)]), "llm_draft_loop", T.Budget(),
                    prior=NoPrior())
    for arm in ("llm_draft", "draft_only", "draft_plan_only"):
        sa = _session(tmp_path, arm)
        ra = D.run_fixed(sa, ScriptedClient([_reply(bad), _reply(good)]), arm, T.Budget(), prior=NoPrior())
        dv = r["derived"][arm]
        assert ra["selected"] == dv["version"] and ra["sha"] == dv["sha"] and ra["deliverable"] == dv["deliverable"]
        assert ra["n_model_calls"] == dv["spent"]["calls"] == 2
        assert [v.sha for v in sa.versions] == [v.sha for v in s.versions[:len(sa.versions)]]
    assert r["derived"]["draft_only"]["version"] == 1 and r["derived"]["draft_plan_only"]["version"] == 2
    tags = [json.loads(x)["tag"] for x in (tmp_path / "draft_only" / "versions.jsonl").read_text().splitlines()]
    assert tags == ["draft0", "draft1"]                                          # standalone draft_only draws no B


# ============================================================================================== knobs
def test_knobs_change_the_prompt_and_the_steps(tmp_path, sch):
    from n2s.baselines.llm_direct7 import SYSTEM, XSCHEM_FORMAT, instance_attributes, symbol_table
    from n2s.studio.brief import house_rules

    good, _bad = sch
    full = ScriptedClient([_reply(good)])
    # -hintsv1: NoPrior proposes no relations, so only the version-1 hints (every decision kind) show a hints section;
    # -exv1: the version-1 exemplar section ("# Exemplars")
    # -brief2: the analysis brief (round 8: not in the default request; an exploration arm)
    rf = D.run_fixed(_session(tmp_path, "full"), full, "draft_only-hintsv1-exv1-brief2", T.Budget(), prior=NoPrior())
    bare = ScriptedClient([_reply(good)])
    sb = _session(tmp_path, "bare")
    rb = D.run_fixed(sb, bare, "draft_only-noprior-norules-nobrief-noex", T.Budget(), prior=NoPrior())
    uf, ub = full.calls[0].messages[0].text, bare.calls[0].messages[0].text
    rules_line = house_rules().strip().splitlines()[0]
    for hdr in ("House rules:\n", "# Engineering context", "# Analysis brief", "# Hints: the learned layout prior",
                "# Exemplars"):
        assert hdr in uf and hdr not in ub
    assert rules_line in uf and rules_line not in ub and rules_line not in bare.calls[0].system
    assert "confidence" in uf and "(confidence" not in ub                       # the prior's decisions as hints
    # the system prompt is the direct baseline's, verbatim, whatever the knobs (context goes in the user message)
    assert full.calls[0].system == bare.calls[0].system == P.DRAFT_SYSTEM == SYSTEM
    # without context the request is the direct baseline's mechanics verbatim (only its house rules are absent)
    c = sb.circuit
    assert ub == (f"Netlist (SPICE; the cell is the last .subckt):\n{DECK}\n\n{symbol_table(c)}\n\n"
                  f"{instance_attributes(c)}\n\n{XSCHEM_FORMAT}\n\nWrite the schematic.")
    assert rf["config"]["prompt_sections"] == ["house_rules", "brief", "prior_hints", "exemplars"]
    assert rb["config"]["prompt_sections"] == [] and rb["config"]["knobs"] == ["noprior", "norules", "nobrief", "noex"]
    assert rb["config"]["exemplars_k"] == 0 and not rb["config"]["prior_hints"] and not rb["config"]["house_rules"]
    assert not {"propose", "house_rules", "brief", "exemplars"} & set(_tools(sb))
    assert not (sb.out / "proposal.json").exists()
    assert rf["deliverable"] and rb["deliverable"] and rf["sha"] == rb["sha"]      # same reply, same file


def test_norepair_norealise_and_nosel(tmp_path, fake_ops, sch):
    good, bad = sch
    # -norepair: one call; the wrong draft is not deliverable, so draft_only delivers nothing ...
    c = ScriptedClient([_reply(bad), _reply(good)])
    s = _session(tmp_path, "norepair")
    r = D.run_fixed(s, c, "draft_only-norepair", T.Budget(), prior=NoPrior())
    assert len(c.calls) == 1 and r["config"]["repair_rounds"] == 0 and not r["deliverable"] and r["selected"] is None
    assert s.final is None and any("nothing deliverable" in n for n in r["notes"]) and not r.get("error")
    # ... while candidate B exists from the wrong draft's drawing and the engine draws it exactly
    s = _session(tmp_path, "norepair_B")
    r = D.run_fixed(s, ScriptedClient([_reply(bad)]), "llm_draft-norepair", T.Budget(), prior=NoPrior())
    assert r["draft"]["A"] is None and r["draft"]["B"] == 1 and s.versions[1].parent == 0
    assert r["deliverable"] and r["selected"] == 1 and _rows_cols(s.versions[1].plan) == _rows_cols(DRAFT_PLAN)
    # -norealise: no B, no plan attached to the draft, and look -> fix with editor operations only, so the engine
    # never re-realises the draft (a plan operation is refused and retried; the editor operation is applied)
    s = _session(tmp_path, "norealise")
    c = ScriptedClient([_reply(good), _look([{"op": "label_net", "net": "vO2"}], True),
                        _look([{"op": "flip", "dev": "XM1"}], True)])
    r = D.run_fixed(s, c, "llm_draft_loop-norealise", T.Budget(), prior=NoPrior())
    assert r["config"]["realise"] is False and r["config"]["plan_attached"] is False
    assert r["config"]["look_kinds"] == ["edit"] and s.versions[0].plan is None
    assert r["draft"]["plan_attached_to"] == [] and _rows_cols(r["draft"]["plan"]) == _rows_cols(DRAFT_PLAN)
    assert [v.tag for v in s.versions] == ["draft0"]                       # the fake refuses the flip: no new version
    assert "is a plan operation; allowed here: edit" in r["model_calls"][1]["problems"][0]
    look = c.calls[1].messages[0].text
    assert "flip(" in look and "label_net(" not in look and len(c.calls) == 3
    assert "draft_plan_only" not in r["derived"] and r["derived"]["llm_draft"]["version"] == 0
    assert r["derived"]["llm_draft"]["arm"] == "llm_draft-norealise"
    # -nosel: B whenever it is deliverable (no K4' guard); the loop works on B and delivers its last kept version
    s = _session(tmp_path, "nosel")
    r = D.run_fixed(s, ScriptedClient([_reply(good), _look([{"op": "label_net", "net": "vO2"}], True)]),
                    "llm_draft_loop-nosel", T.Budget(), prior=NoPrior())
    assert r["selection"]["how"] == "fixed" and r["selection"]["version"] == 1 == r["derived"]["llm_draft"]["version"]
    assert set(r["selection"]["candidates"]) == {"A", "B"}                       # the scores are still recorded
    assert r["loop_base"] == 1 and r["final_selection"]["how"].startswith("the loop's last kept version")
    rnd = r["rounds"][0]
    assert r["selected"] == (rnd["version"] if rnd.get("kept") else 1)
    assert "guard" not in r["final_selection"]["how"]


def test_unusable_replies_get_the_direct_baselines_messages(tmp_path, sch):
    good, _bad = sch
    truncated = good[: good.index("{name=") + 12]                               # a record that never closes
    c = ScriptedClient(["I will draw it later.", _reply(truncated), _reply(good)])
    s = _session(tmp_path, "unusable")
    r = D.run_fixed(s, c, "draft_only", T.Budget(), prior=NoPrior())
    assert len(c.calls) == 3 and r["deliverable"] and [v.tag for v in s.versions] == ["draft2"]
    assert c.calls[1].messages[-1].text == P.DRAFT_NO_SCH
    assert c.calls[2].messages[-1].text.startswith("The file could not be read by xschem: ValueError")
    assert r["draft"]["rounds"][1]["unreadable"] and r["draft"]["rounds"][0]["sch_chars"] == 0
    assert list(r["steps"]) == ["draft", "repair1", "repair2"]


def test_exemplars_never_include_the_query_family(tmp_path):
    from n2s.studio.brief import exemplars
    from n2s.topo_sim import _family_of

    man = json.loads((ROOT / "data/r7_bench/manifest.json").read_text())["pairs"]
    dev = sorted((r for r in man if r["split"] == "dev" and r["reference"] == "exact"),
                 key=lambda r: (r["family"], r["id"]))
    fams, pick = set(), []
    for r in dev:                                  # families with several dev pairs, the hardest case to exclude
        if sum(1 for x in dev if x["family"] == r["family"]) >= 3 and r["family"] not in fams:
            fams.add(r["family"])
            pick.append(r)
        if len(pick) >= 12:
            break
    split = {r["id"]: r["split"] for r in man}
    for r in pick:
        s = Session((BENCH / r["id"] / "input.sp").read_text(), tmp_path / r["id"], r["id"], render=False)
        ex = exemplars(s, 3)
        assert ex and all(split[e["id"]] == "dev" and _family_of(e["id"]) != r["family"] for e in ex)


# ============================================================================================== harness
def test_harness_records_match_analyze7(tmp_path, fake_ops, sch):
    good, bad = sch
    rs = _load_script("run_studio")
    an = _load_script("analyze7")
    root = tmp_path / "runs"
    recs = rs.run_pair(PID, "llm_draft_loop", "dev", root, prior=NoPrior(),
                       client_factory=lambda: Metered([_reply(bad), _reply(good), _look([], True)]), profile="scripted")
    assert [r["arm"] for r in recs] == ["llm_draft_loop", "draft_only@llm_draft_loop",
                                        "draft_plan_only@llm_draft_loop", "llm_draft@llm_draft_loop"]
    ref = Drawing.from_json((BENCH / PID / "reference.json").read_text())
    main = recs[0]
    assert main["derived"] and not main.get("error") and main["render"] is True and main["final_sha_ok"]
    for r in recs:
        for k in ("pair", "arm", "split", "deliverable", "df_named", "df_best", "compact", "compact_ref", "rung",
                  "xs_named_ok", "xs_iso", "findings", "calls", "out_tokens", "time", "time_s", "steps", "config"):
            assert k in r, (r["arm"], k)
        assert r["deliverable"] and isinstance(r["df_named"]["DF_X"], float) and r["xs_named_ok"] and r["xs_iso"]
        summ = an.summarise({PID: r}, [PID])
        assert summ["success"] == 1.0 and summ["DF_X_all"] == r["df_named"]["DF_X"] and summ["calls"] == r["calls"]
        assert r["readback"] == "saved file"
        # df_named is the fidelity of the delivered drawing read back from its saved file
        d = root / "dev" / r["arm"] / PID / "final"
        back = Drawing.from_json((d / "drawing.json").read_text())
        assert F.score(back, ref, {n: n for n in back.devices if n in ref.devices})["DF_X"] == r["df_named"]["DF_X"]
        assert (d / "design.png").exists() and (d / "design.sch").exists()
    der = {r["base_arm"]: r for r in recs[1:]}
    assert all(r["derived_from"] == "llm_draft_loop" for r in der.values())
    assert all(r["harness"] == "run_studio" and r["code_version"] == main["code_version"] for r in recs)
    assert der["draft_only"]["calls"] == 2 and der["draft_only"]["out_tokens"] == 200 and main["calls"] == 3
    assert der["draft_only"]["selected"] == 1 and der["draft_plan_only"]["selected"] == 2
    assert list(der["draft_only"]["steps"]) == ["draft", "repair1"] and list(main["steps"])[-1] == "look1"
    # a failure keeps the fidelity of its last version apart and counts 0
    fail = rs.run_pair(PID, "draft_only-norepair", "dev", root, prior=NoPrior(),
                       client_factory=lambda: ScriptedClient([_reply(bad)]))[0]
    assert fail["arm"] == "draft_only-norepair" and not fail["deliverable"] and fail["df_named"] is None
    assert isinstance(fail["df_last"]["DF_X"], float) and fail["df_last_version"] == 0 and not fail.get("error")
    summ = an.summarise({PID: fail}, [PID])
    assert summ["success"] == 0.0 and summ["DF_X_all"] == 0.0
    # pair selection: dev by default, test locked, model arms on test only within the pre-registered subset
    with pytest.raises(PermissionError):
        rs.select_ids("test", ids=["x"])
    sub = set(json.loads((ROOT / "data/r7_bench/TEST_SUBSETS.json").read_text())["test_llm"])
    assert set(rs.select_ids("test", limit=40, model_arm=True, frozen=True)) <= sub
    tiers = rs.select_ids("dev", per_tier=2)
    man = rs.manifest()
    assert len(tiers) == 6 and [man[i]["complexity"] for i in tiers] == ["simple"] * 2 + ["medium"] * 2 + \
        ["complex"] * 2 and all(man[i]["split"] == "dev" for i in tiers)
    with pytest.raises(ValueError, match="not dev pairs"):
        rs.select_ids("dev", ids="ag-1019")                                    # a test pair
    # random_edits takes its count from the matched llm_plan record of the same pair
    (root / "dev").mkdir(parents=True, exist_ok=True)
    (root / "dev" / "llm_plan.jsonl").write_text(json.dumps({"pair": PID, "n_edits": 2}) + "\n")
    assert rs.matched_n_edits(root, "dev", PID) == 2 and rs.matched_n_edits(root, "dev", "ar-510") is None


def test_harness_runs_the_matched_budget_controls(tmp_path, fake_ops):
    rs = _load_script("run_studio")
    root = tmp_path / "runs"
    plan = rs.run_pair(PID, "llm_plan", "dev", root, prior=NoPrior(), client_factory=lambda: ScriptedClient(
        [json.dumps({"edits": [{"op": "label_net", "net": "vO1", "reason": "output by name"}], "notes": "pair"})]))[0]
    assert plan["n_edits"] == 1 and plan["calls"] == 1 and plan["deliverable"] and plan["config"]["arm"] == "llm_plan"
    (root / "dev" / "llm_plan.jsonl").write_text(json.dumps(plan, default=str) + "\n")
    rnd = rs.run_pair(PID, "random_edits", "dev", root, prior=NoPrior())[0]
    assert rnd["n_edits_from"] == "llm_plan record" and rnd["n_edits"] == 1 and rnd["calls"] == 0
    bon = rs.run_pair(PID, "prior_bon2", "dev", root, prior=NoPrior())[0]
    assert bon["arm"] == "prior_bon2" and len(bon["candidates"]) == 2 and bon["calls"] == 0 and bon["deliverable"]
    assert bon["profile"] is None and isinstance(bon["df_named"]["DF_X"], float)


def test_selection_penalises_excess_labels_whatever_made_the_drawing(tmp_path, sch):
    """The labels term judges what the drawing shows: an engine drawing and an imported (model) drawing that label
    every net get the same penalty; a wired drawing gets none. The engine's fallback rung is recorded, not scored."""
    from n2s.io import xschem as XS

    good, _bad = sch
    s = _session(tmp_path, "labels")
    wb = T.Workbench(s, T.Budget(), prior=NoPrior())
    from n2s.netlist import is_ground, is_supply

    nets = sorted(n for n in s.circuit.nets() if not (is_ground(n) or is_supply(n)))
    a = wb.import_sch(_write(tmp_path / "wired.sch", good), tag="wired", source="llm")
    o = wb.call("draw_plan", {"plan": {"rows": DRAFT_PLAN["rows"], "cols": DRAFT_PLAN["cols"], "label_nets": nets}})
    b = s.versions[o.version]
    c = wb.import_sch(XS.write_xschem(s.drawing(b.idx), tmp_path / "all_labels.sch", circuit=s.circuit),
                      tag="imported_labels", source="llm")
    assert a.deliverable and b.deliverable and c.deliverable
    conv = D.load_conventions()
    ra, rb, rc = (D.score_version(s, v) for v in (a, b, c))
    assert ra["parts"]["labels"] == 0.0 and ra["labels"]["labelled"] == 0
    det: dict = {}
    pen = D.label_term(s, b.idx, conv, det)
    assert det["labelled"] == det["nets"] >= 3 and det["z"] > D.LABEL_Z_MARGIN and pen < 0
    assert rb["parts"]["labels"] == rc["parts"]["labels"] == round(pen, 6)      # same drawing, same penalty
    assert "fallback" not in ra["parts"] and rb["rung_fallback"] is False and ra["rung_fallback"] is None
    assert D.select_version(s, record=False).idx == max((ra, rb, rc), key=lambda x: (x["score"], -x["version"]))[
        "version"]


def _write(path, text):
    Path(path).write_text(text)
    return path


# ============================================================================================== parity with llm_direct
def test_draft_only_with_house_rules_is_the_direct_baselines_request(tmp_path, sch):
    """draft_only-noprior-nobrief-noex sends llm_direct7.run's first request byte for byte (system, user text,
    max_tokens, JSON mode): same replay-cache fingerprint, so the context's gain is measured against the baseline."""
    from n2s.baselines import llm_direct7
    from n2s.studio.brief import house_rules

    good, _bad = sch
    direct = ScriptedClient([_reply(good)])
    llm_direct7.run(DECK, tmp_path / "direct", direct, house_rules(), rounds=2, name=PID, render=False)
    ours = ScriptedClient([_reply(good)])
    D.run_fixed(_session(tmp_path, "ours"), ours, "draft_only-noprior-nobrief-noex", T.Budget(), prior=NoPrior())
    qd, qo = direct.calls[0], ours.calls[0]
    assert qo.system == qd.system and [m.text for m in qo.messages] == [m.text for m in qd.messages]
    assert (qo.max_tokens, qo.json_output) == (qd.max_tokens, qd.json_output)
    assert qo.fingerprint() == qd.fingerprint()


# ============================================================================================== hints and the prior
def test_hints_list_every_non_relation_decision_first():
    D_ = [{"kind": "relation", "args": [f"A{i}", "left_of", f"B{i}"], "confidence": 0.99 - i / 1000}
          for i in range(200)]
    D_ += [{"kind": "orient", "args": ["M1", "L"], "confidence": 0.7},
           {"kind": "label", "args": ["vb1"], "confidence": 0.55},
           {"kind": "port_side", "args": ["vout", "R"], "confidence": 0.4}]
    counts: dict = {}
    txt = D.draft_hints({"decisions": D_}, max_lines=10, counts=counts).splitlines()
    assert txt[0].startswith("- M1 gate on the L side") and "net vb1 drawn by name labels" in txt[1]
    assert txt[2].startswith("- port vout on side R") and txt[3].startswith("- A0 left_of B0")
    assert len(txt) == 11 and txt[-1].startswith("- ... not listed: 193 relation (confidence at most")
    assert counts == {"label": {"shown": 1, "total": 1}, "orient": {"shown": 1, "total": 1},
                      "port_side": {"shown": 1, "total": 1}, "relation": {"shown": 7, "total": 200}}


def test_noprior_removes_the_prior_from_hints_and_selection(tmp_path, sch):
    good, _bad = sch
    s = _session(tmp_path, "with")
    # -hintsv1: FakePrior's relations have p 0.8, below the default hints' 0.85 (confident_hints)
    r = D.run_fixed(s, ScriptedClient([_reply(good)]), "llm_draft-hintsv1-learnsel", T.Budget(),
                    prior=FakePrior())
    assert r["config"]["prior_in_selection"] is True and r["config"]["hints_shown"]["relation"]["shown"] > 0
    assert all(x["parts"]["prior_ll"] is not None for x in r["selection"]["candidates"].values())
    s = _session(tmp_path, "without")
    r = D.run_fixed(s, ScriptedClient([_reply(good)]), "llm_draft-noprior-learnsel", T.Budget(),
                    prior=FakePrior())
    assert r["config"]["prior_in_selection"] is False and not r["config"]["prior_hints"]
    assert all(x["parts"]["prior_ll"] is None for x in r["selection"]["candidates"].values())
    assert all(x["parts"]["prior_ll"] is None for x in r["scores"]) and "propose" not in _tools(s)


# ============================================================================================== candidate B guard
def test_a_draft_of_too_few_circuit_devices_gives_no_candidate_b(tmp_path, sch):
    good, _bad = sch
    other = re.sub(r"name=(RD1|RD2|XM1|XM2|IQ)\b", r"name=Z\1", good)          # only RL is a device of the circuit
    s = _session(tmp_path, "cover")
    r = D.run_fixed(s, ScriptedClient([_reply(other)]), "llm_draft-norepair", T.Budget(), prior=NoPrior())
    d = r["draft"]
    assert d["coverage"] == {"placed": 1, "devices": 6, "fraction": round(1 / 6, 4)} and d["B"] is None
    assert "plan" not in d and d["plan_rejected"]["plan"]["rows"] == {"RL": 0}
    assert not r["deliverable"] and any("coverage" in n for n in r["notes"]) and len(s.versions) == 1


def test_mirror_post_pass_replaces_b_and_nomirror_keeps_it(tmp_path, tmp_path_factory):
    """LLM_SPEC R2: a draft whose differential pair (XM1 / XM2 on the tail net n1) has both gates on the left. B
    carries that facing; B' (no model call, a child of B) sets the pair's gates outward and replaces B; -nomirror
    keeps B as before."""
    from n2s.drawing import orientation_descriptor
    from n2s.engine7 import realize_plan
    from n2s.io import xschem as XS

    d = tmp_path_factory.mktemp("same_side")
    g = Session(DECK, d / "gen", PID, render=False)
    plan = {**DRAFT_PLAN, "orient": {"XM1": {"gate": "L"}, "XM2": {"gate": "L"}}}
    r0 = realize_plan(g.circuit, plan, time_limit=5.0, seed=0, st=g.st)
    same = Path(XS.write_xschem(r0.drawing, d / "same.sch", circuit=g.circuit)).read_text()

    def gates(s, i):
        return [orientation_descriptor(s.drawing(i).devices[n])["gate"] for n in ("XM1", "XM2")]

    s = _session(tmp_path, "mirror")
    r = D.run_fixed(s, ScriptedClient([_reply(same)]), "llm_draft", T.Budget(), prior=NoPrior())
    dd = r["draft"]
    assert r["config"]["mirror"] == D.MIRROR_POLICY == "replace"
    assert dd["B_unmirrored"] == 1 and dd["B"] == 2 and s.versions[2].parent == 1 and s.versions[2].deliverable
    assert gates(s, 1) == ["L", "L"] and gates(s, 2) == ["L", "R"]                   # outward: the right one flips
    [f] = dd["mirror"]["findings"]
    assert (f["a"], f["b"], f["relation"], f["drawn"], f["want"], f["flip"]) == \
        ("XM1", "XM2", "channel", "same", "outward", ["XM2"])
    assert dd["mirror"]["applied"] == {"XM2": "R"} and dd["mirror"]["version"] == 2
    assert _rows_cols(s.versions[2].plan) == _rows_cols(s.versions[1].plan)          # only the gate side changed
    assert set(r["selection"]["candidates"]) == {"A", "B"} and r["selection"]["candidates"]["B"]["version"] == 2
    prov = [p for p in _prov(s) if p.get("version") == 2]
    assert prov and prov[0]["actor"] == "framework" and "mirror post-pass" in str(prov[0].get("from"))
    s2 = _session(tmp_path, "nomirror")
    r2 = D.run_fixed(s2, ScriptedClient([_reply(same)]), "llm_draft-nomirror", T.Budget(), prior=NoPrior())
    assert r2["config"]["mirror"] is None and r2["draft"]["B"] == 1 and "mirror" not in r2["draft"]
    assert len(s2.versions) == 2 and s2.versions[1].sha == s.versions[1].sha
    for bad in ("draft_only-nomirror", "llm_draft-norealise-nomirror"):
        with pytest.raises(ValueError, match="draws no candidate B"):
            D._parse_arm(bad)


def test_the_replaced_b_is_never_a_final_candidate_of_the_loop(tmp_path, tmp_path_factory, monkeypatch):
    """Review r7-llm: B' replaces B in llm_draft's A / B choice, so the loop arms' final selection (every version)
    must not bring the unmirrored B back. Here B_unmirrored is given the best score of all versions."""
    from n2s.engine7 import realize_plan
    from n2s.io import xschem as XS

    d = tmp_path_factory.mktemp("same_side_loop")
    g = Session(DECK, d / "gen", PID, render=False)
    plan = {**DRAFT_PLAN, "orient": {"XM1": {"gate": "L"}, "XM2": {"gate": "L"}}}
    r0 = realize_plan(g.circuit, plan, time_limit=5.0, seed=0, st=g.st)
    same = Path(XS.write_xschem(r0.drawing, d / "same.sch", circuit=g.circuit)).read_text()
    real = D.score_version

    def rigged(session, v, *a, **k):                   # B_unmirrored (version 1) would win every selection
        x = real(session, v, *a, **k)
        if v.idx == 1 and x["score"] is not None:
            x = {**x, "score": x["score"] + 1e6}
        return x
    monkeypatch.setattr(D, "score_version", rigged)
    s = _session(tmp_path, "loop_mirror")
    r = D.run_fixed(s, ScriptedClient([_reply(same), json.dumps({"ops": [], "done": True, "notes": "fine"})]),
                    "llm_draft_loop", T.Budget(), prior=NoPrior())        # this module runs without C
    assert r["draft"]["B_unmirrored"] == 1 and r["draft"]["B"] == 2
    assert r["final_selection"]["excluded"] == [1] and r["selected"] != 1 and r["selected"] is not None
    # select_version itself: the excluded version is scored and recorded, never chosen
    assert D.select_version(s, record=False).idx == 1
    assert D.select_version(s, record=False, exclude=[1]).idx != 1
    assert D.select_policy(s, "learned", None, record=False, exclude=[1]).idx != 1


# ============================================================================================== infrastructure
def test_infrastructure_failures_are_retried_not_repaired(tmp_path, sch, monkeypatch):
    good, _bad = sch
    waits = []
    monkeypatch.setattr(D, "_sleep", waits.append)
    fail = {"error": "claude CLI: error rc=1 Claude AI usage limit reached"}
    c = ScriptedClient([fail, _reply(good)])
    s = _session(tmp_path, "infra_once")
    r = D.run_fixed(s, c, "draft_only", T.Budget(), prior=NoPrior())
    assert r["deliverable"] and len(c.calls) == 2 and c.calls[0].fingerprint() == c.calls[1].fingerprint()
    assert waits == [D.INFRA_BACKOFF_S[0]] and not r.get("infra_error") and r["n_answered"] == 1
    assert r["model_calls"][0]["infra_error"] and r["spent"]["infra_failed"] == 1 and r["draft"]["rounds"][0]["ok"]
    # every retry fails: the draft stops with infra_error, no repair message is ever sent
    waits.clear()
    c = ScriptedClient([fail] * (D.INFRA_RETRIES + 1) + [_reply(good)])
    s = _session(tmp_path, "infra_all")
    r = D.run_fixed(s, c, "draft_only", T.Budget(), prior=NoPrior())
    assert len(c.calls) == D.INFRA_RETRIES + 1 and all(len(q.messages) == 1 for q in c.calls)
    assert r["infra_error"].startswith("draft:") and not r["deliverable"] and len(waits) == D.INFRA_RETRIES
    # a reply without the JSON object is the model's mistake: repaired, not retried
    c = ScriptedClient(["I will draw it later.", _reply(good)])
    r = D.run_fixed(_session(tmp_path, "model_err"), c, "draft_only", T.Budget(), prior=NoPrior())
    assert c.calls[1].messages[-1].text == P.DRAFT_NO_SCH and not r.get("infra_error") and r["deliverable"]


def test_the_per_pair_model_call_cap_counts_format_retries(tmp_path, fake_ops, sch):
    good, bad = sch
    c = ScriptedClient([_reply(bad), _reply(bad), _reply(good), "not json",
                        _look([{"op": "label_net", "net": "vO1"}], False), _look([], True)])
    s = _session(tmp_path, "cap")
    r = D.run_fixed(s, c, "llm_draft_loop", T.Budget(), prior=NoPrior())
    assert len(c.calls) == D.MAX_MODEL_CALLS == r["n_answered"] and r["n_retries"] == 1
    assert [x["round"] for x in r["rounds"]] == [1] and any("model-call cap" in n for n in r["notes"])
    assert list(r["steps"]) == ["draft", "repair1", "repair2", "look1"] and r["steps"]["look1"]["calls"] == 2


# ============================================================================================== paths and the cache
def test_requests_name_no_out_root_or_arm_and_share_the_cache(tmp_path, fake_ops, monkeypatch):
    from n2s.model.client import CachedClient

    monkeypatch.setattr(T, "TEXT_CAP", 10 ** 6)
    plan_reply = json.dumps({"edits": [], "notes": "pair"})
    look_reply = _look([], True)
    reqs = {}
    for root, arm in (("root_a/x/llm_loop", "llm_loop"), ("root_b/y/llm_loop-ish", "llm_loop")):
        c = ScriptedClient([plan_reply, look_reply])
        s = Session(DECK, tmp_path / root / PID, PID, render=False)
        D.run_fixed(s, c, arm, T.Budget(), prior=NoPrior())
        reqs[root] = c.calls
        assert str(tmp_path) not in json.dumps([[m.text for m in q.messages] for q in c.calls])
    a, b = reqs.values()
    assert [q.fingerprint() for q in a] == [q.fingerprint() for q in b]
    assert "saved file: v0/design.sch" in a[1].messages[0].text
    # llm_plan and llm_loop share their first call through the replay cache
    cache = tmp_path / "cache"
    inner = ScriptedClient([plan_reply])
    D.run_fixed(Session(DECK, tmp_path / "c" / "llm_plan" / PID, PID, render=False), CachedClient(inner, cache),
                "llm_plan", T.Budget(), prior=NoPrior())
    inner2 = ScriptedClient([look_reply])
    r = D.run_fixed(Session(DECK, tmp_path / "c" / "llm_loop" / PID, PID, render=False),
                    CachedClient(inner2, cache), "llm_loop", T.Budget(), prior=NoPrior())
    assert r["model_calls"][0]["cached"] and not r["model_calls"][1]["cached"] and len(inner2.calls) == 1
    assert inner2.calls[0].tag.startswith("look1")


# ============================================================================================== matched controls
def test_draft_random_fix_applies_as_many_random_operations_as_the_loop_applied(tmp_path, fake_ops, sch,
                                                                                 monkeypatch):
    """LLM_SPEC R3: the control matches the operations the loop APPLIED (the fake refuses the loop's flip), with
    operations that can act on its base: plan operations cannot redraw a draft, so on the draft A it draws editor
    operations (here a fake that applies a flip as a copy of the drawing)."""
    good, _bad = sch
    # the draft A is the loop's base here: since the readability merge the engine's B outscores A on this toy deck,
    # so the selection is steered to A (both runs alike) to keep testing the editor-operation path on a draft
    score = D.score_version

    def prefer_draft(s, v, *a, **kw):
        x = score(s, v, *a, **kw)
        return dict(x, score=x["score"] + 100.0) if x.get("score") is not None and v.source == "llm" else x

    monkeypatch.setattr(D, "score_version", prefer_draft)
    loop = D.run_fixed(_session(tmp_path, "loop"), ScriptedClient([_reply(good), _look(
        [{"op": "label_net", "net": "vO1"}, {"op": "relate", "a": "XM1", "rel": "left_of", "b": "XM2"},
         {"op": "flip", "dev": "XM1"}], True)]), "llm_draft_loop-learnsel", T.Budget(), prior=NoPrior())
    assert loop["n_look_ops"] == 3 and loop["n_look_ops_applied"] == 2 and loop["rounds"][0]["n_applied"] == 2
    inner = fake_ops.apply_ops

    def apply_ops(session, base, ops):
        if not any(o["op"] == "flip" for o in ops):
            return inner(session, base, ops)
        done = [o for o in ops if o["op"] == "flip"]
        v = session.from_drawing(session.drawing(base), "edit", parent=base, ops=done)
        return v, [{"op": o, "status": "applied" if o in done else "refused", "reason": "", "blame": None}
                   for o in ops]

    monkeypatch.setattr(fake_ops, "apply_ops", apply_ops)
    s = _session(tmp_path, "rnd")
    c = ScriptedClient([_reply(good)])
    r = D.run_fixed(s, c, "draft_random_fix-learnsel", T.Budget(), prior=NoPrior(),
                    n_edits=loop["n_look_ops_applied"], seed=3)
    assert len(c.calls) == 1 and r["loop_base"] == loop["loop_base"] and r["n_edits"] == 2
    base = s.versions[r["loop_base"]]
    assert base.source == "llm"                 # the draft A: editor operations only
    assert r["random_fix"]["mode"] == "draft" and r["random_fix"]["kinds"] == ["edit"]
    assert [{k: x for k, x in e.items() if k != "status"} for e in r["edits"]] == \
        D.random_edit_ops(s, 2, 3, kinds=("edit",))
    assert r["n_edits_applied"] == 2 and all(e["status"] == "applied" for e in r["edits"])
    assert r["final_selection"]["how"] == "learned"
    prov = _prov(s)
    assert prov[-1]["actor"] == "random" and prov[-1]["tool"] == "apply_ops" and s.versions[-1].parent == r["loop_base"]
    with pytest.raises(ValueError, match="-norealise"):
        D._parse_arm("draft_random_fix-norealise")
    # a pinned base: no soft relations among the random operations (a pinned plan refuses them)
    ops = D.random_edit_ops(s, 30, 1, specs=__import__("n2s.studio.ops", fromlist=["OPS"]).OPS, pinned=True)
    assert ops and not {o["op"] for o in ops} & set(D.PINNED_REFUSED)


def test_prior_bon_samples_from_the_prior_and_never_caps_silently(tmp_path):
    s = _session(tmp_path, "bon")
    with pytest.raises(ValueError, match="needs 7 drawing actions"):
        D.run_fixed(s, None, "prior_bon7", T.Budget(), prior=FakePrior())
    r = D.run_fixed(s, None, "prior_bon3", T.Budget(), prior=FakePrior())
    c = r["candidates"]
    assert [x["how"] for x in c] == ["proposal", "prior_sample", "prior_sample"]
    assert r["config"]["diversify"] == "prior_sample" and r["n_versions"] == 3
    a = D.sample_plan({"label_nets": ["n1"]}, FakePrior(), s, "k")
    assert a == D.sample_plan({"label_nets": ["n1"]}, FakePrior(), s, "k") and a["label_nets"] == ["n1"]
    assert a["relations"] and all(len(x) == 4 and x[3] >= 1 for x in a["relations"])
    assert D.sample_plan({}, NoPrior(), s, "k") is None


# ============================================================================================== exemplars
def test_exemplars_exclude_near_duplicates_of_a_benchmark_query(tmp_path):
    from n2s.studio.brief import exemplars

    s = Session((BENCH / "ag-2533" / "input.sp").read_text(), tmp_path / "q", "ag-2533", render=False)
    ex = exemplars(s, 5)
    assert ex and "ag-2519" not in {e["id"] for e in ex} and all(e["sim"] < 0.99 for e in ex)
    s2 = Session((BENCH / "ag-2533" / "input.sp").read_text(), tmp_path / "q2", "my_own_netlist", render=False)
    assert "ag-2519" in {e["id"] for e in exemplars(s2, 5)}                    # a user's netlist keeps them


# ============================================================================================== harness provenance
def test_harness_labels_guards_and_code_version(tmp_path, fake_ops, sch):
    good, _bad = sch
    rs = _load_script("run_studio")
    an = _load_script("analyze7")
    root = tmp_path / "runs"
    for arm in ("rules", "prior", "oracle"):
        with pytest.raises(ValueError, match="refused here"):
            rs.resolve_arm(arm)
    assert rs.resolve_arm("prior_full")["driver"] == "prior" and rs.resolve_arm("prior_bon")["label"] == "prior_bon4"
    assert rs.resolve_arm("prior_bon~llm_draft@llm_draft_loop")["match"] == "llm_draft@llm_draft_loop"
    # a non-default exemplar count is part of the label (the no-draft ablation llm_loop+ex3 is not L2's llm_loop)
    assert rs.resolve_arm("llm_loop", exemplars=3)["label"] == "llm_loop+ex3" and rs.resolve_arm("llm_loop")["label"] \
        == "llm_loop" and rs.resolve_arm("llm_draft_loop", exemplars=3)["label"] == "llm_draft_loop"
    # a directory of another harness is never deleted: run7.py's job of the same name is refused and left alone
    other = root / "dev" / "prior_full" / PID
    other.mkdir(parents=True)
    (other / "record.json").write_text(json.dumps({"pair": PID, "arm": "prior"}))
    rec = rs.run_pair(PID, "prior_full", "dev", root, prior=NoPrior())[0]
    assert rec["refused"] and json.loads((other / "record.json").read_text()) == {"pair": PID, "arm": "prior"}
    (other / "record.json").unlink()
    other.rmdir()
    rec = rs.run_pair(PID, "prior_full", "dev", root, prior=NoPrior(), code={"code_version": "abc", "dirty": False})[0]
    assert rec["arm"] == "prior_full" and rec["driver_arm"] == "prior" and rec["harness"] == "run_studio"
    assert rec["code_version"] == "abc" and rec["deliverable"] and rec["n_candidates"] == 1
    # derived records have labels, files and directories of their own; a standalone run cannot delete them
    recs = rs.run_pair(PID, "llm_draft_loop", "dev", root, prior=NoPrior(), code={"code_version": "abc"},
                       client_factory=lambda: ScriptedClient([_reply(good), _look([], True)]))
    assert [r["arm"] for r in recs][1:] == [f"{a}@llm_draft_loop" for a in ("draft_only", "draft_plan_only",
                                                                             "llm_draft")]
    der = {r["base_arm"]: r for r in recs[1:]}
    assert der["draft_only"]["config"]["look_rounds"] == 0 and der["draft_only"]["config"]["realise"] is False
    assert der["llm_draft"]["o2"]["n"] == 2 and der["llm_draft"]["o2"]["regret"] >= 0
    assert recs[0]["o2"]["selected"] == recs[0]["scored_version"]
    assert (root / "dev" / "draft_only@llm_draft_loop" / PID / "final" / "design.sch").exists()
    assert rs.guard_dir(root / "dev" / "draft_only@llm_draft_loop" / PID) is not None        # standalone: refused
    assert rs.guard_dir(root / "dev" / "draft_only@llm_draft_loop" / PID, "llm_draft_loop") is None
    # matched controls: prior_bon~<arm> takes that arm's candidate count of the pair
    (root / "dev").mkdir(parents=True, exist_ok=True)
    for r in recs:
        with (root / "dev" / f"{r['arm']}.jsonl").open("a") as fh:
            fh.write(json.dumps(r, default=str) + "\n")
    assert rs.matched_k(root, "dev", PID, "llm_draft@llm_draft_loop") == der["llm_draft"]["n_candidates"] == 2
    bon = rs.run_pair(PID, "prior_bon~llm_draft@llm_draft_loop", "dev", root, prior=NoPrior(),
                      code={"code_version": "abc"})[0]
    assert bon["driver_arm"] == "prior_bon2" and len(bon["candidates"]) == 2
    nd, src = rs.matched_look_ops(root, "dev", PID)
    assert nd == 0 and src == "llm_draft_loop"
    assert "no llm_plan record" in rs.run_pair(PID, "random_edits", "dev", root, prior=NoPrior())[0]["error"]
    # analyze7 refuses an arm whose records mix code versions, and leaves infrastructure failures out
    rows = {"a": {"pair": "a", "code_version": "abc"}, "b": {"pair": "b", "code_version": "def"}}
    assert an.mixing_problems("x", rows) and not an.mixing_problems("x", {"a": rows["a"]})
    assert an.mixing_problems("x", {"a": {"pair": "a"}, "b": {"pair": "b", "derived_from": "llm_draft_loop"}})
    assert an.infra_failures({"x": {"a": {"infra_error": "draft: timeout"}, "b": {}}}) == {"a": [("x", "draft: timeout")]}


@pytest.mark.xfail(strict=False, reason="by design: an unpinned plan's rows and columns are soft targets (W_PLAN 6 < "
                                        "W_ORDER 60, W_SYM 40) and lose to structural terms on medium circuits; "
                                        "candidate B uses pinned placement (next test)")
def test_engine_realises_a_complete_slot_plan_on_a_medium_pair(tmp_path):
    ops = pytest.importorskip("n2s.studio.ops")
    pid = "ar-2393"                                                      # dev, medium
    s = Session((BENCH / pid / "input.sp").read_text(), tmp_path / pid, pid, render=False)
    raw = plan_from_drawing(Drawing.from_json((BENCH / pid / "reference.json").read_text()), s.circuit)
    plan, _ = sanitize_plan(s, raw)
    plan = {k: plan[k] for k in ("rows", "cols")}
    v = s.from_plan(plan, tag="slots")
    adh = ops.adherence(plan, s.drawing(v.idx))
    for t in ("row", "col"):
        got = [a["honoured"] for a in adh if a["decision"]["type"] == t]
        assert got and sum(got) / len(got) >= 0.9, (t, sum(got), len(got))


def test_engine_realises_a_pinned_slot_plan_on_a_medium_pair(tmp_path):
    """The same pair with the plan read as pinned slots (draft.plan_from_drawing(..., pin=True); pinplace.py), as
    the draft driver builds candidate B: rows and columns are honoured through the xschem gate."""
    ops = pytest.importorskip("n2s.studio.ops")
    pid = "ar-2393"                                                      # dev, medium
    s = Session((BENCH / pid / "input.sp").read_text(), tmp_path / pid, pid, render=False)
    raw = plan_from_drawing(Drawing.from_json((BENCH / pid / "reference.json").read_text()), s.circuit, pin=True)
    plan, _ = sanitize_plan(s, raw)
    assert plan.get("pin") is True
    v = s.from_plan(plan, tag="slots")
    assert v.deliverable and v.metrics["pin"]["pinned"], v.checks
    adh = ops.adherence({k: plan[k] for k in ("rows", "cols")}, s.drawing(v.idx))
    for t in ("row", "col"):
        got = [a["honoured"] for a in adh if a["decision"]["type"] == t]
        assert got and sum(got) / len(got) >= 0.9, (t, sum(got), len(got))


# ============================================================================================== cross-arm parity
@pytest.mark.parametrize("pid", ["ar-4369", "ag-1103", "ag-1122"])
def test_direct_baseline_and_draft_arm_send_the_same_first_request(tmp_path, pid):
    """Review finding: the only parity test used a deck without K cards or sub-circuits and compared with a rebuilt
    f-string, so a regression to symbol_table() without the circuit, or a difference between the two Sessions on a K
    or block deck, would pass. Here the first request of a real llm_direct7.run (rounds=0) and of the draft arm
    without context but with the house rules (draft_only-noprior-nobrief-noex) are compared byte for byte: the
    system prompt and the user text. ag-1103: K cards at the top and in a cell, three role blocks; ag-1122: K only."""
    from n2s.baselines import llm_direct7
    from n2s.studio.brief import house_rules

    deck = (BENCH / pid / "input.sp").read_text()
    direct = ScriptedClient()                                       # answers "{}": no file, one call is enough
    llm_direct7.run(deck, tmp_path / "direct", direct, str(house_rules()), rounds=0, name=pid, render=False)
    draft = ScriptedClient()
    s = Session(deck, tmp_path / "draft", pid, render=False)
    D.run_fixed(s, draft, "draft_only-noprior-nobrief-noex", T.Budget(), prior=NoPrior(), repair=0)
    a, b = direct.calls[0], draft.calls[0]
    assert a.system == b.system == P.DRAFT_SYSTEM
    assert [m.text for m in a.messages] == [m.text for m in b.messages]
    text = a.messages[0].text
    if pid != "ar-4369":                                            # the K / block mechanics are in both
        assert llm_direct7.COUPLING_NOTE in text and "n2s_k.sym" in text
    if pid == "ag-1103":
        assert llm_direct7.BLOCK_NOTE in text and "C {ct_inductor.sym} x y rot flip" in text


def test_analyze7_refuses_pairs_with_different_drafting_mechanics(tmp_path, sch):
    """Review finding: after the K / block changes the LLM-direct dev records (made with the old symbol table and
    attribute text on 22 dev_confirm90 pairs) could be tabulated against draft arms run at the new commit. Model
    records now carry mechanics_sha; analyze7 refuses a pair whose model arms differ (or predate the field)."""
    from n2s.baselines import llm_direct7 as L7
    from n2s.baselines.llm_direct7 import instance_attributes, mechanics_sha, symbol_table

    an = _load_script("analyze7")
    good, _bad = sch
    rs = _load_script("run_studio")
    recs = rs.run_pair(PID, "draft_only", "dev", tmp_path / "runs", prior=NoPrior(), code={"code_version": "abc"},
                       client_factory=lambda: ScriptedClient([_reply(good)]), profile="scripted")
    s = Session(DECK, tmp_path / "s", PID, render=False)
    sha = mechanics_sha(s.circuit)
    assert recs[0]["mechanics_sha"] == sha and len(sha) == 16
    import hashlib
    # since the merge of r7-llm: system prompt, symbol table, attributes, file format and every repair message
    parts = [P.DRAFT_SYSTEM, symbol_table(s.circuit), instance_attributes(s.circuit), L7.XSCHEM_FORMAT,
             P.DRAFT_REPAIR, P.DRAFT_NO_SCH, P.DRAFT_UNREADABLE, P.DRAFT_LABEL_ONLY]
    assert sha == hashlib.sha256("\n\x00\n".join(parts).encode()).hexdigest()[:16]
    assert (P.DRAFT_REPAIR, P.DRAFT_NO_SCH, P.DRAFT_UNREADABLE) == (L7.REPAIR, L7.NO_SCH, L7.UNREADABLE)
    old_sha = hashlib.sha256((symbol_table(s.circuit) + "\n\x00\n" + instance_attributes(s.circuit))
                             .encode()).hexdigest()[:16]
    assert sha != old_sha                 # a record made before the merge (r7-kblocks' sha) is refused, not paired
    eng = rs.run_pair(PID, "prior_full", "dev", tmp_path / "runs", prior=NoPrior(), code={"code_version": "abc"})[0]
    assert "mechanics_sha" not in eng                                  # an engine arm sees no drafting prompt
    new = {"pair": PID, "harness": "run_direct", "mechanics_sha": sha}
    old = {"pair": PID, "harness": "run_direct"}                       # an LLM-direct record before the field
    other = {"pair": PID, "harness": "run_direct", "mechanics_sha": "0" * 16}
    assert an.mechanics_problems({"llm_direct": {PID: new}, "draft_only": {PID: recs[0]}, "prior_full": {PID: eng}}) == []
    assert an.mechanics_problems({"llm_direct": {PID: old}, "draft_only": {PID: recs[0]}})[0].startswith(
        f"{PID}: model arms shown different drafting mechanics")
    assert an.mechanics_problems({"llm_direct": {PID: other}, "draft_only": {PID: recs[0]}})
    assert an.mechanics_problems({"llm_direct": {PID: old}, "x": {PID: dict(old)}}) == []   # both before the field
    # the framework's coupling completions are in every harness's record and counted per arm
    assert "couplings_added" in recs[0] and recs[0]["couplings_added"] is None        # ar-4369 has no K card
    assert an.coupling_completions({"a": {"p": {"couplings_added": ["K1", "xfmr/K1"]}, "q": {}}}, ["p", "q"]) == \
        {"a": (1, 2, 1)}


def test_run_direct_and_run7_records_carry_coupling_completions():
    import inspect

    rd, r7 = _load_script("run_direct"), _load_script("run7")
    assert 'rec["couplings_added"]' in inspect.getsource(rd.one) and 'rec["cells"]' in inspect.getsource(rd.one)
    assert '"couplings_added": v.checks.get("couplings_added")' in inspect.getsource(r7.run_one)
    assert 'rec["mechanics_sha"] = mechanics_sha(' in inspect.getsource(rd.one)


# ============================================================================================== R3 arrangement checks
@pytest.fixture(scope="module")
def grid_sch(tmp_path_factory):
    """A label-only draft of the pair (every non-rail net joined only by labels; it passes the gate) and a draft
    whose differential pair has both gates on the left (one mirror finding)."""
    from n2s.engine7 import realize_plan
    from n2s.io import xschem as XS
    from n2s.netlist import is_ground, is_supply

    d = tmp_path_factory.mktemp("r3_files")
    g = Session(DECK, d / "gen", PID, render=False)
    nets = sorted(n for n in g.circuit.nets() if not (is_ground(n) or is_supply(n)))
    out = []
    for name, plan in (("grid", {**DRAFT_PLAN, "label_nets": nets}),
                       ("same", {**DRAFT_PLAN, "orient": {"XM1": {"gate": "L"}, "XM2": {"gate": "L"}}})):
        r = realize_plan(g.circuit, plan, time_limit=5.0, seed=0, st=g.st)
        out.append(Path(XS.write_xschem(r.drawing, d / f"{name}.sch", circuit=g.circuit)).read_text())
    return tuple(out)


def test_a_label_only_draft_gets_a_repair_round_in_both_arms(tmp_path, sch, grid_sch):
    """LLM_SPEC R3: a draft that passes the gate but reaches more than half of its devices only through labels is
    sent back once with the finding, by LLM-direct and by the draft arms alike (the same message, the same request);
    -nocheck and a spent repair budget deliver it as before; it stays deliverable (no gate failure) and the selection
    score penalises it."""
    from n2s.baselines import llm_direct7
    from n2s.studio.arrangecheck import label_only
    from n2s.studio.brief import house_rules

    good, _bad = sch
    grid, _same = grid_sch
    direct = ScriptedClient([_reply(grid), _reply(good)])
    out = llm_direct7.run(DECK, tmp_path / "direct", direct, house_rules(), rounds=2, name=PID, render=False)
    assert len(direct.calls) == 2 and out["final"] == 1 and out["rounds"][0]["label_only"] is True
    rep = direct.calls[1].messages[-1].text
    assert rep.startswith("The file was saved, reopened and netlisted by xschem. It matches the netlist, but it is "
                          "not yet a schematic:\n6 of 6 devices (IQ, RD1, RD2, RL, XM1, XM2) reach every other device "
                          "only through net labels")
    assert rep.endswith("Draw the signal nets as wires and return the complete corrected file.")
    assert P.DRAFT_LABEL_ONLY is llm_direct7.LABEL_ONLY_REPAIR

    s = _session(tmp_path, "ours")
    ours = ScriptedClient([_reply(grid), _reply(good)])
    r = D.run_fixed(s, ours, "draft_only-noprior-nobrief-noex", T.Budget(), prior=NoPrior())
    assert len(ours.calls) == 2 and r["draft"]["A"] == 1 and r["draft"]["rounds"][0]["label_only"] is True
    assert [m.text for m in ours.calls[1].messages] == [m.text for m in direct.calls[1].messages]
    assert ours.calls[1].fingerprint() == direct.calls[1].fingerprint()
    assert label_only(s.drawing(0), s.circuit)["share"] == 1.0 and s.versions[0].deliverable
    sc = D.score_version(s, s.versions[0])
    assert sc["parts"]["label_only"] == -D.LABEL_ONLY_PENALTY and sc["arrangement"]["must_fix"] is True
    assert D.score_version(s, s.versions[1])["parts"]["label_only"] == 0.0

    for arm in ("draft_only-noprior-nobrief-noex-nocheck", "draft_only-noprior-nobrief-noex-norepair"):
        c = ScriptedClient([_reply(grid), _reply(good)])
        r = D.run_fixed(_session(tmp_path, arm), c, arm, T.Budget(), prior=NoPrior())
        assert len(c.calls) == 1 and r["draft"]["A"] == 0 and r["deliverable"]
    assert D.canonical_arm("llm_draft_loop-nocheck-noprior") == "llm_draft_loop-noprior-nocheck"


def test_a_failing_label_only_draft_carries_the_finding_in_its_feedback(tmp_path, sch, grid_sch):
    from n2s.baselines import llm_direct7
    from n2s.studio.brief import house_rules

    good, _bad = sch
    grid, _same = grid_sch
    broken = grid.replace("name=XM1", "name=XM9")                       # a wrong device name: fails the gate
    direct = ScriptedClient([_reply(broken), _reply(good)])
    llm_direct7.run(DECK, tmp_path / "direct", direct, house_rules(), rounds=2, name=PID, render=False)
    ours = ScriptedClient([_reply(broken), _reply(good)])
    D.run_fixed(_session(tmp_path, "ours"), ours, "draft_only-noprior-nobrief-noex", T.Budget(), prior=NoPrior())
    for c in (direct, ours):
        fb = c.calls[1].messages[-1].text
        assert "It is not yet correct" in fb and '"arrangement": ["' in fb and "only through net labels" in fb
    assert ours.calls[1].fingerprint() == direct.calls[1].fingerprint()


def test_the_look_request_carries_the_arrangement_checks(tmp_path, fake_ops, sch, grid_sch):
    """The look -> fix request lists the version's arrangement findings before '# Your task', with operations that
    can act on that version (the draft: the editor's flip; a pinned plan: orient); each round records them; -nocheck
    sends the request as before R3."""
    _good, _bad = sch
    _grid, same = grid_sch
    look = _look([{"op": "label_net", "net": "vO1"}], True)
    s = _session(tmp_path, "loop")
    c = ScriptedClient([_reply(same), look])
    r = D.run_fixed(s, c, "llm_draft_loop-nomirror", T.Budget(), prior=NoPrior())
    req = c.calls[1].messages[0].text
    arr = r["rounds"][0]["arrangement"]
    [f] = [x for x in arr["findings"] if x["code"] == "mirror_same_side"]
    assert f["devices"] == ["XM1", "XM2"] and "# Arrangement checks\n" in req
    assert req.index("# Arrangement checks") < req.index("# Your task")
    assert P.ARRANGEMENT_OPS[arr["mode"]] in req and "XM1 and XM2 share source/drain net n1" in req
    if arr["mode"] == "draft":
        assert f["ops"] == [{"op": "flip", "dev": "XM2"}] and "editor op flip XM2" in req
    else:
        assert f["ops"] == [{"op": "orient", "dev": "XM2", "gate": "R"}] and "orient XM2 gate R" in req
    assert r["n_look_ops_applied"] == 1 and r["rounds"][0]["n_applied"] == 1
    c2 = ScriptedClient([_reply(same), look])
    r2 = D.run_fixed(_session(tmp_path, "nocheck"), c2, "llm_draft_loop-nomirror-nocheck", T.Budget(),
                     prior=NoPrior())
    req2 = c2.calls[1].messages[0].text
    assert "# Arrangement checks" not in req2 and "arrangement" not in r2["rounds"][0]
    assert r2["config"]["arrangement_checks"] is False and r["config"]["arrangement_checks"] is True
    # without findings the section is empty: the request is the one before R3
    assert P.LOOK_REQUEST.format(round=1, rounds=2, version=0, shown="x", arrangement="", ops="o") == \
        P.LOOK_REQUEST.replace("{arrangement}", "").format(round=1, rounds=2, version=0, shown="x", ops="o")


def test_plan_ops_act_on_the_findings_of_a_pinned_b(tmp_path, grid_sch):
    """The suggested operations work on a pinned candidate B (real operations module): orient for a mirror finding,
    place in the drawn grid for a prior conflict (a pinned plan refuses relate, so the finding never suggests it)."""
    from n2s.drawing import orientation_descriptor
    from n2s.studio import ops as O
    from n2s.studio.arrangecheck import _grid, findings, plan_mode

    _grid_s, same = grid_sch
    s = _session(tmp_path, "pinned")
    wb = T.Workbench(s, T.Budget(), prior=NoPrior())
    a = wb.import_sch(_write(tmp_path / "same.sch", same), "draft0")
    plan, _ = sanitize_plan(s, plan_from_drawing(s.drawing(a.idx), s.circuit, pin=True))
    b = wb.draw_plan(plan, "draftB", parent=a.idx)
    assert b.deliverable and b.plan.get("pin")
    mode, grid = plan_mode(s, b.idx)
    assert mode == "pinned" and grid

    class Pred:                                    # IQ above XM1 with p 0.9 (the drawing has it below)
        def predict_pairs(self, c, st=None):
            return [("IQ", "XM1", [0.1, 0.8, 0.1], [0.9, 0.05, 0.05])]

    r = findings(s.drawing(b.idx), s.circuit, mode=mode, grid=grid, pred=Pred().predict_pairs(s.circuit))
    mf = [f for f in r["findings"] if f["code"] == "mirror_same_side"]
    [pc] = [f for f in r["findings"] if f["code"] == "prior_conflict"]
    assert mf and pc["ops"][0]["op"] == "place" and pc["evidence"]["want"] == "above"
    ops = [o for f in mf for o in f["ops"]] + pc["ops"]
    v, res = O.apply_ops(s, b.idx, ops)
    assert all(x["status"] == "applied" for x in res), res
    assert v.deliverable and v.parent == b.idx and v.plan.get("pin")
    dr = s.drawing(v.idx)
    for o in ops:
        if o["op"] == "orient":
            assert orientation_descriptor(dr.devices[o["dev"]])["gate"] == o["gate"]
    g = _grid(dr, s.circuit)
    assert g["IQ"][0] < g["XM1"][0]                     # IQ now drawn above XM1, as the prior asked
    # the soft relation a non-pinned plan would take is refused on the pinned one
    _v, res = O.apply_ops(s, b.idx, [{"op": "relate", "a": "IQ", "rel": "above", "b": "XM1"}])
    assert res[0]["status"] == "refused" and "pinned" in res[0]["reason"]


# ============================================================================================ merge review (r7-llm)
def test_matched_controls_take_their_count_from_a_usable_current_source_record(tmp_path):
    """Merge review finding 4: prior_bon~<arm> / draft_random_fix / random_edits read their count from the source
    arm's last record whatever its code version or failure, and --resume kept a control after its source was re-run.
    The source record must be of the run's code version without infra_error or error; the control names it
    (matched_source) and --resume / analyze7 notice when it is no longer the source's last record."""
    rs = _load_script("run_studio")
    an = _load_script("analyze7")
    root = tmp_path / "runs"
    (root / "dev").mkdir(parents=True)
    loop = root / "dev" / "llm_draft_loop.jsonl"
    code = {"code_version": "abc", "dirty": False}

    def add(**r):
        with loop.open("a") as fh:
            fh.write(json.dumps({"pair": PID, "arm": "llm_draft_loop", **r}) + "\n")

    add(code_version="abc", n_candidates=1, n_look_ops_applied=0, infra_error="look1: cache miss")
    for arm in ("prior_bon~llm_draft_loop", "draft_random_fix"):
        rec = rs.run_pair(PID, arm, "dev", root, prior=NoPrior(), code=dict(code))[0]
        assert "has infra_error" in rec["error"] and "matched_source" not in rec, arm
    add(code_version="old000", n_candidates=6, n_look_ops_applied=4, sha="s0", time=10.0)
    assert "of code version old000, not abc" in rs.run_pair(PID, "prior_bon~llm_draft_loop", "dev", root,
                                                             prior=NoPrior(), code=dict(code))[0]["error"]
    assert rs.matched_k(root, "dev", PID, "llm_draft_loop") == 6                      # unchecked without a version
    assert rs.matched_k(root, "dev", PID, "llm_draft_loop", "abc") is None
    add(code_version="abc", n_candidates=3, n_look_ops_applied=2, sha="s1", time=11.0)
    bon = rs.run_pair(PID, "prior_bon~llm_draft_loop", "dev", root, prior=NoPrior(), code=dict(code))[0]
    assert bon["driver_arm"] == "prior_bon3" and len(bon["candidates"]) == 3
    src = [json.loads(x) for x in loop.read_text().splitlines()][-1]
    assert bon["matched_source"] == {"arm": "llm_draft_loop", "code_version": "abc", "record": rs.record_key(src),
                                     "count": 3}
    assert rs.record_key(src) == an.record_key(src)
    (root / "dev" / "prior_bon~llm_draft_loop.jsonl").write_text(json.dumps(bon, default=str) + "\n")
    info = rs.resolve_arm("prior_bon~llm_draft_loop")
    assert rs.resume_done(root, "dev", info, "abc") == {PID}
    data = {"prior_bon~llm_draft_loop": an.load("dev", "prior_bon~llm_draft_loop", root)}
    assert an.control_problems(data, "dev", root) == []
    # an offline re-score keeps the record key (fidelity fields are not part of it)
    assert rs.record_key({**src, "df_named": {"DF_X": 0.5}, "rescore": {}}) == rs.record_key(src)
    # the source is re-run: the control is no longer done on --resume, and analyze7 refuses it
    add(code_version="abc", n_candidates=5, n_look_ops_applied=1, sha="s2", time=12.0)
    assert rs.resume_done(root, "dev", info, "abc") == set()
    [msg] = an.control_problems(data, "dev", root)
    assert "matched to an earlier llm_draft_loop record (count 3)" in msg
    # a control that failed for want of a source is never done on --resume
    (root / "dev" / "random_edits.jsonl").write_text(json.dumps(
        {"pair": PID, "arm": "random_edits", "code_version": "abc", "error": "ValueError: no llm_plan record"}) + "\n")
    assert rs.resume_done(root, "dev", rs.resolve_arm("random_edits"), "abc") == set()
    assert rs.resume_done(root, "dev", rs.resolve_arm("random_edits"), "abc", n_edits=2) == {PID}   # fixed count
    # records from before matched_source cannot be checked: named
    old = {"x": {PID: {"pair": PID, "k_from": "n_candidates of llm_draft_loop"}}}
    assert "before matched_source" in an.control_problems(old, "dev", root)[0]


C_ARMS_REAL = D.C_ARMS


@pytest.mark.parametrize("dname", ["draft_only", "draft_plan_only"])
def test_derived_configs_say_what_their_standalone_runs_say(tmp_path, fake_ops, sch, monkeypatch, dname):
    """Merge review finding 11: draft_only@llm_draft_loop and draft_plan_only@llm_draft_loop inherited the loop's
    exemplar_copy / c_policy / c_gate (and draft_only@ its mirror policy), which their standalone records do not
    have: two records of one delivered candidate described different configurations."""
    monkeypatch.setattr(D, "C_ARMS", C_ARMS_REAL)           # C drawn by the loop, as by default
    good, _bad = sch
    rs = _load_script("run_studio")
    root = tmp_path / "runs"
    code = {"code_version": "abc"}
    recs = rs.run_pair(PID, "llm_draft_loop", "dev", root, prior=NoPrior(), code=code,
                       client_factory=lambda: ScriptedClient([_reply(good), _look([], True)]))
    # round 8: no candidate C by default (the loop's own config says so too)
    assert recs[0]["config"]["exemplar_copy"] is False and recs[0]["config"]["c_policy"] is None
    der = next(r for r in recs if r.get("base_arm") == dname)["config"]
    alone = rs.run_pair(PID, dname, "dev", root, prior=NoPrior(), code=code,
                        client_factory=lambda: ScriptedClient([_reply(good)]))[0]["config"]
    for key in ("exemplar_copy", "c_policy", "mirror", "realise", "plan_attached", "look_rounds", "look_kinds",
                "selection", "prior_in_selection"):
        assert der.get(key) == alone.get(key), (key, der.get(key), alone.get(key))
    assert der.get("c_gate") is None and "c_gate" not in alone
    # one delivered candidate, no selection score: the standalone record says so too (it said "learned")
    assert alone["selection"] == D.NO_SELECTION[dname] == rs.DERIVED_CONFIG[dname]["selection"]
    assert alone["prior_in_selection"] is False


# ============================================================================================== K3' / K4' (round 8)
def _reads(table):
    """A readability stand-in: version idx -> (crossings, bends)."""
    def read(s, idx):
        c, b = table[idx]
        return {"version": idx, "crossings": c, "bends": b, "crossing_at": [{"nets": ["vO1", "vO2"], "at": [10, 20]}]
                if c else [], "bends_by_net": {"vO1": b} if b else {}}
    return read


def test_guard_and_acceptance_rules():
    r = lambda c, b: {"crossings": c, "bends": b}
    assert D.reads_no_worse(r(1, 5), r(1, 5)) and D.reads_no_worse(r(0, 4), r(1, 5))
    assert not D.reads_no_worse(r(2, 3), r(1, 5)) and not D.reads_no_worse(r(0, 6), r(1, 5))
    # B' is delivered unless it has more crossings than A or more than 1.5 A + 2 bends
    assert D.guard_admits(r(1, 8), r(1, 4)) and not D.guard_admits(r(1, 9), r(1, 4))
    assert not D.guard_admits(r(2, 0), r(1, 10)) and D.guard_admits(r(0, 2), r(0, 0))
    assert (D.GUARD_BEND_RATIO, D.GUARD_BEND_SLACK) == (1.5, 2)          # fixed on dev before any val read
    with pytest.raises(ValueError, match="contradict"):
        D._parse_arm("llm_draft_loop-nosel-learnsel")
    with pytest.raises(ValueError, match="loop arms"):
        D._parse_arm("llm_draft-openloop")
    with pytest.raises(ValueError, match="fixed candidate"):
        D._parse_arm("draft_only-learnsel")


def test_the_loop_works_on_b_shows_the_wiring_and_keeps_only_rounds_that_read_no_worse(tmp_path, fake_ops, sch,
                                                                                        monkeypatch):
    good, _bad = sch
    monkeypatch.setattr(D, "readability", _reads({0: (0, 4), 1: (0, 5), 2: (2, 9), 3: (0, 3)}))
    s = _session(tmp_path, "verified")
    c = ScriptedClient([_reply(good), _look([{"op": "label_net", "net": "vO1"}], False),
                        _look([{"op": "label_net", "net": "vO2"}], True)])
    r = D.run_fixed(s, c, "llm_draft_loop", T.Budget(), prior=NoPrior())
    assert [v.tag for v in s.versions] == ["draft0", "draftB", "ops", "ops"] and len(c.calls) == 3
    assert r["selection"]["how"] == "guard" and r["selection"]["winner"] == "B"         # 0 <= 0, 5 <= 1.5 * 4 + 2
    assert r["selection"]["readability"] == {"A": {"crossings": 0, "bends": 4}, "B": {"crossings": 0, "bends": 5}}
    assert r["loop_base"] == 1 and r["config"]["look_verify"] is True and r["config"]["look_wiring"] is True
    first, second = c.calls[1].messages[0].text, c.calls[2].messages[0].text
    assert "# Wiring (measured on the saved file)" in first and "Crossings of different nets: 0" in first
    assert "Bends: 5 (most: vO1 5)" in first and "A round is kept only when" in first
    # round 1 read worse: undone, the review goes on from B and the next request says why
    r1, r2 = r["rounds"]
    assert r1["version"] == 2 and r1["kept"] is False and "crossings 0 -> 2, bends 5 -> 9" in r1["rejected"]
    assert r["loop_rejected"] == [2] and s.versions[3].parent == 1
    assert "Round 1 was not kept: your operations made v2, which reads worse (crossings 0 -> 2, bends 5 -> 9)" \
        in second and "Review round 2 of 2. Below is version v1" in second
    assert r2["kept"] is True and r2["readability"] == {"before": {"crossings": 0, "bends": 5},
                                                         "after": {"crossings": 0, "bends": 3}}
    # the last kept version faces the guard against A and is delivered
    assert r["selected"] == 3 and r["final_guard"]["admitted"] is True and "guard against A" in \
        r["final_selection"]["how"]
    assert r["derived"]["llm_draft"]["version"] == 1 and r["derived"]["draft_plan_only"]["version"] == 1


def test_the_guard_delivers_the_draft_when_b_still_reads_worse(tmp_path, fake_ops, sch, monkeypatch):
    good, _bad = sch
    monkeypatch.setattr(D, "readability", _reads({0: (0, 4), 1: (3, 5)}))
    s = _session(tmp_path, "guard_a")
    r = D.run_fixed(s, ScriptedClient([_reply(good), _look([], True)]), "llm_draft_loop", T.Budget(), prior=NoPrior())
    assert r["selection"]["winner"] == "A" and r["derived"]["llm_draft"]["version"] == 0
    assert r["loop_base"] == 1                                   # the loop still works on B, to repair what reads worse
    assert r["selected"] == 0 and r["final_guard"]["admitted"] is False
    assert r["final_selection"]["how"].endswith("A (B's lineage reads worse)")
    # -nosel: no guard, B is delivered
    s = _session(tmp_path, "guard_nosel")
    r = D.run_fixed(s, ScriptedClient([_reply(good), _look([], True)]), "llm_draft_loop-nosel", T.Budget(),
                    prior=NoPrior())
    assert r["selected"] == 1 and "final_guard" not in r


def test_openloop_keeps_every_round_and_the_random_control_verifies(tmp_path, fake_ops, sch, monkeypatch):
    good, _bad = sch
    monkeypatch.setattr(D, "readability", _reads({0: (0, 4), 1: (0, 5), 2: (2, 9), 3: (2, 12)}))
    s = _session(tmp_path, "open")
    c = ScriptedClient([_reply(good), _look([{"op": "label_net", "net": "vO1"}], False),
                        _look([{"op": "label_net", "net": "vO2"}], True)])
    r = D.run_fixed(s, c, "llm_draft_loop-openloop", T.Budget(), prior=NoPrior())
    assert r["config"]["look_verify"] is False and "kept" not in r["rounds"][0] and s.versions[3].parent == 2
    first = c.calls[1].messages[0].text
    assert "# Wiring (measured on the saved file)" in first and "A round is kept only when" not in first
    assert r["selected"] == 0 and r["final_guard"]["admitted"] is False       # (2, 12) vs A (0, 4): the guard says A
    # the matched random control under the same acceptance: a version that reads worse is not kept
    monkeypatch.setattr(D, "readability", _reads({0: (0, 4), 1: (0, 5), 2: (1, 5)}))
    s = _session(tmp_path, "rnd_verified")
    r = D.run_fixed(s, ScriptedClient([_reply(good)]), "draft_random_fix", T.Budget(), prior=NoPrior(), n_edits=1,
                    seed=0)
    assert r["random_fix"]["verify"] is True and r["loop_base"] == 1
    made = [v.idx for v in s.versions if v.idx > 1]
    if made:                                               # the fake applies label_net / relate ops only
        assert r["random_fix"]["rejected"][0]["version"] == made[0] and r["random_fix"]["last"] == 1
        assert r["selected"] == 1


def test_draft_plans_keep_their_label_nets_as_labels_and_lpfirst_turns_it_off(tmp_path, fake_ops, sch):
    """K2 fix (round 8): a pinned draft plan asks for label_pitch "keep"; -lpfirst draws B as before."""
    good, _bad = sch
    s = _session(tmp_path, "keep")
    r = D.run_fixed(s, ScriptedClient([_reply(good)]), "llm_draft", T.Budget(), prior=NoPrior())
    assert r["draft"]["plan"]["label_pitch"] == "keep" and s.versions[1].plan["label_pitch"] == "keep"
    assert plan_from_drawing(s.drawing(0), s.circuit).get("label_pitch") is None      # only pinned (draft) plans
    s2 = _session(tmp_path, "first")
    r2 = D.run_fixed(s2, ScriptedClient([_reply(good)]), "llm_draft-lpfirst", T.Budget(), prior=NoPrior())
    assert "label_pitch" not in r2["draft"]["plan"] and r2["config"]["knobs"] == ["lpfirst"]
    with pytest.raises(ValueError, match="draws no candidate B"):
        D._parse_arm("draft_only-lpfirst")
