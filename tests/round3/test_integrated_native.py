"""The native netlister must preserve the selected source cell and its context."""
import os
import re
import shutil

import pytest

from n2s.config import profile
from n2s.eda import xschem as X
from n2s.graph import verify
from n2s.netlist import parse_top
from n2s.pipeline import generate
from n2s.reverify import reverify


EXE = os.environ.get("N2S_XSCHEM") or shutil.which("xschem")
pytestmark = pytest.mark.skipif(not EXE, reason="xschem is required for an independent native round trip")

CONTEXT = """* selected top with effective deck context
.param rload=1k
.model nch nmos (level=1)
.global vdd
.option reltol=0.001
.subckt amplifier vin vout vss
R1 vdd vout {rload}
M1 vout vin vss vss nch w=1u l=0.18u
.ends amplifier
.end
"""

# ALIGN-public/examples/five_transistor_ota/five_transistor_ota.sp.
FIVE_T = """.subckt five_transistor_ota vbias vss vdd von vin vip
mn1 tail vbias vss vss n w=270e-9 l=20e-9 nfin=4 nf=2 m=8
mn2 von vin tail vss n w=270e-9 l=20e-9 nfin=4 nf=2 m=16
mn3 vop vip tail vss n w=270e-9 l=20e-9 nfin=4 nf=2 m=16
mp4 von vop vdd vdd p w=270e-9 l=20e-9 nfin=4 nf=2 m=4
mp5 vop vop vdd vdd p w=270e-9 l=20e-9 nfin=4 nf=2 m=4
.ends five_transistor_ota
"""


def native(deck, name, tmp_path):
    source = parse_top(deck, name=name, profile="r3")
    sch, _, _ = generate(source, cfg=profile("r3"), time_limit=1)
    output = X.write_bundle(sch, source, tmp_path / name)
    return source, output


@pytest.mark.parametrize("deck,name", [(CONTEXT, "amplifier"), (FIVE_T, "five_transistor_ota")])
def test_selected_top_roundtrip_preserves_devices_interface_and_context(deck, name, tmp_path):
    source, output = native(deck, name, tmp_path)
    actual = X.renetlist(output.parent, exe=EXE)
    verdict = verify(source, actual)
    assert len(actual.devices) == len(source.devices)
    assert verdict.verified and verdict.exact_attr is True, verdict.issues
    assert actual.ports == source.ports
    assert actual.globals == source.globals
    assert reverify(output, source=source).verified


@pytest.mark.parametrize("deleted", ["all", "vdd"])
def test_deleted_native_ports_cannot_be_restored_by_the_sidecar(tmp_path, deleted):
    source, output = native(FIVE_T, "five_transistor_ota", tmp_path)
    text = output.read_text()
    removed = "\n".join(line for line in text.splitlines()
                        if not (any(f"devices/{kind}.sym" in line for kind in ("ipin", "opin", "iopin"))
                                and (deleted == "all" or re.search(rf"\blab={deleted}(?:\s|\}})", line)))) + "\n"
    actual = X.renetlist(removed, exe=EXE)
    assert actual.ports == [] if deleted == "all" else deleted not in actual.ports
    report = reverify(removed, source=source)
    assert not report.verified
    assert "PortMissing" in {i.code for i in report.issues}
    if deleted != "all":
        assert any(i.code == "PortMissing" and i.ref == deleted for i in report.issues)


def test_undeclared_supply_is_not_promoted_to_a_global(tmp_path):
    source, output = native(FIVE_T, "five_transistor_ota", tmp_path)
    actual = X.renetlist(output.parent, exe=EXE)
    assert not source.globals - {"0"} and not actual.globals - {"0"}
    assert ".GLOBAL" not in actual.meta["xschem_netlist"].upper()


def test_changed_native_interface_order_is_rejected(tmp_path):
    source, output = native(FIVE_T, "five_transistor_ota", tmp_path)
    lines = output.read_text().splitlines()
    indices = [i for i, line in enumerate(lines)
               if any(f"devices/{kind}.sym" in line for kind in ("ipin", "opin", "iopin"))]
    a, b = indices[0], indices[1]
    lines[a], lines[b] = lines[b], lines[a]
    edited = "\n".join(lines) + "\n"
    actual = X.renetlist(edited, exe=EXE)
    assert set(actual.ports) == set(source.ports) and actual.ports != source.ports
    report = reverify(edited, source=source)
    assert not report.verified and "PortMisbound" in {i.code for i in report.issues}


def test_actual_global_declarations_participate_in_the_native_contract():
    source = X.parse_xschem_netlist("**.subckt probe vin vout\nR1 vin vout 1k\nR2 vout 0 2k\n.end")
    changed = X.parse_xschem_netlist("**.subckt probe vin vout\nR1 vin vout 1k\nR2 vout 0 2k\n.global vout\n.end")
    assert changed.globals == {"0", "vout"}
    assert not verify(source, changed).verified
