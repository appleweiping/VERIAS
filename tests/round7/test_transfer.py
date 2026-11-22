"""Candidate C (LLM_SPEC.md R1): the exemplar transfer (n2s.transfer: device matcher, net map, re-keyed pinned plan,
gate), the C policies of the draft arms, their derived arms llm_draft+C / llm_draft+C_learned, and the LLM-free arm
exemplar_copy. Deterministic, offline, no model calls (scripted replies; the dev pair ar-4369, whose top exemplar
is ag-71 at sim 0.672)."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s import transfer as TR
from n2s.bench7 import load_design
from n2s.model import ScriptedClient
from n2s.recognize import recognize
from n2s.studio import drivers as D
from n2s.studio import tools as T
from n2s.studio.draft import plan_from_drawing
from n2s.studio.session import Session

PID = "ar-4369"
BENCH = ROOT / "data/external/r7_bench"
DECK = (BENCH / PID / "input.sp").read_text()
DRAFT_PLAN = {"rows": {"RD1": 0, "RL": 0, "RD2": 0, "XM1": 1, "XM2": 1, "IQ": 2},
              "cols": {"RD1": 0, "XM1": 0, "RL": 1, "IQ": 1, "RD2": 2, "XM2": 2}}
# a fully differential stage (query) and an isomorphic exemplar whose load numbering runs against its input numbering
# (MP3 hangs on MN2's drain): the name terms alone cross the two halves
QUERY = """.subckt q VDD VSS i1 i2 o1 o2 b bn
M1 o1 i1 t VSS nfet
M2 o2 i2 t VSS nfet
M3 o1 b VDD VDD pfet
M4 o2 b VDD VDD pfet
M5 t bn VSS VSS nfet
.ends q
.end
"""
EXEMPLAR = """.subckt e VDD VSS inp inn n1 n2 pb nb
MN1 n1 inp tail VSS nfet
MN2 n2 inn tail VSS nfet
MP3 n2 pb VDD VDD pfet
MP4 n1 pb VDD VDD pfet
MN5 tail nb VSS VSS nfet
.ends e
.end
"""


class NoPrior:
    """No predict_pairs: the proposal from the dev statistics only, no prior term in the selection score."""


def _reply(text):
    return json.dumps({"sch": text, "notes": "differential pair, loads on top, tail below"})


def _look(ops, done):
    return json.dumps({"ops": ops, "done": done, "notes": "look"})


def _session(tmp_path, name, pid=PID, render=False):
    return Session((BENCH / pid / "input.sp").read_text(), tmp_path / name, pid, render=render)


def _load_script(name):
    spec = importlib.util.spec_from_file_location(f"r7_{name}", ROOT / "scripts/r7" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def good_sch(tmp_path_factory):
    """A correct draft of ar-4369 (the draft arrangement realised by the engine, written by our xschem writer)."""
    from n2s.engine7 import realize_plan
    from n2s.io import xschem as XS

    d = tmp_path_factory.mktemp("c_draft")
    s = Session(DECK, d / "gen", PID, render=False)
    r = realize_plan(s.circuit, DRAFT_PLAN, time_limit=5.0, seed=0, st=s.st)
    return Path(XS.write_xschem(r.drawing, d / "good.sch", circuit=s.circuit)).read_text()


def _renamed(c_text: str, dev: dict, net: dict) -> str:
    """The deck with devices and nets renamed (whole tokens)."""
    out = []
    for line in c_text.splitlines():
        toks = line.split()
        if toks and not toks[0].startswith(".") and not toks[0].startswith("*"):
            toks = [dev.get(toks[0], toks[0])] + [net.get(t, t) for t in toks[1:]]
        elif toks and toks[0] == ".subckt":
            toks = toks[:2] + [net.get(t, t) for t in toks[2:]]
        out.append(" ".join(toks))
    return "\n".join(out) + "\n"


def _is_isomorphism(cq, ce, dmap, nm) -> bool:
    """Every matched device has the same kind and its pins sit on corresponding nets (MOS d/s and the two ends of a
    passive in either order)."""
    be = {d.name: d for d in ce.devices}
    for d in cq.devices:
        e = be[dmap[d.name]]
        if e.kind != d.kind:
            return False
        roles = [r for r in d.pins if r != "b"]
        straight = all(nm.get(e.pins[r]) == d.pins[r] for r in roles)
        sw = {"d": "s", "s": "d", "p": "n", "n": "p"}
        crossed = all(nm.get(e.pins[sw.get(r, r)]) == d.pins[r] for r in roles)
        if not (straight or crossed):
            return False
    return True


# ============================================================================================== the matcher
def test_match_recovers_a_renamed_copy_as_an_isomorphism():
    c = load_design(DECK, PID, flatten=False)
    dev = {"XM1": "XQA", "XM2": "XQB", "RD1": "RX7", "RD2": "RX3", "RL": "RX9", "IQ": "IB0"}
    net = {"v1": "inA", "v2": "inB", "vO1": "oA", "vO2": "oB", "n1": "nt"}
    q = load_design(_renamed(DECK, dev, net), "q", flatten=False)
    for tiebreak in (False, True):
        dmap, sc = TR.match(q, c, tiebreak=tiebreak)
        assert len(dmap) == 6 and set(dmap.values()) == {d.name for d in c.devices}
        assert _is_isomorphism(q, c, dmap, TR.net_map(q, c, dmap))
        assert all(isinstance(v, float) for v in sc.values())
    # kinds of incompatible classes are never matched
    assert TR.kind_class("npn") == TR.kind_class("nmos") == "ntr" and TR.kind_class("res") != TR.kind_class("cap")


def test_symmetric_devices_follow_the_querys_own_halves_and_pairs():
    q = load_design(QUERY, "q", flatten=False)
    e = load_design(EXEMPLAR, "e", flatten=False)
    proto, _ = TR.match(q, e, tiebreak=False)                 # the lens prototype: the names cross the halves
    nm0 = TR.net_map(q, e, proto)
    assert not _is_isomorphism(q, e, proto, nm0)
    det: dict = {}
    m, _ = TR.match(q, e, tiebreak=True, detail=det)
    assert det["coherence_swaps"] >= 1 and _is_isomorphism(q, e, m, TR.net_map(q, e, m))
    drain = {d.name: d.pins["d"] for d in e.devices}
    assert drain[m["M1"]] == drain[m["M3"]] and drain[m["M2"]] == drain[m["M4"]]   # each load on its own input
    assert {m["M1"], m["M2"]} == {"MN1", "MN2"} and m["M5"] == "MN5"            # the pair onto the exemplar's pair
    assert frozenset((m["M1"], m["M2"])) in TR.own_pairs(recognize(e))
    # the loads stay loads and the tail stays the tail (a name match can no longer outweigh a structural difference:
    # match keeps the name-free assignment when it is more coherent; next test)
    assert all(q_.startswith("M3") or q_.startswith("M4") for q_, x in m.items() if x.startswith("MP"))


def test_names_never_split_a_structure_the_name_free_map_keeps_whole():
    """Review r7-llm, ar-4585 -> ar-3583 (gated, sim 0.646): with names in the Hungarian score the exact names map
    XQ1 / XQ2 (both on collector vO1) onto the exemplar's two branches and each collector resistor onto the other
    branch. The name-free assignment keeps every branch whole and has the higher reference-free coherence, so it is
    the map kept."""
    cq = load_design((BENCH / "ar-4585" / "input.sp").read_text(), "ar-4585", flatten=False)
    ce = load_design((BENCH / "ar-3583" / "input.sp").read_text(), "ar-3583", flatten=False)
    proto, _ = TR.match(cq, ce, tiebreak=False)
    assert proto["XQ1"] == "XQ1" and proto["XQ2"] == "XQ2"                # the names cross the branches
    det: dict = {}
    m, _ = TR.match(cq, ce, detail=det)
    assert det["variant"] == "name_free" and det["coherence"]["name_free"] > det["coherence"]["names"]
    be = {d.name: d for d in ce.devices}

    def one_net(qdevs):                                    # the images of one query branch share an exemplar net
        nets = [set(be[m[x]].pins.values()) - {"VCC", "VSS"} for x in qdevs if x in m]
        return len(nets) >= 2 and set.intersection(*nets)
    assert one_net(("RC1", "XQ1", "XQ2")) and one_net(("RC2", "XQR"))
    # the named map is kept when the two are equally coherent (a renamed copy: test above, names on a tie)
    q = load_design(QUERY, "q", flatten=False)
    e = load_design(EXEMPLAR, "e", flatten=False)
    d2: dict = {}
    TR.match(q, e, detail=d2)
    assert d2["coherence"]["names"] >= d2["coherence"]["name_free"] and d2["variant"] == "names"


def test_a_copy_with_reversed_names_is_matched_as_an_isomorphism():
    """Review r7-llm: dev i2n-2078 transferred onto itself with each kind's names reversed. Its two capacitors differ
    in structure only slightly (5.700 vs 5.679), so the name-rank term flipped them and the coherence step (exact
    ties only) never repaired it; the name-free map is an isomorphism and is kept."""
    deck = (BENCH / "i2n-2078" / "input.sp").read_text()
    ce = load_design(deck, "i2n-2078", flatten=False)
    q = load_design(deck, "i2n-2078", flatten=False)
    byk: dict = {}
    for d in q.devices:
        byk.setdefault(d.kind, []).append(d)
    for ds in byk.values():
        names = sorted(d.name for d in ds)
        rev = dict(zip(names, reversed(names)))
        for d in ds:
            d.name = rev[d.name]
    proto, _ = TR.match(q, ce, tiebreak=False)
    assert not _is_isomorphism(q, ce, proto, TR.net_map(q, ce, proto))
    m, _ = TR.match(q, ce)
    assert len(m) == len(q.devices) and _is_isomorphism(q, ce, m, TR.net_map(q, ce, m))


def test_transfer_plan_wires_the_querys_auto_named_internal_nets():
    """Review r7-llm (R4 for C): an exemplar label net mapped onto a query net with an auto-generated name (n8, n10,
    n11 in ag-2456 from ag-2455) is wired, not labelled, as in B / B' and in the transferred grid of the request."""
    from n2s.studio.brief import net_class

    cq = load_design((BENCH / "ag-2456" / "input.sp").read_text(), "ag-2456", flatten=False)
    ce, eref = TR.load_exemplar("ag-2455")
    plan, info = TR.transfer_plan(cq, ce, eref)
    nm = TR.net_map(cq, ce, info["dmap"])
    eplan = plan_from_drawing(eref, ce, pin=True)
    mapped = {nm[n] for n in eplan["label_nets"] if n in nm}
    assert {"n8", "n10", "n11"} <= {x for x in mapped if net_class(x) == "internal"}
    assert plan["label_nets"] and not [x for x in plan["label_nets"] if net_class(x) == "internal"]
    assert set(plan["label_nets"]) == {x for x in mapped if net_class(x) != "internal" and x in set(cq.nets())} - \
        {x for x in mapped if TR.net_class(x) in ("gnd", "vdd")}


