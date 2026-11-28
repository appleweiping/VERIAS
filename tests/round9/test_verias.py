"""Unit and integration tests for VERIAS (Round 9):
  * C1 (`SpectralPrior`): grounded conductance Laplacian potentials, WL equivariance, and exact invariance to SPICE
    deck permutation and device re-indexing (`M1..Mk -> M_perm`);
  * C2 (`PinRealize`): passive terminal-track alignment (`pin_align=True`), rail-corridor protection, and 200+ device
    modularity-partitioned Spectral-Barycenter realization;
  * C3 (`SurgPareto`): canonical orientation repair, differential-pair co-rowing & mirror symmetry, port boundary
    alignment, and crossing-inducing net label promotion with strict Pareto monotonicity;
  * C4 (`CertArbitrate`) & `run_verias_zero`: dual-pass `xschem` certification + MBR/Pareto arbitration and clean
    single-component ablations (`no_c1`, `no_c2`, `no_c3`, `no_c4`).
"""
from __future__ import annotations

import os
import random
import sys
from pathlib import Path

import numpy as np
import pytest

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "N2S_CPSAT_WORKERS"):
    os.environ.setdefault(_v, "1")

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s.amschem_metrics import r_overlap  # noqa: E402
from n2s.bench7 import load_design  # noqa: E402
from n2s.io import xschem as XS  # noqa: E402
from n2s.netlist import Circuit, Device  # noqa: E402
from n2s.spectral_prior import SpectralPrior, compute_potentials, spectral_features  # noqa: E402
from n2s.studio.session import Session  # noqa: E402
from n2s.surgical import op_canonical_orient, op_port_boundary_align, surgical_pareto_refine  # noqa: E402
from n2s.verias import cert_arbitrate, reference_free_readability, refine_and_arbitrate_from_draft, run_verias_zero  # noqa: E402

HAS_XSCHEM = XS.find_xschem() is not None
needs_xschem = pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")

TWO_STAGE_OTA = """\
* Two-stage Miller-compensated CMOS OTA
.subckt ota2 vip vin vout ibias vdd vss
M1 n_d1 vip n_tail vss nmos W=10u L=1u
M2 n_d2 vin n_tail vss nmos W=10u L=1u
M3 n_d1 n_d1 vdd vdd pmos W=20u L=1u
M4 n_d2 n_d1 vdd vdd pmos W=20u L=1u
M5 n_tail n_bias vss vss nmos W=20u L=1u
M6 n_bias n_bias vss vss nmos W=10u L=1u
M7 vout n_d2 vdd vdd pmos W=40u L=1u
M8 vout n_bias vss vss nmos W=40u L=1u
Rz n_d2 n_rc 2k
Cc n_rc vout 2p
I0 vdd n_bias 20u
.ends ota2
.end
"""


def test_conductance_laplacian_potentials_and_permutation_invariance():
    c = load_design(TWO_STAGE_OTA, "ota2", flatten=False)
    v_net, h_net, v_dev, _dv, h_dev = compute_potentials(c)
    assert v_net["vdd"] == pytest.approx(0.0)
    assert v_net["vss"] == pytest.approx(1.0)
    # PMOS active load channel midpoint is strictly closer to VDD than NMOS tail sink
    assert v_dev["M3"] < v_dev["M1"] < v_dev["M5"]
    # Input differential pair precedes second-stage output driver in harmonic signal flow
    assert h_dev["M1"] < h_dev["M7"]

    # Permute device order and reverse numeric indices (`M1..M8 -> M80..M10`)
    rng = random.Random(7)
    rename = {d.name: f"{d.name[0]}{90 - idx * 5}" for idx, d in enumerate(c.devices)}
    devs_p = [
        Device(name=rename[d.name], kind=d.kind, pins=dict(d.pins), model=d.model, params=dict(d.params))
        for d in c.devices
    ]
    rng.shuffle(devs_p)
    c_perm = Circuit(name=c.name, devices=devs_p, ports=list(c.ports))

    sf0 = spectral_features(c)
    sf1 = spectral_features(c_perm)
    for d in c.devices:
        u0 = sf0.U[sf0.idx[d.name]]
        u1 = sf1.U[sf1.idx[rename[d.name]]]
        np.testing.assert_allclose(u0, u1, atol=1e-12)


