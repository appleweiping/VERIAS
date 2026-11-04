"""Actual native text needs the same explicit primitive interpretation context.

Captured text below is the real run-01 CDB six-MOS OTA xschem output, with only
the machine-local sch_path comment omitted. Tests never repair its pin/value
data from source metadata. The historical default recognizes generic ALIGN
masters; explicit callbacks define strict admission and suppress that fallback.
Registry interpretation does not supply model cards.
"""
from __future__ import annotations

import os
from pathlib import Path
import shutil

import pytest

from n2s.align_inputs import align_registry
from n2s.eda import xschem as X
from n2s.netlist import parse_top
from scripts.verify_align_ngspice import compare_pin_fidelity


ROOT = Path(__file__).resolve().parents[2]
CAPTURED = """.subckt cdb_lfa_five_transistor_ota vinn_ota vinp_ota vout_ota id_ota vdd_ota vss_ota
*.PININFO vinn_ota:B vinp_ota:B vout_ota:B id_ota:B vdd_ota:B vss_ota:B
xp0 net19 net19 vdd_ota vdd_ota pmos m=5 l=14e-9 nfin=4 nf=1
xp1 vout_ota net19 vdd_ota vdd_ota pmos m=5 l=14e-9 nfin=4 nf=1
xn0 net19 vinp_ota net017 vss_ota nmos m=5 l=14e-9 nfin=18 nf=1
xn1 vout_ota vinn_ota net017 vss_ota nmos m=5 l=14e-9 nfin=18 nf=1
xn3 id_ota id_ota vss_ota vss_ota nmos m=1 l=14e-9 nfin=8 nf=1
xn2 net017 id_ota vss_ota vss_ota nmos m=5 l=14e-9 nfin=8 nf=1
.ends
.end
"""


@pytest.fixture
def source():
    path = ROOT / "data/align_pairs/cdb_lfa_five_transistor_ota/five_transistor_OTA.sp"
    return parse_top(path.read_text(), "cdb_lfa_five_transistor_ota", top="five_transistor_OTA",
                     title=False, profile="r3", registry=align_registry)


def test_captured_actual_six_mos_respects_disabled_default_and_explicit_registry(source):
    disabled = X.parse_xschem_netlist(CAPTURED, registry=False)
    assert len(disabled.devices) == 6
    assert all(d.kind == "subckt" for d in disabled.devices)
    assert compare_pin_fidelity(source, disabled)["status"] == "failed"
    # Claude's existing legacy generic registry includes the literal nmos/pmos
    # masters. This default is distinct from the explicit strict callback below.
    default = X.parse_xschem_netlist(CAPTURED)
    assert sorted(d.kind for d in default.devices) == ["nmos"] * 4 + ["pmos"] * 2
    assert compare_pin_fidelity(source, default)["status"] == "passed"
    assert default.models == {}
    actual = X.parse_xschem_netlist(CAPTURED, registry=align_registry)
    assert len(actual.devices) == 6
    assert sorted(d.kind for d in actual.devices) == ["nmos"] * 4 + ["pmos"] * 2
    assert compare_pin_fidelity(source, actual)["status"] == "passed"
    assert actual.models == {}  # A primitive registry is not a simulation model.
    assert actual.meta["xschem_netlist"] == CAPTURED


@pytest.mark.parametrize("master", ["custom_mos", "nmos_unbound_vendor"])
def test_registry_does_not_guess_unknown_actual_master(source, master):
    changed = CAPTURED.replace("vss_ota nmos m=5", f"vss_ota {master} m=5", 1)
    actual = X.parse_xschem_netlist(changed, registry=align_registry)
    device = next(d for d in actual.devices if d.name == "xn0")
    assert device.kind == "subckt" and device.model.text == master
    assert compare_pin_fidelity(source, actual)["status"] == "failed"


@pytest.mark.parametrize("before,after", [
    ("xn0 net19 vinp_ota net017", "xn0 net19 vinn_ota net017"),
    ("nfin=18 nf=1", "nfin=19 nf=1"),
])
def test_actual_pin_and_value_edits_are_not_repaired_by_context(source, before, after):
    side = {"cell": "cdb_lfa_five_transistor_ota", "labels": list(source.nets()),
            "pins": {d.name: dict(d.pins) for d in source.devices}}
    actual = X.parse_xschem_netlist(CAPTURED.replace(before, after, 1), sidecar=side,
                                    registry=align_registry)
    report = compare_pin_fidelity(source, actual)
    assert report["status"] == "failed"
    assert any(x["code"] in ("OrderedPinMismatch", "AttributeMismatch") for x in report["issues"])


@pytest.mark.parametrize("bundle", (False, True))
def test_renetlist_forwards_registry_through_text_and_directory_paths(source, tmp_path, monkeypatch, bundle):
    monkeypatch.setattr(X, "run_xschem", lambda *args, **kwargs: CAPTURED)
    if bundle:
        (tmp_path / "cell.sch").write_text(X.XSCHEM_HEADER + "\nG {}\n")
        argument = tmp_path
    else:
        argument = X.XSCHEM_HEADER + "\nG {}\n"
    actual = X.renetlist(argument, registry=align_registry)
    assert compare_pin_fidelity(source, actual)["status"] == "passed"


@pytest.mark.skipif(not (os.environ.get("N2S_XSCHEM") or shutil.which("xschem")),
                    reason="actual xschem required for native integration")
def test_real_xschem_netlister_retains_x_called_mos_and_uses_registry(source, tmp_path):
    from n2s.config import profile
    from n2s.pipeline import generate
    sch, _, _ = generate(source, cfg=profile("r3"), time_limit=1, seed=0)
    bundle = tmp_path / "bundle"
    X.write_bundle(sch, source, bundle)
    actual = X.renetlist(bundle, registry=align_registry)
    assert any(line.lower().startswith("xn") for line in actual.meta["xschem_netlist"].splitlines())
    assert compare_pin_fidelity(source, actual)["status"] == "passed"
    assert actual.models == {}