def test_transfer_plan_of_a_renamed_exemplar_is_its_own_official_plan(tmp_path):
    ce, eref = TR.load_exemplar("ag-71")
    eplan = plan_from_drawing(eref, ce, pin=True)
    dev = {d.name: f"{d.name[0]}Z{i}" for i, d in enumerate(ce.devices)}     # same SPICE prefix, new name
    deck = (BENCH / "ag-71" / "input.sp").read_text()
    nets = {n: f"w{i}" for i, n in enumerate(sorted(ce.nets())) if n not in (ce.ports or []) and
            not n.lower().startswith(("vdd", "vss", "gnd")) and n != "0"}
    cq = load_design(_renamed(deck, dev, nets), "q", flatten=False)
    plan, info = TR.transfer_plan(cq, ce, eref)
    assert info["coverage"] == 1.0 and info["matched"] == len(ce.devices) and plan["pin"] is True
    inv = {q: e for q, e in info["dmap"].items()}
    assert _is_isomorphism(cq, ce, info["dmap"], TR.net_map(cq, ce, info["dmap"]))

    def part(m, key):                                       # ordered partitions in exemplar names
        return [sorted(inv[n] for n in m[key] if m[key][n] == k) for k in sorted(set(m[key].values()))]

    def epart(key):
        return [sorted(n for n in eplan[key] if eplan[key][n] == k) for k in sorted(set(eplan[key].values()))]
    assert part(plan, "rows") == epart("rows") and part(plan, "cols") == epart("cols")
    assert {inv[q]: o for q, o in plan["orient"].items()} == eplan["orient"]
    assert {inv[q]: a for q, a in plan["axis"].items()} == eplan["axis"]
    nmap = TR.net_map(cq, ce, info["dmap"])
    assert plan["label_nets"] == sorted(nmap[n] for n in eplan["label_nets"])
    # the plan is accepted by the workbench of the query
    s = Session(_renamed(deck, dev, nets), tmp_path / "q", "q", render=False)
    from n2s.studio.draft import sanitize_plan
    p2, dropped = sanitize_plan(s, plan)
    assert T.plan_problems(s, p2) == [] and p2["rows"] == plan["rows"]


