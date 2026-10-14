"""I5 final contract (round 3, after the second review) -- additions to test_I5_component_attribution.py.

Final design: refine-logs/round3/I5_design.md (sections 5.3.2, 5.3.3, 5.3.7, 5.3.8, 5.3.9). Each test FAILS on the
round-2 code (HEAD 6ca9248) and pins one review must-fix:

  1. a CP-SAT run that ends UNKNOWN (deterministic budget exhausted, no solution yet) is NOT a symmetry failure: it must
     be recorded as such and re-solved with the feasible lemma hint, keeping every consistent pair hard
     (place.py:333-335 treats any non-OPTIMAL/FEASIBLE status as 'symmetry over-constrained');
  2. an ambiguous clique (>= 3 interchangeable devices on one common node; ag1197 has a 9-device component with 33
     recognised pairs) enforces NO pair -- never a greedy or confidence-ordered pick -- and records why;
  3. orientation is a factor with explicit levels: 'none' (every device in its default orientation, pairs included)
     and 'mirror_only' (pairs mirrored, nothing else chosen), so 'router + realization' contrasts can hold it fixed;
  4. the contact audit used to diagnose external routers (T-contacts, pin touches, collinear overlaps between
     different nets) is a library function, not an analysis script;
  5. slot mapping of a foreign drawing (placers.from_drawing) reports its fidelity and the column threshold used;
  6. the selection score can exclude a term, so search gains are reported on an outcome the selector did not see.

Run on the server:
  PYTHONPATH=<dev>/src PYTHONHASHSEED=0 N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=2 <python> -m pytest -q test_I5_final_contract.py
"""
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
from n2s.netlist import parse_netlist  # noqa: E402
from n2s.recognize import recognize  # noqa: E402

TRANSISTORS = ("nmos", "pmos", "npn", "pnp")

# a clean five-transistor OTA: exactly one differential pair (M1, M2) and one mirror load (M3, M4)
FIVE_T = """* 5T OTA
M1 x inp tail 0 nmos
M2 out inn tail 0 nmos
M3 x x vdd vdd pmos
M4 out x vdd vdd pmos
M5 tail vb 0 0 nmos
.end"""

# four interchangeable branches on one tail: 6 pairwise 'differential pairs', no unique pairing (K4 clique)
FOUR_TAIL = """* four devices on one tail
M1 o1 i1 tail 0 nmos
M2 o2 i2 tail 0 nmos
M3 o3 i3 tail 0 nmos
M4 o4 i4 tail 0 nmos
M5 tail vb 0 0 nmos
R1 vdd o1 1k
R2 vdd o2 1k
R3 vdd o3 1k
R4 vdd o4 1k
.end"""


def _norm(p):
    return tuple(sorted(p))


# ------------------------------------------------------------------------------------------- 1. UNKNOWN != infeasible
def test_unknown_status_is_not_a_symmetry_fallback(monkeypatch):
    """First solve returns UNKNOWN (budget exhausted). The placer must record it, re-solve WITH symmetry (lemma hint /
    larger deterministic budget), and keep the consistent pairs hard."""
    calls = {"n": 0}
    sym_flags = []
    Orig = P.cp_model.CpSolver

    class FirstUnknown(Orig):
        def Solve(self, *a, **k):  # noqa: N802 -- ortools API name
            calls["n"] += 1
            if calls["n"] == 1:
                return P.cp_model.UNKNOWN
            return super().Solve(*a, **k)
    monkeypatch.setattr(P.cp_model, "CpSolver", FirstUnknown)
    orig_single = P._place_single

    def spy(*a, **k):
        sym_flags.append(k.get("use_symmetry", a[5] if len(a) > 5 else True))
        return orig_single(*a, **k)
    monkeypatch.setattr(P, "_place_single", spy)

    c = parse_netlist(FIVE_T, "five_t")
    st = recognize(c)
    assert ("M1", "M2") in {_norm(p) for p in st.sym_pairs}, "precondition: (M1, M2) is recognised"
    pl = P.place(c, st, seed=0, islands=False)
    assert False not in sym_flags, f"UNKNOWN was treated as 'symmetry over-constrained' (place.py:333-335): {sym_flags}"
    fb = [str(f).lower() for f in (getattr(pl, "fallbacks", None) or [])]
    assert any("unknown" in f for f in fb), f"Placement does not record the UNKNOWN solve: fallbacks={fb}"
    enf = {_norm(p) for p in (getattr(pl, "symmetry_enforced", None) or [])}
    assert ("M1", "M2") in enf, f"consistent pair not kept hard after an UNKNOWN solve: enforced={enf}"
    assert pl.row["M1"] == pl.row["M2"], "M1/M2 not on one row"


