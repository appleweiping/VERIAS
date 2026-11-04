"""I5 -- component attribution must be measurable before the paper can say which mechanism does what.

Final round-3 design: refine-logs/round3/I5_design.md. The round-2 paper credits ANCHOR's gains to convention-aware
placement and junction-aware routing, and Table IV (results/RESULTS_v2.md T8) ablates symmetry, rip-up & reroute,
gate-side search and islands. These tests assert the behaviour that a controlled (factorial) attribution needs. Each one
FAILS on the round-2 code (HEAD 6ca9248):

  1. 'noflip' must remove gate-side selection, not only its refinement
     (place.py:347 calls _choose_orientations unconditionally; only realize.py:108-109 _optimize_flips is switched off);
  2. the convention penalties of Eq. (1) must be ablatable (ablation.py has no switch; place.py:175-176 hard-codes them),
     and every factor level must come from ONE engine configuration (n2s.config.EngineConfig, new);
  3. symmetry: the placer must enforce a consistent subset, drop (not soften, not pin) pairs that conflict, and record
     every recognised pair as enforced / softened / dropped with a reason -- an EMPTY enforced set is acceptable
     (three equal branches on one tail are not a differential pair); place.py:333-335 instead re-solves the whole
     island with use_symmetry=False and records nothing;
  4. placement, routing and representation must be composable independently (pipeline.generate has no
     placer/router/representation arguments; realize.py:246 hard-wires route_all), and the router registry must
     contain at least one router that is not ANCHOR's own A* (external level);
  5. the deterministic CP-SAT mode must not carry a wall-clock cap (place.py:329 sets 12 x time_limit seconds, which
     makes identical configurations differ under server load); timeouts belong to the harness and are reported;
  6. the crossing counter must decompose crossings by rail involvement and resolve wires that carry no net
     (baselines/weave.py:97 creates every Weave wire with net="").

Run on the server:
  PYTHONPATH=<dev>/src PYTHONHASHSEED=0 N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=2 <python> -m pytest -q test_I5_component_attribution.py
"""
import dataclasses
import inspect
import os
import sys
from collections import Counter
from pathlib import Path

import pytest

_root = Path(__file__).resolve().parents[2]
if (_root / "src" / "n2s").exists():
    sys.path.insert(0, str(_root / "src"))

os.environ.setdefault("N2S_CPSAT_DET", "1")
os.environ.setdefault("N2S_CPSAT_WORKERS", "2")

import n2s.place as P  # noqa: E402
from n2s.datasets import HANDMADE  # noqa: E402
from n2s.netlist import is_ground, is_supply, parse_netlist  # noqa: E402
from n2s.recognize import recognize  # noqa: E402

TRANSISTORS = ("nmos", "pmos", "npn", "pnp")

# M2 is pulled left by the input port on its drain, M3 right by the output port; their shared gate net nfb has no
# other connection, so the only gate-side decision is M2 facing right towards M3. No symmetric pairs exist.
GATE_RIGHT = """* gate-side probe
M2 vin nfb 0 0 nmos
M3 vout nfb 0 0 nmos
R1 vdd vout 1k
R2 vdd vin 1k
.end"""

# three same-type devices with equal loads on one tail: no unique pairing exists
TRIPLE_TAIL = """* three devices on one tail
M1 o1 inp tail 0 nmos
M2 o2 inn tail 0 nmos
M3 o3 inx tail 0 nmos
M4 tail vb 0 0 nmos
R1 vdd o1 1k
R2 vdd o2 1k
R3 vdd o3 1k
.end"""

# I6's TRI circuit: a 3-device tail stage feeding a clean differential stage M5/M6 with mirror load M8/M9
TRI = """* three MOS sharing a tail + clean second stage
M1 o1 va t 0 nmos
M2 o2 vb t 0 nmos
M3 o3 vc t 0 nmos
M4 t vbn 0 0 nmos
R1 vdd o1 10k
R2 vdd o2 10k
R3 vdd o3 10k
M5 p1 o1 t2 0 nmos
M6 p2 o2 t2 0 nmos
M7 t2 vbn 0 0 nmos
M8 p1 p1 vdd vdd pmos
M9 p2 p1 vdd vdd pmos
.end"""