def test_the_gate_and_the_dev_only_exemplar():
    c = load_design(DECK, PID, flatten=False)
    q = SimpleNamespace(circuit=c, name=PID)
    t = TR.exemplar_transfer(q)
    ex = t["exemplar"]
    assert t["gated"] and ex["id"] == "ag-71" and ex["sim"] == pytest.approx(0.672) and not ex["same_family"]
    assert t["match"]["coverage"] >= TR.C_MIN_COVERAGE and t["plan"]["pin"] is True and t["why"] is None
    assert set(t["dmap"]) <= {d.name for d in c.devices} and t["gate"] == {"min_sim": 0.6, "min_coverage": 0.5}
    lo = TR.exemplar_transfer(q, min_sim=0.9)
    assert not lo["gated"] and lo["plan"] is None and "sim 0.672 < 0.9" in lo["why"] and lo["match"] is None
    cov = TR.exemplar_transfer(q, min_coverage=1.01)
    assert not cov["gated"] and cov["plan"] is None and "coverage" in cov["why"]
    with pytest.raises(ValueError, match="not a dev exemplar"):
        TR.load_exemplar("ag-1019")                                            # a test pair


# ============================================================================================== policies
def _sc(version, score, deliverable=True):
    return {"version": version, "score": score if deliverable else None, "deliverable": deliverable}


