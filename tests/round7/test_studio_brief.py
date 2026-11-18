"""Round 7 studio builder B: brief, house rules, prior proposal, topology similarity and dev exemplars.

No model calls, no network; xschem is not needed (a Session is only constructed, never staged).
"""
from __future__ import annotations

import json
import runpy
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s.bench7 import load_design  # noqa: E402
from n2s.studio import brief as B  # noqa: E402
from n2s.studio.session import Session  # noqa: E402
from n2s import topo_sim as T  # noqa: E402

MANIFEST = ROOT / "data/r7_bench/manifest.json"
KNOW = ROOT / "src/n2s/studio/knowledge"

OTA5T = """.subckt ota vinp vinn vout vdd vss vb
M1 n1 vinp tail vss nmos w=2u l=1u
M2 vout vinn tail vss nmos w=2u l=1u
M3 n1 n1 vdd vdd pmos w=4u l=1u
M4 vout n1 vdd vdd pmos w=4u l=1u
M5 tail vb vss vss nmos w=4u l=2u
.ends ota
"""


def ota_copies(k: int) -> str:
    """k independent 5T OTAs in one cell (5k devices), sharing the rails and the bias."""
    lines = [".subckt big vdd vss vb " + " ".join(f"vinp{i} vinn{i} vout{i}" for i in range(k))]
    for i in range(k):
        lines += [f"M1_{i} a{i} vinp{i} t{i} vss nmos w=2u l=1u", f"M2_{i} vout{i} vinn{i} t{i} vss nmos w=2u l=1u",
                  f"M3_{i} a{i} a{i} vdd vdd pmos w=4u l=1u", f"M4_{i} vout{i} a{i} vdd vdd pmos w=4u l=1u",
                  f"M5_{i} t{i} vb vss vss nmos w=4u l=2u"]
    lines.append(".ends big")
    return "\n".join(lines) + "\n"


@pytest.fixture()
def ota_session(tmp_path):
    return Session(OTA5T, tmp_path / "ota", "ota")


def _manifest_splits() -> dict:
    man = json.loads(MANIFEST.read_text())
    return {r["id"]: r["split"] for r in man["pairs"]}


# ============================================================================ brief
def test_brief_names_pair_mirror_tail_with_evidence(ota_session):
    D = B.brief_data(ota_session)
    S = D["structures"]
    by_type = {}
    for s in S:
        by_type.setdefault(s["type"], []).append(s)
    dp = by_type["diff_pair"]
    assert len(dp) == 1 and set(dp[0]["devices"]) == {"M1", "M2"}
    assert dp[0]["confidence"] == "high"                     # topology + the vinp/vinn name pair agree
    assert any("tail" in e and "not a rail" in e for e in dp[0]["evidence"])
    assert any("vinp/vinn" in e for e in dp[0]["evidence"])
    mir = by_type["mirror_load"]
    assert mir[0]["roles"]["reference"] == "M3" and mir[0]["roles"]["outputs"] == ["M4"]
    assert any("diode-connected" in e for e in mir[0]["evidence"])
    assert any("active load" in e for e in mir[0]["evidence"])
    tail = by_type["tail"]
    assert tail[0]["devices"] == ["M5"] and tail[0]["roles"]["pair"] == dp[0]["id"]
    assert any("bias-named" in e for e in tail[0]["evidence"])
    assert "bias_branch" not in by_type                      # the load mirror carries signal: not a bias branch
    # facts and paths
    f = D["facts"]
    ports = {p["net"]: p for p in f["ports"]}
    assert ports["vinp"]["class"] == "in" and ports["vout"]["class"] == "out" and ports["vdd"]["class"] == "rail_supply"
    assert f["rails"] == {"supply": ["vdd"], "ground": ["vss"]}
    assert D["paths"]["inputs"] == ["vinp", "vinn"] and D["paths"]["outputs"] == ["vout"]
    assert any(p["to"] == "vout" for p in D["paths"]["signal"])
    lv = D["paths"]["levels"]                                # n2s.place.analyze_devices: supply side first
    assert set(lv[0]) == {"M3", "M4"} and set(lv[1]) == {"M1", "M2"} and lv[2] == ["M5"]
    assert any("5T" in h["text"] for h in D["hypotheses"])
    json.dumps(D)                                            # JSON-able (it goes into tool results)
    # the text keeps the evidence order: facts, structures, paths, hypotheses
    txt = B.brief(ota_session)
    i = [txt.index(h) for h in ("## Facts", "## Structures", "## Paths", "## Hypotheses")]
    assert i == sorted(i)
    for needle in ("diff_pair M1,M2 [high]", "mirror_load ref M3 -> out M4", "tail M5 (tail of S1)"):
        assert needle in txt