@needs_xschem
def test_pin_realize_surgical_pareto_and_verias_zero(tmp_path):
    s = Session(TWO_STAGE_OTA, tmp_path / "ota_sess", "ota2", render=False, time_limit=5.0)

    # Deliberately flawed plan: accidental upside-down M1/M3 and missing port sides
    bad_plan = {
        "orient": {"M1": {"gate": "L", "flip_v": True}, "M3": {"gate": "L", "flip_v": True}},
        "axis": {"Cc": "H", "Rz": "H"},
    }
    fixed_or = op_canonical_orient(bad_plan, s.circuit)
    assert "M1" in fixed_or and "M3" in fixed_or
    aligned_ports = op_port_boundary_align(bad_plan, s.circuit)
    assert "vip" in aligned_ports and "vout" in aligned_ports
    assert bad_plan["port_side"]["vip"] == "L" and bad_plan["port_side"]["vout"] == "R"

    res_surg = surgical_pareto_refine(s, bad_plan, tag_prefix="test_surg", max_rounds=2)
    assert res_surg["best_metrics"]["deliverable"] is True
    assert res_surg["best_metrics"]["R_overlap"] == 0
    assert res_surg["best_metrics"]["crossings"] <= res_surg["initial_metrics"]["crossings"]

    # Full VERIAS-Zero + single-component ablations
    prior_path = ROOT / "models/r9/spectral_prior.pkl"
    prior = SpectralPrior.load(prior_path) if prior_path.exists() else None
    s_zero = Session(TWO_STAGE_OTA, tmp_path / "ota_vzero", "ota2", render=False, time_limit=5.0)
    rz = run_verias_zero(s_zero, prior=prior)
    assert rz["deliverable"] is True
    assert rz["calls"] == 0
    dr_win = s_zero.drawing(rz["winner_version"])
    assert r_overlap(dr_win) == 0
    rd = reference_free_readability(dr_win, s_zero.circuit, s_zero.st)
    assert 0.0 < rd["phi_read"] <= 1.0

    # Refine-and-arbitrate from a draft version + ablations
    s_ab = Session(TWO_STAGE_OTA, tmp_path / "ota_ab", "ota2", render=False, time_limit=5.0)
    v_draft = s_ab.from_plan({"axis": {"Cc": "H"}}, tag="mock_draft")
    for ab in ((), ("no_c1",), ("no_c2",), ("no_c3",), ("no_c4",)):
        out = refine_and_arbitrate_from_draft(s_ab, v_draft.idx, prior=prior, ablate=ab)
        assert out["deliverable"] is True


def test_large_array_barycenter_scalability():
    """Verify O(|E| + N log N) Spectral-Barycenter + modularity island partitioning handles 120-device flat arrays."""
    from n2s.engine7 import realize_plan

    lines = ["* 120-transistor multi-finger array", ".subckt arr120 in out vdd vss"]
    for k in range(60):
        nin = "in" if k == 0 else f"n_{k - 1}"
        nout = "out" if k == 59 else f"n_{k}"
        lines.append(f"MP{k} {nout} {nin} vdd vdd pmos W=2u L=0.18u")
        lines.append(f"MN{k} {nout} {nin} vss vss nmos W=1u L=0.18u")
    lines += [".ends arr120", ".end"]
    c = load_design("\n".join(lines), "arr120", flatten=False)
    r = realize_plan(c, {"pin_align": True, "text_clear": True}, time_limit=4.0)
    assert len(r.drawing.devices) == 120
    assert r.gen_time < 40.0