def test_c_policies_pick_as_specified():
    a, b, c = _sc(1, -1.0), _sc(2, -0.5), _sc(3, -2.0)
    assert D.policy_pick({"A": a, "B": b, "C": c}, "prefer_c") == {"winner": "C", "version": 3}
    assert D.policy_pick({"A": a, "B": b, "C": c}, "learned") == {"winner": "B", "version": 2}
    nc = _sc(3, None, deliverable=False)
    assert D.policy_pick({"A": a, "B": b, "C": nc}, "prefer_c") == {"winner": "B", "version": 2}
    assert D.policy_pick({"A": a, "B": b}, "prefer_c") == D.policy_pick({"A": a, "B": b}, "learned")
    assert D.policy_pick({"A": a, "B": b, "C": c}, "learned", learned=False)["winner"] == "C"     # -nosel: C, B, A
    assert D.policy_pick({"A": a, "B": _sc(2, -0.5, False)}, "prefer_c", learned=False)["winner"] == "A"
    assert D.policy_pick({}, "prefer_c") == {"winner": None, "version": None}
    with pytest.raises(ValueError, match="unknown C policy"):
        D.policy_pick({"A": a}, "best")
    # the arms' own policy is the learned one (review r7-llm: prefer_c lost with context); prefer_c is the knob
    assert set(D.C_POLICIES) == set(D.C_DERIVED) == {"prefer_c", "learned"} and D.C_POLICY == "learned"