def test_brief_accepts_a_circuit_and_is_deterministic():
    c = load_design(OTA5T, "ota", flatten=False)
    assert B.brief(c) == B.brief(load_design(OTA5T, "ota", flatten=False))


def test_brief_low_confidence_when_cues_conflict():
    deck = """.subckt sw a b out clk vdd vss
M1 a clk x vss nmos
M2 b clkb x vss nmos
M3 x en vss vss nmos
.ends sw
"""
    D = B.brief_data(load_design(deck, "sw", flatten=False))
    dp = [s for s in D["structures"] if s["type"] == "diff_pair"]
    assert dp and dp[0]["confidence"] == "low"               # gates are clocks: switches, not an input pair
    assert any(s["type"] == "clocked_switches" for s in D["structures"])


def test_brief_stays_compact():
    six = load_design(ota_copies(6), "big", flatten=False)  # 30 devices
    t30 = B.brief(six)
    assert len(six.devices) == 30 and len(t30) <= 10_000     # about 2.5k tokens
    big = load_design(ota_copies(12), "big", flatten=False)  # 60 devices: grouped
    D = B.brief_data(big)
    assert D["mode"] == "grouped"
    t60 = B.brief(big)
    assert len(t60) <= 12_000 and "more (in brief_data)" in t60


def test_brief_hierarchy_and_rail_like_nets():
    deck = """.subckt opamp inp inn out vdd vss
M1 out inp vss vss nmos
M2 out inn vss vss nmos
.ends opamp
.subckt top vin vout vdd vss
X1 vin fb vout vdd vss opamp
R1 vout fb 1k
R2 fb vss 1k
.ends top
"""
    D = B.brief_data(load_design(deck, "t", flatten=False))
    h = D["facts"]["hierarchy"]
    assert h and h[0]["cell"] == "opamp" and h[0]["instances"] == ["X1"]
    assert any("opamp" in x["text"] for x in D["hypotheses"])
    ldo = """.subckt ldo vin vout vref vss
M1 a a vin vss pmos
M2 b a vin vss pmos
M3 vout b vin vss pmos
M4 a vref t vss nmos
M5 b fb t vss nmos
M6 t vref vss vss nmos
R1 vout fb 1k
R2 fb vss 1k
.ends ldo
"""
    D = B.brief_data(load_design(ldo, "ldo", flatten=False))
    assert D["facts"]["rail_like"] == ["vin"]
    assert not any(s["type"] == "diff_pair" and s["nets"]["common"] == "vin" for s in D["structures"])
    assert any("LDO" in x["text"] for x in D["hypotheses"])


