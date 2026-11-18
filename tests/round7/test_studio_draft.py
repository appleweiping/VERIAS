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
    try:                                    # the real readback, when the module (developed in parallel) imports
        import importlib

        real = importlib.import_module("n2s.studio.ops")
        m.annotate_adherence, m.adherence = real.annotate_adherence, real.adherence
    except Exception:  # noqa: BLE001
        pass
    return m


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
    r = D.run_fixed(s, c, "llm_draft_loop", T.Budget(), prior=NoPrior())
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
    assert {x["arm"] for x in dv.values()} == set(D.DRAFT_ARMS)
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
    from n2s.baselines.llm_direct7 import XSCHEM_FORMAT, instance_attributes, symbol_table
    from n2s.studio.brief import house_rules

    good, _bad = sch
    full = ScriptedClient([_reply(good)])
    rf = D.run_fixed(_session(tmp_path, "full"), full, "draft_only", T.Budget(), prior=NoPrior())
    bare = ScriptedClient([_reply(good)])
    sb = _session(tmp_path, "bare")
    rb = D.run_fixed(sb, bare, "draft_only-noprior-norules-nobrief-noex", T.Budget(), prior=NoPrior())
    uf, ub = full.calls[0].messages[0].text, bare.calls[0].messages[0].text
    rules_line = house_rules().strip().splitlines()[0]
    for hdr in ("# House rules", "# Analysis brief", "# Hints: the learned layout prior", "# Exemplars"):
        assert hdr in uf and hdr not in ub
    assert rules_line in uf and rules_line not in ub and rules_line not in bare.calls[0].system
    assert "confidence" in uf and "(confidence" not in ub                       # the prior's decisions as hints
    assert full.calls[0].system == bare.calls[0].system == P.DRAFT_SYSTEM
    # without context the request is the direct baseline's mechanics verbatim (only its house rules are absent)
    c = sb.circuit
    assert ub == (f"Netlist (SPICE; the cell is the last .subckt):\n{DECK}\n\n{symbol_table()}\n\n"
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
    # -norealise: no B; the loop runs on A, and a plan op on A re-realises the draft's plan (not an empty plan)
    s = _session(tmp_path, "norealise")
    r = D.run_fixed(s, ScriptedClient([_reply(good), _look([{"op": "label_net", "net": "vO2"}], True)]),
                    "llm_draft_loop-norealise", T.Budget(), prior=NoPrior())
    assert [v.tag for v in s.versions] == ["draft0", "ops"] and r["config"]["realise"] is False
    assert "draft_plan_only" not in r["derived"] and r["derived"]["llm_draft"]["version"] == 0
    assert s.versions[1].parent == 0 and _rows_cols(s.versions[1].plan) == _rows_cols(DRAFT_PLAN)
    assert s.versions[1].plan["label_nets"] == ["vO2"] and r["derived"]["llm_draft"]["arm"] == "llm_draft-norealise"
    # -nosel: B whenever it is deliverable, whatever the selection score says; the loop: last deliverable version
    s = _session(tmp_path, "nosel")
    r = D.run_fixed(s, ScriptedClient([_reply(good), _look([{"op": "label_net", "net": "vO2"}], True)]),
                    "llm_draft_loop-nosel", T.Budget(), prior=NoPrior())
    assert r["selection"]["how"] == "fixed" and r["selection"]["version"] == 1 == r["derived"]["llm_draft"]["version"]
    assert set(r["selection"]["candidates"]) == {"A", "B"}                       # the scores are still recorded
    last = max(v.idx for v in s.versions if v.deliverable)
    assert r["selected"] == last and r["final_selection"]["how"].startswith("fixed")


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
    assert [r["arm"] for r in recs] == ["llm_draft_loop", "draft_only", "draft_plan_only", "llm_draft"]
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
    der = {r["arm"]: r for r in recs[1:]}
    assert all(r["derived_from"] == "llm_draft_loop" for r in der.values())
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
    assert rnd["n_edits_from"] == "llm plan record" and rnd["n_edits"] == 1 and rnd["calls"] == 0
    bon = rs.run_pair(PID, "prior_bon2", "dev", root, prior=NoPrior())[0]
    assert bon["arm"] == "prior_bon2" and len(bon["candidates"]) == 2 and bon["calls"] == 0 and bon["deliverable"]
    assert bon["profile"] is None and isinstance(bon["df_named"]["DF_X"], float)


def test_selection_penalises_the_engines_all_labels_fallback(tmp_path, sch):
    from n2s.engine7 import PITCH_LADDER

    good, _bad = sch
    s = _session(tmp_path, "fallback")
    D.run_fixed(s, ScriptedClient([_reply(good)]), "llm_draft", T.Budget(), prior=NoPrior())
    a, b = s.versions
    ra = D.score_version(s, a)
    assert ra["parts"]["fallback"] is None and D.score_version(s, b)["parts"]["fallback"] == 0.0
    b.rung = len(PITCH_LADDER) + 1                     # as if the engine had needed its all-labels rung
    rb = D.score_version(s, b)
    assert rb["parts"]["fallback"] == -D.FALLBACK_PENALTY and D.label_fallback(s, b) is True
    assert D.select_version(s, record=False).idx == (0 if ra["score"] > rb["score"] else 1) == 0