def test_knobs_and_derived_arms():
    # round 8: candidate C is drawn only with -copy (an exploration arm; C is not part of the method)
    assert D._parse_arm("llm_draft_loop-copy-copyprefer-noprior-learnsel") == ("llm_draft_loop", None,
                                                                       ("noprior", "copy", "copyprefer", "learnsel"))
    assert "copylearned" not in D.KNOBS                                   # the learned policy is the default
    assert D.canonical_arm("llm_draft-nocopy") == "llm_draft-nocopy" and "exemplar_copy" in D.ARMS
    assert "exemplar_copy" not in D.MODEL_ARMS
    for bad, msg in (("draft_only-nocopy", "apply to the arms that draw candidate C"),
                     ("llm_draft_loop-nocopy-copyprefer", "draws no candidate C"),
                     ("llm_draft_loop-copyprefer", "needs -copy"),
                     ("llm_draft-copy-copyprefer", "applies to the loop arms"),
                     ("exemplar_copy-nocopy", "apply to the draft arms"),
                     ("llm_draft-copy", "add -learnsel")):
        with pytest.raises(ValueError, match=msg):
            D._parse_arm(bad)
    assert D.derived_arms("llm_draft") == () and D.derived_arms("llm_draft", ("copy",)) == ("llm_draft+C",
                                                                                            "llm_draft+C_learned")
    assert D.derived_arms("llm_draft_loop", ("norealise",)) == ("draft_only", "llm_draft")
    assert D.derived_arms("llm_draft_loop", ("norealise", "copy")) == ("draft_only", "llm_draft", "llm_draft+C",
                                                                       "llm_draft+C_learned")
    assert D.derived_arms("llm_draft", ("nocopy",)) == () and D.derived_arms("draft_random_fix") == ()


# ============================================================================================== the draft arms
def test_llm_draft_draws_c_after_a_and_b_and_records_both_policies(tmp_path, good_sch):
    s = _session(tmp_path, "d")
    r = D.run_fixed(s, ScriptedClient([_reply(good_sch)]), "llm_draft-copy-learnsel", T.Budget(), prior=NoPrior())
    assert [v.tag for v in s.versions] == ["draft0", "draftB", "exemplarC"]
    A, B, C = r["draft"]["A"], r["draft"]["B"], r["draft"]["C"]
    assert (A, B, C) == (0, 1, 2)
    ec = r["exemplar_c"]
    assert ec["gated"] and ec["exemplar_id"] == "ag-71" and ec["sim"] == pytest.approx(0.672) and ec["version"] == 2
    assert ec["coverage"] >= 0.5 and ec["deliverable"] == s.versions[2].deliverable and ec["pin"]["pinned"]
    assert set(ec["dmap"]) <= {d.name for d in s.circuit.devices} and not ec["exemplar"]["same_family"]
    # C is the exemplar's plan, drawn pinned, by the framework (no model call, no drawing action of the budget)
    prov = {p["version"]: p for p in (json.loads(x) for x in (s.out / "provenance.jsonl").read_text().splitlines())}
    assert prov[2]["actor"] == "exemplar" and prov[2]["tool"] == "draw_plan" and \
        prov[2]["from"].startswith("exemplar ag-71")
    assert s.versions[2].plan["pin"] is True and s.versions[2].parent is None and r["budget_used"]["actions"] == 1
    assert r["n_model_calls"] == 1
    # llm_draft itself still delivers the A / B choice over two candidates
    assert r["selected"] == r["selection"]["version"] and r["selected"] in (A, B) and r["n_candidates"] == 2
    sel = r["selection_c"]
    assert sel["policy"] == "learned" and set(sel["candidates"]) == {"A", "B", "C"} and sel["C"] == 2
    assert sel["picks"]["prefer_c"]["winner"] == ("C" if s.versions[2].deliverable else r["selection"]["winner"])
    learned = max((k for k in ("A", "B", "C") if sel["candidates"][k]["deliverable"]),
                  key=lambda k: (sel["candidates"][k]["score"], -sel["candidates"][k]["version"]))
    assert sel["picks"]["learned"]["winner"] == learned
    dv = r["derived"]
    assert set(dv) == {"llm_draft+C", "llm_draft+C_learned"}
    assert dv["llm_draft+C"]["version"] == sel["picks"]["prefer_c"]["version"]
    assert dv["llm_draft+C_learned"]["version"] == sel["picks"]["learned"]["version"]
    assert dv["llm_draft+C"]["n_candidates"] == 3 and dv["llm_draft+C"]["spent"]["calls"] == 1
    lines = [json.loads(x) for x in (s.out / "selection.jsonl").read_text().splitlines()]
    assert [x["how"] for x in lines][:2] == ["draft_AB", "draft_ABC_learned"]
    assert r["config"]["exemplar_copy"] is True and r["config"]["c_gate"] == {"min_sim": 0.6, "min_coverage": 0.5}