# ============================================================================ learned conventions and house rules
def test_learned_conventions_exist_and_are_sane():
    p = KNOW / "learned_conventions.json"
    assert p.exists(), "run scripts/r7/learn_conventions.py"
    conv = json.loads(p.read_text())
    meta = conv["meta"]
    assert meta["split"] == "dev" and meta["reference"] == "exact" and meta["n_used"] >= 500
    for name, r in conv["rates"].items():
        assert r["n"] >= r["k"] >= 0 and (r["rate"] is None or 0.0 <= r["rate"] <= 1.0), name
        assert set(r["by_dataset"]) <= set(meta["used_by_dataset"]), name
    R = {k: v["rate"] for k, v in conv["rates"].items()}
    assert R["pmos_above_nmos"] > 0.75 and R["nmos_drain_up"] > 0.9 and R["pmos_source_up"] > 0.9
    assert R["current_flows_down"] > 0.75
    # the brief's confidence levels are calibrated: a high pair follows the convention more often
    assert R["diffpair_level_mirrored@high"] > R["diffpair_level_mirrored@medium"]
    lab = conv["labels"]["by_class"]
    assert lab["internal"]["rate"] < 0.05 and lab["out"]["rate"] < lab["bias"]["rate"]
    ps = conv["port_side"]["by_class"]
    assert ps["port_in"]["rates"]["L"] > ps["port_in"]["rates"].get("R", 0)
    assert ps["port_out"]["rates"]["R"] > ps["port_out"]["rates"].get("L", 0)
    assert ps["marker_supply"]["rates"]["T"] > 0.4 and ps["marker_ground"]["rates"]["B"] > 0.4
    util = conv["distributions"]["util"]
    assert 0.1 < util["p50"] < 0.9 and util["p25"] <= util["p50"] <= util["p75"]


def test_house_rules_filled_from_dev_statistics():
    txt = B.house_rules()
    assert "{{" not in txt and "n/a" not in txt
    for h in ("H1 Function grouping", "H2 Device orientation", "H3 Mirror and differential", "H4 Bias branches",
              "H5 Main signal and feedback", "H6 Labels versus wires", "H7 Ports and supplies",
              "H8 Compactness and text clearance", "H9 Review checklist"):
        assert h in txt
    assert "at most two fix rounds" in txt and "unresolved" in txt
    conv = B.conventions()
    pct = f"{100 * conv['rates']['pmos_above_nmos']['rate']:.0f}%"
    assert f"PMOS sits above an NMOS it connects to in {pct}" in txt


def test_render_rules_formats():
    conv = {"rates": {"x": {"k": 9, "n": 10, "rate": 0.9}, "y": {"rate": 0.998}}, "d": {"u": {"p50": 0.5}}}
    out = B.render_rules("{{pct:rates.x}} of {{n:rates.x}}; {{pct:rates.y}}; {{num:d.u.p50}}; {{pct:rates.zz}}", conv)
    assert out == "90% of 10; 99.8%; 0.5; n/a"


# ============================================================================ the prior's proposal
class StubPrior:
    """predict_pairs-compatible: M1 left of M2 on one row; PMOS above NMOS; everything else uncertain."""

    def predict_pairs(self, c, st=None):
        names = [d.name for d in c.devices]
        kinds = {d.name: d.kind for d in c.devices}
        out = []
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                px = np.array([0.34, 0.33, 0.33])
                py = np.array([0.34, 0.33, 0.33])
                if (a, b) == ("M1", "M2"):
                    px, py = np.array([0.95, 0.03, 0.02]), np.array([0.02, 0.96, 0.02])
                if (a, b) in (("M3", "M4"),):
                    px, py = np.array([0.9, 0.05, 0.05]), np.array([0.01, 0.98, 0.01])
                if kinds[a] == "nmos" and kinds[b] == "pmos":
                    py = np.array([0.02, 0.02, 0.96])      # a below b
                if (a, b) in (("M1", "M4"), ("M2", "M3")):
                    px = np.array([0.9, 0.05, 0.05]) if a == "M1" else np.array([0.05, 0.05, 0.9])
                out.append((a, b, px, py))
        return out