def _norm(p):
    return tuple(sorted(p))


def _spy_symmetry_retry(monkeypatch):
    calls = []
    orig = P._place_single

    def rec(*a, **k):
        calls.append(k.get("use_symmetry", a[5] if len(a) > 5 else True))
        return orig(*a, **k)
    monkeypatch.setattr(P, "_place_single", rec)
    return calls


# ------------------------------------------------------------------------------------------- 1. gate side
def test_noflip_removes_all_gate_side_selection(monkeypatch):
    """Table IV row 'Gate-side search': with the component removed no transistor may have a chosen gate side."""
    monkeypatch.setenv("N2S_ABL", "noflip")
    c = parse_netlist(GATE_RIGHT, "gate_right")
    st = recognize(c)
    assert not st.sym_pairs
    pl = P.place(c, st, seed=0)
    assert pl.col["M2"] < pl.col["M3"], "precondition: the input-side device is placed left of the output-side one"
    flipped = sorted(d.name for d in c.devices if d.kind in TRANSISTORS and pl.flipH.get(d.name))
    assert flipped == [], f"N2S_ABL=noflip still chose gate sides for {flipped} (place._choose_orientations)"


# ------------------------------------------------------------------------------------------- 2. conventions + config
def test_convention_penalties_have_an_ablation_switch(monkeypatch):
    """The paper's headline placement mechanism must be removable through the same harness as nosym/norrr."""
    c = parse_netlist(HANDMADE["hm_twostage"], "two")
    st = recognize(c)
    monkeypatch.delenv("N2S_ABL", raising=False)
    full = P.place(c, st, seed=0)
    monkeypatch.setenv("N2S_ABL", "noconv")
    ablated = P.place(c, st, seed=0)
    assert (full.row, full.col) != (ablated.row, ablated.col) or full.objective != ablated.objective, \
        "N2S_ABL=noconv has no effect: the convention terms of Eq. (1) cannot be ablated"


CONFIG_CASES = [
    ("", lambda c: (c.conv.order, c.conv.rail, c.conv.gnd, c.conv.stack, c.conv.sym, c.conv.port) == (60, 12, 6, 8, 40, 2)
     and c.router.cross_cost == 10 and c.router.rrr_iters == 4 and c.router.junction_rules is True
     # METHOD_V3 §3.3 / §7.1 removed R3 HPWL local flips; R2 stays frozen.
     and c.gate_side == "heuristic" and c.symmetry == "hard" and c.representation.rails == "stub"),
    ("noconv", lambda c: (c.conv.order, c.conv.rail, c.conv.gnd, c.conv.port) == (0, 0, 0, 0) and c.conv.stack == 8),
    ("noorder", lambda c: c.conv.order == 0 and c.conv.rail == 12),
    ("norailrow", lambda c: c.conv.rail == 0 and c.conv.gnd == 0 and c.conv.order == 60),
    ("nostack", lambda c: c.conv.stack == 0 and c.conv.order == 60),
    ("noportside", lambda c: c.conv.port == 0 and c.conv.order == 60),
    ("nosym", lambda c: c.symmetry == "off"),
    ("softsym", lambda c: c.symmetry == "soft"),
    ("noflip", lambda c: c.gate_side == "none"),
    ("noflipls", lambda c: c.gate_side == "heuristic"),
    ("norrr", lambda c: c.router.rrr_iters == 0 and c.router.cross_cost == 10),
    ("nocross", lambda c: c.router.cross_cost == 0 and c.router.rrr_iters == 4),
    ("nojunction", lambda c: c.router.junction_rules is False),
    ("norails", lambda c: c.llm_rails is False),            # legacy name of 'nollmrails' (LLM rail roles)
    ("routedrails", lambda c: c.representation.rails == "routed"),
]


