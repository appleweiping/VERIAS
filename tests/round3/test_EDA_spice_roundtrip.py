"""WP-E (EDA): names, pragmas and the SPICE writer. Property under test (ROUND3_PLAN.md §2.3, I7 §4.5):
parse(write_spice(c)) == c, attribute-exact and with identical names, over a randomized grammar table.

`read_spice` = netlist.parse_netlist + the '*n2s:map' pragmas; once the front end (WP-A) applies the pragmas inside
parse_netlist(restore_names=True), the same assertions hold for parse_netlist(c.to_spice()).
Run: PYTHONPATH=src python -m pytest -q tests/round3/test_EDA_spice_roundtrip.py
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from n2s import semantics as S  # noqa: E402
from n2s.eda import names as N  # noqa: E402
from n2s.eda.spice_out import read_spice, write_spice, write_spice_map  # noqa: E402
from n2s.netlist import Circuit, Device, parse_netlist  # noqa: E402


def _txt(v):
    return "" if v is None else str(getattr(v, "text", v))


def _raw(c):
    """IR content compared attribute-exact: name -> (kind, pins, model text, params text without helper keys)."""
    return {d.name: (d.kind, dict(d.pins), _txt(d.model),
                     {k: _txt(v) for k, v in (d.params or {}).items() if k != "inst"})
            for d in c.devices}


def _sem(c):
    return {d.name: (S.signature(d), tuple(d.pins.items()), tuple(sorted(S.raw_refs(d).items())))
            for d in c.devices}


# ----------------------------------------------------------------------------------------------- emit_name / NameMap
def _dev(name, kind, pins, model="", params=None, **kw):
    return Device(name=name, kind=kind, pins=pins, model=model, params=params or {}, **kw)


def test_emit_name_identity_when_legal():
    assert N.emit_name(_dev("R1", "res", {"p": "a", "n": "b"}), "spice") == "R1"
    assert N.emit_name(_dev("m1", "nmos", {}), "spice") == "m1"
    assert N.emit_name("vout", "spice") == "vout"
    assert N.emit_name(_dev("I5", "subckt", {}), "drawio") == "I5"


def test_emit_name_letter_prefix_and_flattened_path():
    assert N.emit_name(_dev("I5", "subckt", {}), "spice") == "XI5"           # AnalogGenie Spectre instance
    assert N.emit_name(_dev("xI0/MN0", "nmos", {}, path=("xI0", "MN0")), "spice") == "M.xI0.MN0"
    assert N.emit_name(_dev("xI0/MN0", "nmos", {}), "ngspice") == "M.xI0.MN0"    # path from the name
    assert N.emit_name(_dev("load", "res", {}), "spice") == "Rload"
    assert N.emit_name(_dev("XM1", "nmos", {}, letter="X", spiceprefix="X"), "spice") == "XM1"   # X-called PDK MOS


def test_emit_name_legalizes_nets_per_format():
    assert N.emit_name("a b", "spice") == "a_b"
    assert N.emit_name("d[3]", "xschem") == "d_3_"
    assert N.emit_name("d[3]", "spice") == "d[3]"
    assert N.emit_name("a b", "drawio") == "a b"


def test_build_map_rejects_collisions():
    c = Circuit("c", [_dev("load", "res", {"p": "a", "n": "0"}), _dev("Rload", "res", {"p": "a", "n": "0"})])
    with pytest.raises(ValueError, match="collision"):
        N.build_map(c, "spice")
    c2 = Circuit("c", [_dev("R1", "res", {"p": "a b", "n": "a_b"})])
    with pytest.raises(ValueError, match="collision"):
        N.build_map(c2, "spice")
    c3 = Circuit("c", [_dev("R1", "res", {"p": "A", "n": "a"})])        # SPICE nodes are case-insensitive
    with pytest.raises(ValueError, match="collision"):
        N.build_map(c3, "spice")


def test_pragmas_round_trip_any_ir_name():
    nm = N.NameMap("spice", {"I 5%": "XI_5_", "R1": "R1"}, {"net a": "net_a", "0": "0"})
    lines = N.map_pragmas(nm)
    assert lines == ["*n2s:map inst XI_5_ I%205%25", "*n2s:map net net_a net%20a"]
    back, _ = N.parse_pragmas("\n".join(lines))
    assert back.inst == {"I 5%": "XI_5_"} and back.net == {"net a": "net_a"}
    assert N.NameMap.from_dict(nm.to_dict()) == nm
    inv_i, inv_n = nm.inverse()
    assert inv_i["XI_5_"] == "I 5%" and inv_n["net_a"] == "net a"


# ----------------------------------------------------------------------------------------------- acceptance-style
SRC = """* sized stage with a current-controlled source
.model nch nmos level=1
M1 out in 0 0 nch W=2u L=0.18u m=4
R1 vdd out 10k
Vsense vdd x 0
C1 x 0 1p
F1 out 0 Vsense 2
E1 y 0 out 0 10
.end"""

AG_LIKE = "M0 (out in VSS VSS) nmos4\nI5 (out mid) TRANSMISSION_GATE\nR1 (mid VSS) resistor\n"
HIER = """.subckt inv a y vdd vss
MN0 y a vss vss nmos
MP0 y a vdd vdd pmos
.ends inv
xI0 in mid vdd 0 inv
xI1 mid out vdd 0 inv
.end"""


def test_writer_round_trip_preserves_models_and_parameters():
    """test_I7_output_fidelity.py::test_I7_spice_writer_roundtrip_preserves_models_and_parameters through write_spice."""
    c = parse_netlist(SRC, "src")
    c2 = read_spice(write_spice(c), "rt")
    assert _raw(c2) == _raw(c), write_spice(c)
    assert _sem(c2) == _sem(c)


@pytest.mark.parametrize("case", ["spectre_subckt_instance", "flattened_hierarchy"])
def test_writer_round_trip_keeps_instance_identity(case):
    """test_I7_identity_and_names.py::test_I7_spice_writer_round_trip_keeps_instance_identity through write_spice."""
    c = parse_netlist(AG_LIKE, "ag") if case == "spectre_subckt_instance" else parse_netlist(HIER, "inv2", flatten=True)
    text = write_spice(c)
    c2 = read_spice(text, "rt")
    assert {d.name for d in c2.devices} == {d.name for d in c.devices}, text
    assert set(c2.nets()) == set(c.nets())
    assert _sem(c2) == _sem(c), text


def test_write_spice_does_not_mutate_and_is_deterministic():
    c = parse_netlist(AG_LIKE, "ag")
    before = _raw(c)
    a, b = write_spice(c), write_spice(c)
    assert a == b and _raw(c) == before
    assert "*n2s:map inst XI5 I5" in a and a.splitlines()[0].startswith("*") and a.rstrip().endswith(".end")
    text, nm = write_spice_map(c, store=True)
    assert text == a and c.name_map is nm and nm.inst["I5"] == "XI5"


def test_pragma_free_deck_reads_as_itself():
    c = parse_netlist(SRC, "src")
    assert "*n2s:map" not in write_spice(c)


# ----------------------------------------------------------------------------------------------- randomized grammar table
NMODELS = ["nch", "nch_lvt", "nmos_hv", "sky130_fd_pr__nfet_01v8", "nfet"]
PMODELS = ["pch", "pch_lvt", "pmos_hv", "sky130_fd_pr__pfet_01v8", "pfet"]
NUMS = ["1", "2.5", "10k", "4.7k", "1meg", "100", "1p", "0.18u", "2u", "15n", "3.3", "1e-12", "220", "0.5m"]
SRCV = ["1.8", "DC 1.8", "DC 0 AC 1", "SIN(0 1 1k)", "PULSE(0 1.8 0 1n 1n 5n 10n)", "AC 1", "0"]


def _rand_name(rng, letter, used):
    while True:
        tail = "".join(rng.choice("abcdefghjkmnpqrstuvwxyz0123456789_") for _ in range(rng.randint(1, 5)))
        nm = (letter if rng.random() < 0.6 else letter.lower()) + tail
        if nm.lower() not in used:
            used.add(nm.lower())
            return nm


def _rand_deck(seed):
    rng = random.Random(seed)
    used, nets_used = set(), set()
    pool = ["0", "vdd", "VSS", "out", "In1", "n1", "n2", "bias", "tail", "x_3", "Vref", "fb"]
    nets = rng.sample(pool, rng.randint(4, len(pool)))

    def net():
        n = rng.choice(nets)
        nets_used.add(n)
        return n

    def params(keys):
        out = []
        for k in keys:
            if rng.random() < 0.6:
                out.append(f"{k}={rng.choice(NUMS)}")
        return out

    lines = [f"* random deck {seed}"]
    vsrcs = []
    sub = rng.random() < 0.4
    if sub:
        lines += [".subckt cell a b c", "R1 a b 1k", "C1 b c 1p", ".ends cell"]
    for _ in range(rng.randint(3, 14)):
        k = rng.choice("MMQRRCLDVIEGFHX" if sub else "MMQRRCLDVIEGFH")
        if k in "FH" and not vsrcs:
            k = "V"
        nm = _rand_name(rng, k, used)
        if k == "M":
            pol = rng.random() < 0.5
            lines.append(" ".join([nm, net(), net(), net(), net(), rng.choice(NMODELS if pol else PMODELS)]
                                  + params(["W", "L", "m", "nf"])))
        elif k == "Q":
            lines.append(" ".join([nm, net(), net(), net(), rng.choice(["q2n3904", "npn1", "pnp_x", "qp"])]
                                  + params(["area", "m"])))
        elif k in "RCL":
            lines.append(" ".join([nm, net(), net(), rng.choice(NUMS)] + params(["m", "tc1"])))
        elif k == "D":
            lines.append(" ".join([nm, net(), net(), rng.choice(["d1n4148", "dz", "dmod"])] + params(["area"])))
        elif k in "VI":
            lines.append(" ".join([nm, net(), net(), rng.choice(SRCV)]))
            if k == "V":
                vsrcs.append(nm)
        elif k in "EG":
            lines.append(" ".join([nm, net(), net(), net(), net(), rng.choice(NUMS)]))
        elif k in "FH":
            lines.append(" ".join([nm, net(), net(), rng.choice(vsrcs), rng.choice(NUMS)]))
        elif k == "X":
            lines.append(" ".join([nm, net(), net(), net(), "cell"]))
    lines.append(".end")
    return "\n".join(lines)


@pytest.mark.parametrize("seed", range(60))
def test_randomized_parse_write_spice_round_trip(seed):
    deck = _rand_deck(seed)
    c = parse_netlist(deck, "r")
    text = write_spice(c)
    c2 = read_spice(text, "r")
    assert _raw(c2) == _raw(c), f"\n{deck}\n---\n{text}"
    assert _sem(c2) == _sem(c)
    assert write_spice(c2) == text                                 # a fixed point after one round


def _ir_fixture(seed):
    """IR built directly (names a deck could not carry without a map: flattened paths, illegal characters,
    letterless AnalogGenie names, illegal net characters)."""
    rng = random.Random(1000 + seed)
    nets = ["0", "vdd", "a b", "n(1)", "x=y", "out", "q;r", "in"]
    devs, used = [], set()
    for i in range(rng.randint(3, 10)):
        kind = rng.choice(["nmos", "pmos", "res", "cap", "vsrc", "subckt"])
        base = rng.choice(["I", "load", "xI0/MN", "X(1)", "M", "dev"]) + str(i)
        if base.lower() in used:
            continue
        used.add(base.lower())
        roles = {"nmos": "dgsb", "pmos": "dgsb", "res": "pn", "cap": "pn", "vsrc": "pn", "subckt": None}[kind]
        if roles is None:
            pins = {f"p{j}": rng.choice(nets) for j in range(rng.randint(2, 4))}
            model = "cellA"
            params = {"w": "1u"} if rng.random() < 0.5 else {}
        else:
            pins = {r: rng.choice(nets) for r in roles}
            model = {"nmos": "nch", "pmos": "pch"}.get(kind, "")
            params = {"w": "1u", "l": "0.18u"} if kind in ("nmos", "pmos") else {"value": rng.choice(NUMS)}
        path = tuple(base.split("/")) if "/" in base else ()
        devs.append(Device(name=base, kind=kind, pins=pins, model=model, params=params, path=path))
    return Circuit("ir", devs)


@pytest.mark.parametrize("seed", range(30))
def test_randomized_ir_names_round_trip(seed):
    c = _ir_fixture(seed)
    text = write_spice(c)
    c2 = read_spice(text, "ir")
    assert _raw(c2) == _raw(c), text
    assert sorted(d.name for d in c2.devices) == sorted(d.name for d in c.devices)
    for d in c2.devices:
        if "/" in d.name:
            assert d.path == tuple(d.name.split("/"))