def test_propose_with_scripted_prior(ota_session):
    conv = B.conventions()
    prop = B.propose(ota_session, StubPrior(), conv=conv)
    plan = prop["plan"]
    assert set(plan) == {"relations", "label_nets", "port_side", "orient"}
    rel = {tuple(r[:3]): r[3] for r in plan["relations"]}
    assert ("M1", "left_of", "M2") in rel and ("M1", "same_row", "M2") in rel and ("M1", "below", "M3") in rel
    assert all(1 <= w <= 40 for w in rel.values())
    assert not any(r[0] == "M1" and r[2] == "M5" and r[1] in ("left_of", "same_col", "right_of")
                   for r in plan["relations"])                # uncertain pairs give no relation
    ids = [d["id"] for d in prop["decisions"]]
    assert len(ids) == len(set(ids))
    for d in prop["decisions"]:
        assert 0.0 <= d["confidence"] <= 1.0 and d["rationale"] and d["source"]
    why = {tuple(d["args"]): d["rationale"] for d in prop["decisions"] if d["kind"] == "relation"}
    assert "diff pair" in why[("M1", "left_of", "M2")]
    assert "PMOS over the NMOS" in why[("M1", "below", "M3")]
    # port sides from the dev statistics: the output to the right
    assert plan["port_side"].get("vout") == "R"
    # gate sides: none for the halves of the diff pair M1/M2 and of the mirror load M3/M4 (the placer mirrors them)
    assert not set(plan["orient"]) & {"M1", "M2", "M3", "M4"}
    assert any("M1-M4" in n and "mirrored" in n for n in prop["notes"])
    assert "Prior proposal" in prop["text"] and "P1 " in prop["text"]
    assert json.loads(json.dumps(prop))["plan"] == json.loads(json.dumps(plan))


TWO_STAGE = OTA5T.replace(".ends ota", "M6 out2 vout vdd vdd pmos w=8u l=1u\nM7 out2 vb vss vss nmos w=4u l=2u\n"
                                       ".ends ota").replace(".subckt ota vinp vinn vout", ".subckt ota vinp vinn vout out2")


def test_propose_orients_single_devices_by_gate_side_only(tmp_path):
    s = Session(TWO_STAGE, tmp_path / "two", "two")
    prop = B.propose(s, StubPrior(), conv=B.conventions())
    o = prop["plan"]["orient"]
    # M6's gate net vout is on M2 and M4, both to its left in the stub prior's argmax relations
    assert o.get("M6") == {"gate": "L"}
    assert all(set(v) == {"gate"} for v in o.values())        # flip_v is never proposed
    od = [d for d in prop["decisions"] if d["kind"] == "orient"]
    assert od and all(len(d["args"]) == 2 for d in od)


def test_propose_keeps_rail_aware_orientation_of_a_reversed_mos(tmp_path):
    """A MOS whose netlist channel is rail-reversed (NMOS drain on ground) keeps its rail-aware upper / lower nets in
    n2s.place.analyze_devices when the proposal orients it: an explicit flip_v would draw it upside down."""
    from n2s.place import analyze_devices

    deck = """.subckt cs in out vdd vss
M1 out in vdd vdd pmos w=2u l=1u
M2 vss in out vss nmos w=1u l=1u
.ends cs
"""
    c = load_design(deck, "cs", flatten=False)
    prop = B.propose(c, StubPrior(), conv=B.conventions())
    o = prop["plan"]["orient"]
    assert "M2" in o                                           # the reversed device is oriented (gate side) ...
    base, _ = analyze_devices(c)
    with_plan, _ = analyze_devices(c, o)
    assert (base["M2"].upper, base["M2"].lower) == ("out", "vss")     # rail-aware swap: ground at the bottom
    for n in base:                                             # ... and nothing is drawn upside down
        assert (with_plan[n].upper, with_plan[n].lower) == (base[n].upper, base[n].lower), n


def test_propose_leaves_pair_halves_to_the_placer_which_mirrors_them(ota_session):
    """Each half voted on its own often got the same gate side and the placer keeps two requested sides; with no
    orient for either half the placer draws the pair mirrored."""
    from n2s.place import place

    class SameSide(StubPrior):
        """M1 confidently left of M3 and of M4, the pair M3/M4 not scored: voted one by one, both mirror halves M3
        and M4 face their gate net n1 to the left (L/L), which the placer would keep un-mirrored."""

        def predict_pairs(self, c, st=None):
            out = []
            for a, b, px, py in super().predict_pairs(c, st):
                if (a, b) in (("M1", "M3"), ("M1", "M4")):
                    px = np.array([0.95, 0.03, 0.02])
                if (a, b) != ("M3", "M4"):
                    out.append((a, b, px, py))
            return out

    prop = B.propose(ota_session, SameSide(), conv=B.conventions())
    plan = prop["plan"]
    assert not set(plan["orient"]) & {"M1", "M2", "M3", "M4"}
    pl = place(ota_session.circuit, ota_session.st, plan, time_limit=5.0)
    for a, b in (("M1", "M2"), ("M3", "M4")):
        assert pl.row[a] == pl.row[b] and pl.flipH[a] != pl.flipH[b], (a, b)