@pytest.mark.parametrize("flags,check", CONFIG_CASES, ids=[f or "default" for f, _ in CONFIG_CASES])
def test_engine_config_maps_every_ablation_flag(monkeypatch, flags, check):
    """One EngineConfig carries every factor level; legacy N2S_ABL flags map onto it."""
    from n2s.config import EngineConfig
    monkeypatch.setenv("N2S_ABL", flags)
    cfg = EngineConfig.from_env(profile_name="r3")
    assert check(cfg), f"N2S_ABL={flags!r} -> {cfg}"


# ------------------------------------------------------------------------------------------- 3. symmetry record
def test_conflicting_symmetry_is_accounted_for_not_silently_dropped(monkeypatch):
    """Three equal branches on one tail: enforcing NO pair is acceptable, but every recognised pair must be accounted
    for as enforced / softened / dropped (with a reason), enforced pairs must form a matching, and the island must not
    be re-solved without symmetry."""
    c = parse_netlist(TRIPLE_TAIL, "triple_tail")
    st = recognize(c)
    calls = _spy_symmetry_retry(monkeypatch)
    pl = P.place(c, st, seed=0)
    enf, soft, drop = (getattr(pl, k, None) for k in ("symmetry_enforced", "symmetry_softened", "symmetry_dropped"))
    assert None not in (enf, soft, drop), \
        "Placement records no symmetry outcome (symmetry_enforced / symmetry_softened / symmetry_dropped)"
    accounted = {_norm(p) for p in enf} | {_norm(p) for p in soft} | {_norm(p) for p in drop}
    assert accounted == {_norm(p) for p in st.sym_pairs}, f"unaccounted pairs: {set(map(_norm, st.sym_pairs)) - accounted}"
    use = Counter(d for p in enf for d in p)
    assert all(k == 1 for k in use.values()), f"enforced pairs are not a matching: {enf}"
    assert all(drop[p] for p in drop), f"dropped pairs without a reason: {drop}"
    assert False not in calls, f"whole-island retry without symmetry (place.py:333-335), calls={calls}"


def test_placer_keeps_consistent_pairs_and_drops_conflicting_ones(monkeypatch):
    """Independent of recognition (I6): with conflicting pairs injected next to valid ones, the valid pairs stay hard and
    mirrored, the conflicting ones are dropped (not softened, not one of them pinned arbitrarily), and it is recorded."""
    c = parse_netlist(TRI, "tri")
    st = dataclasses.replace(recognize(c), sym_pairs=[("M1", "M2"), ("M1", "M3"), ("M2", "M3"), ("M5", "M6"), ("M8", "M9")])
    calls = _spy_symmetry_retry(monkeypatch)
    pl = P.place(c, st, seed=0, islands=False)
    assert False not in calls, f"whole-island retry without symmetry (place.py:333-335), calls={calls}"
    enf = {_norm(p) for p in getattr(pl, "symmetry_enforced", ())}
    soft = {_norm(p) for p in getattr(pl, "symmetry_softened", ())}
    drop = {_norm(p): r for p, r in (getattr(pl, "symmetry_dropped", None) or {}).items()}
    conflict = {("M1", "M2"), ("M1", "M3"), ("M2", "M3")}
    assert {("M5", "M6"), ("M8", "M9")} <= enf, f"consistent pairs not enforced: enforced={enf}"
    assert conflict <= set(drop) and not (conflict & (enf | soft)), \
        f"conflicting pairs must be dropped and recorded: enforced={enf} softened={soft} dropped={drop}"
    assert all("conflict" in str(drop[p]) for p in conflict), f"drop reasons: {drop}"
    for a, b in (("M5", "M6"), ("M8", "M9")):
        assert pl.row[a] == pl.row[b] and pl.flipH.get(a) != pl.flipH.get(b), f"{a}/{b} not mirrored on one row"