def test_nocopy_is_the_arm_before_candidate_c(tmp_path, good_sch, monkeypatch):
    s = _session(tmp_path, "nc")
    r = D.run_fixed(s, ScriptedClient([_reply(good_sch)]), "llm_draft-nocopy", T.Budget(), prior=NoPrior())
    s0 = _session(tmp_path, "ab")                             # round 8: the default draws no C, as -nocopy
    r0 = D.run_fixed(s0, ScriptedClient([_reply(good_sch)]), "llm_draft", T.Budget(), prior=NoPrior())
    assert [v.tag for v in s.versions] == ["draft0", "draftB"] and "exemplar_c" not in r and "derived" not in r
    assert [v.sha for v in s.versions] == [v.sha for v in s0.versions] and r["selected"] == r0["selected"]
    assert r["config"]["exemplar_copy"] is False and "selection_c" not in r


def test_the_loop_works_on_the_learned_choice_and_copyprefer_on_prefer_c(tmp_path, good_sch):
    s0 = _session(tmp_path, "loop_learned")
    r0 = D.run_fixed(s0, ScriptedClient([_reply(good_sch), _look([], True)]), "llm_draft_loop-copy-learnsel", T.Budget(),
                     prior=NoPrior())
    assert r0["config"]["c_policy"] == "learned" and r0["selection_c"]["policy"] == "learned"
    assert r0["loop_base"] == r0["selection_c"]["picks"]["learned"]["version"]
    assert r0["final_selection"]["how"] == "learned, C policy learned"
    s = _session(tmp_path, "loop")
    r = D.run_fixed(s, ScriptedClient([_reply(good_sch), _look([], True)]), "llm_draft_loop-copy-copyprefer-learnsel",
                    T.Budget(), prior=NoPrior())
    assert r["config"]["c_policy"] == "prefer_c"
    pick = r["selection_c"]["picks"]["prefer_c"]["version"]
    assert r["loop_base"] == pick and pick == (2 if s.versions[2].deliverable else r["selection"]["version"])
    assert set(r["derived"]) == {"draft_only", "draft_plan_only", "llm_draft", "llm_draft+C", "llm_draft+C_learned",
                                 "llm_draft_loop"}
    assert r["derived"]["llm_draft"]["version"] == r["selection"]["version"]
    if s.versions[2].deliverable:                             # nothing was edited: C's lineage is C alone
        assert r["selected"] == 2 and "C policy prefer_c" in r["final_selection"]["how"]
    assert D.lineage(s, 0) == {0, 1} and D.lineage(s, 2) == {2}