def test_proposal_text_lists_every_kind_before_relations():
    """Many relations never hide the label / port-side / orientation decisions; the footer counts by kind."""
    D = [{"id": f"P{i + 1}", "kind": "relation", "args": [f"M{i}", "left_of", f"M{i + 1}"],
          "confidence": 0.95 - i * 0.002, "rationale": "prior p; share n1", "source": "prior"} for i in range(130)]
    D += [{"id": "P131", "kind": "label", "args": ["fp"], "confidence": 0.81, "rationale": "other net", "source": "s"},
          {"id": "P132", "kind": "port_side", "args": ["inp", "L"], "confidence": 0.6, "rationale": "in", "source": "s"},
          {"id": "P133", "kind": "orient", "args": ["M7", "R"], "confidence": 0.5, "rationale": "gate", "source": "s"}]
    prop = {"decisions": D, "source": "prior", "tau": 0.7, "plan": {"label_nets": ["fp"]}, "notes": []}
    t = B.proposal_text(prop)
    lines = t.splitlines()
    assert "label 1, port_side 1, orient 1, relation 130" in lines[0]
    for pid in ("P131 label", "P132 port_side", "P133 orient"):
        assert pid in t
    first_rel = next(i for i, x in enumerate(lines) if x.startswith("P") and " relation " in x)
    assert all(lines.index(x) < first_rel for x in lines if x.startswith(("P131", "P132", "P133")))
    assert "lower-confidence" not in t and "relation " in lines[-1] and "not listed" in lines[-1]
    assert len(t) <= 7600 and len(lines) <= 90 + 3
    shown = [x for x in lines if " relation " in x and x.startswith("P")]
    assert shown[0].startswith("P1 ")                          # the most confident relations are listed
    small = B.proposal_text(dict(prop, decisions=D[-3:] + D[:2]))
    assert "not listed" not in small and small.count("\nP") == 5


# ============================================================================ port directions (exact facts)
def test_brief_port_topology_switch_controls_capacitors_and_bulk():
    deck = """.subckt t vin ctl q vout vdd vss vb bp sense
C1 vin x 1p
M1 vout x vss bp nmos
M2 vout vb vdd vdd pmos
S1 vout q ctl 0 swm
R1 q vss 1k
E1 eo 0 sense 0 2
R2 eo vss 1k
.ends t
"""
    D = B.brief_data(load_design(deck, "t", flatten=False))
    topo = {p["net"]: p["topology"] for p in D["facts"]["ports"]}
    assert topo["vin"] == "passive (C)"                        # through a capacitor: connected, not 'unconnected'
    assert topo["bp"] == "MOS bulk"
    assert topo["ctl"] == "drives switch controls only"        # a switch control is an input, not a driven net
    assert topo["sense"] == "drives source controls only"
    assert topo["q"].startswith("passive")                     # switch channel + resistor: bidirectional
    assert "unconnected" not in topo.values()
    H = [h["text"] for h in D["hypotheses"]]
    assert any(h.startswith("port ctl is probably an input") for h in H)
    assert any(h.startswith("port sense is probably an input") for h in H)
    assert not any("probably an output" in h for h in H)       # q (passive / switch channel only) has no direction
    assert D["paths"]["outputs"] == ["vout"] and "ctl" not in D["paths"]["outputs"]
    # without output names: switch-control ports are inputs, not path outputs
    sw = load_design(""".subckt s s1 s2 a b vdd vss
S1 a x s1 0 swm
S2 b x s2 0 swm
C1 a vss 1p
C2 b vss 1p
.ends s
""", "s", flatten=False)
    P = B.brief_data(sw)["paths"]
    assert set(P["inputs"]) == {"s1", "s2"} and not set(P["outputs"]) & {"s1", "s2"}