# ------------------------------------------------------------------------------------------- 4. composition
def test_placement_routing_and_representation_are_composable():
    """A factorial attribution needs (placer x router x representation) cells; the pipeline must accept them."""
    from n2s import pipeline
    params = inspect.signature(pipeline.generate).parameters
    missing = [p for p in ("placer", "router", "representation", "cfg") if p not in params]
    assert not missing, f"pipeline.generate cannot swap components independently; missing parameters {missing}"


def test_router_registry_has_an_external_level():
    """The router factor must not be compared only with ANCHOR's own A* (rrr0 / blind0 are self-ablations)."""
    from n2s.placers import PLACERS
    from n2s.routers import ROUTERS
    assert {"anchor", "cfree", "from_drawing"} <= set(PLACERS), sorted(PLACERS)
    assert {"anchor", "anchor_rrr0", "blind0"} <= set(ROUTERS), sorted(ROUTERS)
    external = set(ROUTERS) - {"anchor", "anchor_rrr0", "blind0", "native"}
    assert external, f"no external router level (e.g. elk_ia, libavoid): {sorted(ROUTERS)}"


def test_rail_representation_is_a_controlled_factor():
    """Local rail stubs (ANCHOR) vs one routed rail symbol per rail net must be a switch of the SAME realization."""
    from n2s.config import Repr
    from n2s.drawio import read_drawio, to_drawio
    from n2s.extract import extract
    from n2s.graph import equivalent
    from n2s.realize import realize
    c = parse_netlist(HANDMADE["hm_twostage"], "two")
    st = recognize(c)
    pl = P.place(c, st, seed=0)
    rail_nets = {n for n in c.nets() if is_ground(n) or is_supply(n)}
    stub = realize(c, pl, st)
    routed = realize(c, pl, st, representation=Repr(rails="routed"))
    n_sym = lambda s: sum(1 for i in s.insts.values() if i.role in ("gnd", "vdd"))  # noqa: E731
    assert n_sym(routed) <= len(rail_nets) < n_sym(stub), (n_sym(routed), len(rail_nets), n_sym(stub))
    assert equivalent(c, extract(read_drawio(to_drawio(routed)))[0], "strict"), "routed-rail drawing is not exact"


# ------------------------------------------------------------------------------------------- 5. determinism
def test_deterministic_mode_has_no_wall_clock_cap(monkeypatch):
    seen = []
    Orig = P.cp_model.CpSolver

    class Rec(Orig):
        def Solve(self, *a, **k):  # noqa: N802 -- ortools API name
            seen.append(self.parameters.max_time_in_seconds)
            return super().Solve(*a, **k)
    monkeypatch.setattr(P.cp_model, "CpSolver", Rec)
    monkeypatch.setenv("N2S_CPSAT_DET", "1")
    c = parse_netlist(GATE_RIGHT, "gate_right")
    pl = P.place(c, recognize(c), seed=0)
    assert seen and all(t >= 1e6 for t in seen), f"wall-clock cap in deterministic mode: {seen} s (place.py:329)"
    assert getattr(pl, "time_capped", None) is False, "Placement does not report whether a time cap was hit"


# ------------------------------------------------------------------------------------------- 6. crossing audit
def test_crossing_counter_decomposes_rail_crossings_and_resolves_netless_wires():
    from n2s.metrics import readability
    from n2s.schematic import Schematic, Wire
    sch = Schematic(name="x")
    sch.wires = [Wire(net="", pts=[(0, 50), (100, 50)]), Wire(net="", pts=[(50, 0), (50, 100)])]
    r = readability(sch)
    assert r["crossings"] == 1
    assert "crossings_rail" in r and "crossings_same_net" in r and "netless_wires" in r, sorted(r)
    assert r["netless_wires"] == 2