def test_exemplar_copy_is_c_or_the_rules_engine(tmp_path, monkeypatch):
    s = _session(tmp_path, "copy")
    r = D.run_fixed(s, None, "exemplar_copy", T.Budget(), prior=NoPrior())
    assert [v.tag for v in s.versions] == ["exemplarC"] and r["delivered_from"] == "C" and r["selected"] == 0
    assert r["exemplar_c"]["exemplar_id"] == "ag-71" and r["n_model_calls"] == 0 and r["deliverable"]
    monkeypatch.setattr(TR, "C_MIN_SIM", 0.99)                # no exemplar that close: the rules engine
    s2 = _session(tmp_path, "rules")
    r2 = D.run_fixed(s2, None, "exemplar_copy", T.Budget(), prior=NoPrior())
    assert [v.tag for v in s2.versions] == ["rules"] and r2["delivered_from"] == "rules" and r2["deliverable"]
    assert not r2["exemplar_c"]["gated"] and "< 0.99" in r2["exemplar_c"]["why"]
    assert r2["config"]["c_gate"]["min_sim"] == 0.99


def test_harness_writes_the_c_arms(tmp_path, good_sch):
    rs = _load_script("run_studio")
    root = tmp_path / "runs"
    recs = rs.run_pair(PID, "llm_draft-copy-learnsel", "dev", root, prior=NoPrior(),
                       client_factory=lambda: ScriptedClient([_reply(good_sch)]), profile="scripted")
    assert [r["arm"] for r in recs] == ["llm_draft-copy-learnsel", "llm_draft+C-copy-learnsel@llm_draft-copy-learnsel",
                                        "llm_draft+C_learned-copy-learnsel@llm_draft-copy-learnsel"]
    main, pc, lc = recs
    assert main["o2"]["n"] <= 2 and main["exemplar_c"]["exemplar_id"] == "ag-71" and main["n_candidates"] == 2
    for r, pol in ((pc, "prefer_c"), (lc, "learned")):
        assert r["derived_from"] == "llm_draft-copy-learnsel" and r["config"]["c_policy"] == pol and not r.get("error")
        assert r["o2"]["n"] == sum(1 for k in ("A", "B", "C") if r["selection_c"]["candidates"][k]["deliverable"])
        assert r["selected"] == r["selection_c"]["picks"][pol]["version"] and r["exemplar_c"]["gated"]
        assert r["deliverable"] and isinstance(r["df_named"]["DF_X"], float)
        assert (root / "dev" / r["arm"] / PID / "final" / "design.sch").exists()
    ec = rs.run_pair(PID, "exemplar_copy", "dev", root, prior=NoPrior())
    assert len(ec) == 1 and ec[0]["delivered_from"] == "C" and ec[0]["calls"] == 0 and ec[0]["deliverable"]
    assert ec[0]["exemplar_c"]["sim"] == pytest.approx(0.672) and rs.resolve_arm("exemplar_copy")["driver"] == \
        "exemplar_copy"
    if pc["selected"] == 2:                                   # the same C drawing in both arms
        assert ec[0]["sha"] == pc["sha"] and ec[0]["df_named"]["DF_X"] == pc["df_named"]["DF_X"]


def test_analysis_pairs_and_counts():
    an = _load_script("analyze_c")
    p = an.paired([0.5, 0.6, None, 0.7, 0.4], [0.6, 0.6, 0.9, 0.5, 0.4])
    assert p["n"] == 4 and (p["wins"], p["ties"], p["losses"]) == (1, 2, 1)
    assert p["diff"] == pytest.approx((0.1 + 0.0 - 0.2 + 0.0) / 4) and p["ci"][0] <= p["diff"] <= p["ci"][1]
    assert an.paired([None], [0.3]) == {"n": 0}
    order = sorted([("source", "x"), ("type", "power"), ("tier", "complex"), ("tier", "simple")], key=an.gkey)
    assert order == [("tier", "simple"), ("tier", "complex"), ("type", "power"), ("source", "x")]