def test_propose_matches_the_trained_prior(ota_session):
    prior = B.default_prior()
    if prior is None:
        pytest.skip("models/r7/layout_prior.pkl not loadable")
    prop = B.propose(ota_session, prior)
    want = prior.relations(ota_session.circuit, ota_session.st)
    assert sorted(map(tuple, prop["plan"]["relations"])) == sorted(map(tuple, want))
    rel = [d for d in prop["decisions"] if d["kind"] == "relation"]
    assert len(rel) == len(want) and all(d["confidence"] >= 0.7 for d in rel)


def test_propose_without_prior_is_stats_only(ota_session):
    class NoPrior:
        def predict_pairs(self, c, st=None):
            raise RuntimeError("no model")

    prop = B.propose(ota_session, NoPrior())
    assert prop["plan"]["relations"] == [] and prop["n_pairs_scored"] == 0
    assert prop["plan"]["port_side"]                       # still from the statistics


def test_propose_suggests_labels_for_named_bias_nets(tmp_path):
    deck = ota_copies(3)
    s = Session(deck, tmp_path / "big", "big")
    conv = {"labels": {"by_class_fanout": {"bias|3": {"k": 9, "n": 10, "rate": 0.9}},
                       "by_class": {"internal": {"k": 0, "n": 100, "rate": 0.0}}}}
    prop = B.propose(s, StubPrior(), conv=conv)
    assert prop["plan"]["label_nets"] == ["vb"]              # vb drives three tails: fan-out bucket "3"
    lab = [d for d in prop["decisions"] if d["kind"] == "label"]
    assert lab and lab[0]["confidence"] == 0.9


# ============================================================================ topology similarity
def test_topo_sim_identity_symmetry_and_names():
    a = load_design(OTA5T, "a", flatten=False)
    renamed = OTA5T.replace("M1", "MA").replace("n1", "zz").replace("vinp", "x1").replace("tail", "q")
    b = load_design(renamed, "b", flatten=False)
    assert T.topo_sim(a, a) == 1.0
    assert T.topo_sim(a, b) == 1.0                        # names do not matter
    assert T.topo_sim(OTA5T, OTA5T) == 1.0                # SPICE text accepted
    edit = load_design(OTA5T.replace("M5 tail vb vss vss nmos", "M5 tail vb vdd vdd pmos"), "c", flatten=False)
    assert T.topo_sim(a, edit) == T.topo_sim(edit, a)


def test_topo_sim_decreases_under_edits():
    a = load_design(OTA5T, "a", flatten=False)
    e1 = OTA5T.replace("M4 vout n1 vdd vdd pmos", "M4 vout vb vdd vdd pmos")          # rewire one gate
    e2 = e1.replace("M2 vout vinn tail vss nmos", "M2 vout vinn vss vss nmos")         # and one source
    one, two = load_design(e1, "b", flatten=False), load_design(e2, "c", flatten=False)
    drop = load_design(OTA5T.replace("M5 tail vb vss vss nmos w=4u l=2u\n", ""), "d", flatten=False)
    s1, s2, s3 = T.topo_sim(a, one), T.topo_sim(a, two), T.topo_sim(a, drop)
    assert 0.0 < s2 < s1 < 1.0
    assert 0.0 < s3 < 1.0
    other = load_design(".subckt rc a b\nR1 a b 1k\nC1 b 0 1p\n.ends rc\n", "e", flatten=False)
    assert T.topo_sim(a, other) < s3


def test_signature_roundtrip_and_analogous():
    a = load_design(OTA5T, "a", flatten=False)
    sig = T.signature(a)
    back = T.Signature.from_dict(json.loads(json.dumps(sig.to_dict())))
    assert T.topo_sim(sig, back) == 1.0
    b = load_design(OTA5T.replace("M5", "MT"), "b", flatten=False)
    groups = dict((tuple(x), tuple(y)) for x, y in T.analogous(sig, T.signature(b)))
    assert groups[("M5",)] == ("MT",)