# ------------------------------------------------------------------------------------------- 2. ambiguous clique
def test_ambiguous_clique_enforces_no_pair_and_records_why():
    c = parse_netlist(FOUR_TAIL, "four_tail")
    st = recognize(c)
    pl = P.place(c, st, seed=0, islands=False)
    enf = [_norm(p) for p in (getattr(pl, "symmetry_enforced", None) or [])]
    drop = {_norm(p): str(r) for p, r in (getattr(pl, "symmetry_dropped", None) or {}).items()}
    clique = {("M1", "M2"), ("M1", "M3"), ("M1", "M4"), ("M2", "M3"), ("M2", "M4"), ("M3", "M4")}
    in_clique = [p for p in enf if p in clique]
    assert not in_clique, f"an arbitrary pair of an ambiguous 4-clique was enforced: {in_clique}"
    recorded = {p for p in clique if p in drop or p not in {_norm(q) for q in st.sym_pairs}}
    assert recorded == clique, f"clique pairs not accounted for: dropped={drop}"
    assert all(any(w in drop[p] for w in ("ambiguous", "bank", "conflict")) for p in clique if p in drop), drop


# ------------------------------------------------------------------------------------------- 3. orientation levels
@pytest.mark.parametrize("level", ["none", "mirror_only"])
def test_orientation_levels_are_explicit(level):
    from n2s.config import EngineConfig
    c = parse_netlist(FIVE_T, "five_t")
    st = recognize(c)
    pl = P.place(c, st, seed=0, islands=False, cfg=EngineConfig(gate_side=level))
    flipped = {d.name for d in c.devices if d.kind in TRANSISTORS and pl.flipH.get(d.name)}
    if level == "none":
        assert flipped == set(), f"gate_side='none' still flips {sorted(flipped)}"
    else:
        assert flipped <= {"M1", "M2", "M3", "M4"} and len(flipped & {"M1", "M2"}) == 1, \
            f"gate_side='mirror_only' must mirror pairs and choose nothing else: flipped={sorted(flipped)}"
        assert "M5" not in flipped


# ------------------------------------------------------------------------------------------- 4. contact audit
def test_contact_audit_counts_contacts_between_different_nets():
    from n2s.metrics import contact_audit
    from n2s.schematic import Schematic, Wire
    sch = Schematic(name="x")
    sch.wires = [Wire(net="a", pts=[(0, 50), (100, 50)]),       # net a, horizontal
                 Wire(net="b", pts=[(50, 0), (50, 50)]),        # net b ENDS on net a: a T-contact = short
                 Wire(net="c", pts=[(0, 80), (100, 80)]),
                 Wire(net="d", pts=[(60, 80), (140, 80)]),      # collinear overlap of c and d = short
                 Wire(net="e", pts=[(200, 0), (200, 100)]),
                 Wire(net="f", pts=[(150, 50), (250, 50)])]     # proper crossing: not a contact
    r = contact_audit(sch)
    assert r["t_contact"] == 1 and r["overlap"] == 1 and r["pin_touch"] == 0, r


# ------------------------------------------------------------------------------------------- 5. slot mapping fidelity
def test_from_drawing_reports_fidelity_and_threshold():
    from n2s.placers import PLACERS
    from n2s.realize import realize
    c = parse_netlist(FIVE_T, "five_t")
    st = recognize(c)
    src = realize(c, P.place(c, st, seed=0, islands=False), st)
    pl = PLACERS["from_drawing"](c, st, source=src, col_gap=45)
    fid = getattr(pl, "fidelity", None) or {}
    assert {"tau_x", "tau_y", "col_gap"} <= set(fid), fid
    assert fid["tau_x"] > 0.9 and fid["tau_y"] > 0.9, f"re-mapping ANCHOR's own drawing must keep its order: {fid}"


# ------------------------------------------------------------------------------------------- 6. selection on held-out terms
def test_selection_score_can_exclude_the_reported_outcome():
    from n2s.agent import score
    ev = {"exact_strict": True, "symbol_overlaps": 0, "wire_through_symbol": 0, "collinear_overlaps": 0,
          "dangling_ends": 0, "crossings": 7, "bends": 10, "wirelength": 1000, "convention_score": 0.9,
          "n_labels": 2, "area_per_dev": 1000, "n_dev": 5}
    full = score(ev)
    held = score(ev, exclude=("crossings",))
    assert abs((full - held) - 7) < 1e-9, (full, held)