# ============================================================================ exemplars
def _need_index():
    if not MANIFEST.exists():
        pytest.skip("no benchmark manifest")
    if not (KNOW / "dev_exemplars.json.gz").exists() and not (ROOT / "data/external/r7_bench").exists():
        pytest.skip("neither the dev exemplar index nor the benchmark data is available")


def test_exemplars_are_dev_only(ota_session):
    _need_index()
    splits = _manifest_splits()
    ex = B.exemplars(ota_session, 8)
    assert len(ex) == 8
    for e in ex:
        assert e["split"] == "dev" and splits[e["id"]] == "dev"
        assert e["grid"] and all(len(v) == 4 for v in e["grid"].values())
        assert e["text"].startswith(f"[{e['rank']}] {e['id']}")
    sims = [e["sim"] for e in ex]
    assert sims == sorted(sims, reverse=True) and sims[0] > 0.5
    assert any("diff" in e["title"].lower() or "ota" in e["title"].lower() for e in ex)


def test_exemplars_never_return_val_or_test_even_from_a_bad_index(ota_session):
    _need_index()
    splits = _manifest_splits()
    val = next(i for i, s in splits.items() if s == "val")
    test = next(i for i, s in splits.items() if s == "test")
    dev = sorted(T.dev_ids())[0]
    sig = T.signature(ota_session).to_dict()                  # identical topology: would rank first
    grid = {"M1": [0, 0, "nmos", ""]}
    bad = [{"id": val, "split": "dev", "sig": sig, "grid": grid},       # mislabelled val pair
           {"id": test, "split": "test", "sig": sig, "grid": grid},     # a test pair
           {"id": "not-in-manifest", "split": "dev", "sig": sig, "grid": grid},
           {"id": dev, "split": "dev", "sig": sig, "grid": grid}]
    ex = T.exemplars(ota_session, 5, index=bad)
    assert [e["id"] for e in ex] == [dev]


def test_exemplars_exclude_the_session_pair_and_its_family(tmp_path):
    _need_index()
    ok = T.dev_ids()
    fams: dict = {}
    for pid, row in ok.items():
        fams.setdefault(row.get("family"), []).append(pid)
    pid = next(p for f, ps in sorted(fams.items(), key=lambda t: str(t[0])) if f and len(ps) >= 2 for p in ps)
    deck = (ROOT / "data/external/r7_bench" / pid / "input.sp")
    if not deck.exists():
        pytest.skip("benchmark data not available")
    s = Session(deck.read_text(), tmp_path / pid, pid)
    ex = B.exemplars(s, 5)
    fam = ok[pid]["family"]
    assert ex and all(e["id"] != pid and ok[e["id"]].get("family") != fam for e in ex)
    anon = B.exemplars(Session(deck.read_text(), tmp_path / "anon", "anon"), 1)
    assert anon[0]["sim"] == 1.0                            # without the id the pair itself would be first


def test_learn_conventions_reads_only_dev(tmp_path, monkeypatch):
    if not (ROOT / "data/external/r7_bench").exists():
        pytest.skip("benchmark data not available")
    splits = _manifest_splits()
    seen = []
    real = Path.read_text

    def spy(self, *a, **k):
        s = str(self)
        if "r7_bench/" in s and s.endswith((".sp", ".json")) and "manifest" not in s and "DEV_SUBSETS" not in s:
            seen.append(Path(s).parent.name)
        return real(self, *a, **k)

    monkeypatch.setattr(Path, "read_text", spy)
    out = tmp_path / "lc.json"
    monkeypatch.setattr(sys, "argv", ["learn_conventions.py", "--limit", "40", "--no-index", "--out", str(out)])
    with pytest.raises(SystemExit) as e:
        runpy.run_path(str(ROOT / "scripts/r7/learn_conventions.py"), run_name="__main__")
    assert e.value.code == 0
    assert seen and all(splits[i] == "dev" for i in seen)
    res = json.loads(out.read_text())
    # the families of the dev evaluation pairs are left out of the statistics (DEV_SUBSETS.json)
    assert res["meta"]["n_used"] == 40 - res["meta"]["holdout_pairs"] and res["rates"]
