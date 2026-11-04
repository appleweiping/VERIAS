"""I7 (round 3, final) -- identity of instances and nets through every serialization, orientation of coupled /
initialised passives, continuation-line comments, duplicate names, and the LTspice reference read by an independent
reader. These are the reviewer's must-fix items 2a, 4, 5, 6 and 7 (refine-logs/round3/I7_design.md sections 4.2-4.6).

Every non-GUARD test asserts the CORRECT behaviour and FAILS on the round-2 code (dev checkout = repo HEAD 6ca9248).
Run on the server:
  PYTHONPATH=/media/lenovo/data2/netlist2schematic/dev/src \
  /media/lenovo/data2/anaconda3/envs/n2s/bin/python -m pytest -q test_I7_identity_and_names.py
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

DEV = Path(os.environ.get("N2S_DEV", "/media/lenovo/data2/netlist2schematic/dev"))
for p in (DEV / "src", Path(__file__).resolve().parents[2] / "src"):
    if p.exists() and str(p) not in sys.path:
        sys.path.insert(0, str(p))

from n2s import datasets as D  # noqa: E402
from n2s.graph import equivalent  # noqa: E402
from n2s.netlist import parse_netlist  # noqa: E402

RAW = Path("/media/lenovo/data2/netlist2schematic/data/raw")
WEAVE_VERIFY = Path("/media/lenovo/data2/netlist2schematic/tools/weave/cli/verify.js")
SPICE_LETTER = {"nmos": "M", "pmos": "M", "npn": "Q", "pnp": "Q", "res": "R", "cap": "C", "ind": "L", "diode": "D",
                "vsrc": "V", "isrc": "I", "vcvs": "E", "vccs": "G", "cccs": "F", "ccvs": "H", "subckt": "X"}


def _names(c):
    return {d.name for d in c.devices}


# ----------------------------------------------------------------------------- 2a. continuation-line comments
@pytest.mark.parametrize("text,inst,ok", [
    ("X1 a b mysub\n+ w=1u $ note here\n.subckt mysub p q\nR1 p q 1k\n.ends\n.end", "X1",
     lambda d: d.model == "mysub" and list(d.pins.values()) == ["a", "b"] and d.params.get("w") == "1u"),
    ("R1 a b\n+ 1k ; was r=2k before trim\n.end", "R1",
     lambda d: d.params.get("value") == "1k" and "r" not in d.params),
])
def test_I7_inline_comment_on_continuation_line_is_stripped(text, inst, ok):
    """netlist.py:183-192 strips inline comments from `line` but appends the pre-strip `s` of a '+' line."""
    try:
        c = parse_netlist(text, "t")
    except Exception as e:  # noqa: BLE001 -- an explicit rejection that names the statement is acceptable
        assert inst in str(e), str(e)[:300]
        return
    d = next(x for x in c.devices if x.name == inst)
    assert ok(d), f"comment text bound as tokens: {(d.name, d.kind, d.model, list(d.pins.values()), d.params)}"


# ----------------------------------------------------------------------------- duplicate instance names
@pytest.mark.parametrize("text", ["R1 a b 1k\nR1 b 0 2k\n.end",      # round 2: second one silently renamed R1_1
                                  "R1 a b 1k\nr1 b 0 2k\n.end"])     # round 2: two devices; SPICE names are case-insensitive
def test_I7_duplicate_instance_names_are_rejected(text):
    try:
        c = parse_netlist(text, "dup")
    except Exception as e:  # noqa: BLE001
        assert re.search(r"\bR1\b", str(e), re.I) and re.search(r"duplicate", str(e), re.I), str(e)[:300]
        return
    led = getattr(c, "ledger", None)
    rej = [s for s in (getattr(led, "statements", []) or []) if getattr(s, "disposition", "") == "rejected"]
    assert rej, f"duplicate instance silently kept/renamed: {sorted(_names(c))}"


# ----------------------------------------------------------------------------- 4. instance identity
AG_LIKE = "M0 (out in VSS VSS) nmos4\nI5 (out mid) TRANSMISSION_GATE\nR1 (mid VSS) resistor\n"
HIER = """.subckt inv a y vdd vss
MN0 y a vss vss nmos
MP0 y a vdd vdd pmos
.ends inv
xI0 in mid vdd 0 inv
xI1 mid out vdd 0 inv
.end"""


@pytest.mark.parametrize("case", ["spectre_subckt_instance", "flattened_hierarchy"])
def test_I7_spice_writer_round_trip_keeps_instance_identity(case):
    """Circuit.to_spice() (= write_spice) must not rename instances: AG 'I5' became 'XI5' (38/2950 AG circuits),
    ALIGN 'xI0_MN0' became 'MxI0_MN0' (11/34 designs). A reversible name map restores the IR names on re-read."""
    if case == "spectre_subckt_instance":
        c = parse_netlist(AG_LIKE, "ag")          # library default = fragment semantics (no title line)
    else:
        c = parse_netlist(HIER, "inv2", flatten=True)
    c2 = parse_netlist(c.to_spice(), "rt")
    assert _names(c2) == _names(c), f"identity changed: {sorted(_names(c) ^ _names(c2))}\n{c.to_spice()}"


# ----------------------------------------------------------------------------- 5. net names
OTA = """* five-transistor OTA with named internal nets
V1 VDD 0 1.8
Vb vbn 0 0.6
M1 n1 vinp tail 0 nch W=1u L=0.18u
M2 VOUT vinn tail 0 nch W=1u L=0.18u
M3 n1 n1 VDD VDD pch W=2u L=0.18u
M4 VOUT n1 VDD VDD pch W=2u L=0.18u
M5 tail vbn 0 0 nch W=2u L=0.36u
.end"""


def test_I7_renetlisted_drawing_reproduces_every_source_net_name():
    """Round 2: extract() names internal nets '_u1', '_u2'... and lower-cases labels (extract.py:74, 79, 142-148)
    although to_drawio writes the source name on every wire (drawio.py:98). On the final ALIGN drawings only
    315/558 source net names survive verbatim (r3/I7/r3final/I7_r3_probe.out, P2). Kept testbench lines
    (.ic v(tail), .meas v(VOUT)) and name-based simulation comparison need every name back, spelled as in the source."""
    from n2s.agent import realize_intent
    from n2s.drawio import read_drawio, to_drawio
    from n2s.extract import extract
    from n2s.recognize import recognize
    c = parse_netlist(OTA, "ota")
    sch, ev = realize_intent(c, recognize(c), {}, seed=0)
    assert ev["verified"] is True, "precondition: source pins, attributes and boundaries are preserved"
    e, _ = extract(read_drawio(to_drawio(sch)))
    src, got = set(c.nets()), set(e.nets())
    assert src == got, f"net names lost: {sorted(src - got)} -> {sorted(got - src)}"


# ----------------------------------------------------------------------------- 6. orientation
TRAFO = "V1 a 0 SINE(0 1 1k)\nL1 a 0 10u\n{L2}\nK1 L1 L2 0.99\nR1 b 0 1k\n.end"


def test_I7_reversed_transformer_winding_is_not_equivalent():
    """graph.py:26 maps every SYMMETRIC_2T kind (netlist.py:34, incl. 'ind') to the unordered role 't'. With K the
    dot convention makes inductor pin order part of the circuit: L2 b 0 and L2 0 b invert the secondary."""
    a = parse_netlist(TRAFO.format(L2="L2 b 0 10u"), "t1")
    b = parse_netlist(TRAFO.format(L2="L2 0 b 10u"), "t2")
    assert "K1" in _names(a) and "K1" in _names(b), f"coupling not represented: {sorted(_names(a))}"
    assert not equivalent(a, b, "strict"), "reversed winding reported equivalent"


def test_I7_capacitor_with_initial_condition_is_oriented():
    base = "V1 a 0 1\nR1 a b 1k\n{C1}\n.end"
    a = parse_netlist(base.format(C1="C1 b 0 1p ic=0.5"), "c1")
    b = parse_netlist(base.format(C1="C1 0 b 1p ic=0.5"), "c2")
    assert not equivalent(a, b, "strict"), "C ic=0.5 with swapped terminals reported equivalent"


def test_I7_GUARD_uncoupled_passives_stay_orientation_free():
    base = "V1 a 0 1\n{R1}\nL1 b 0 1u\n.end"
    a = parse_netlist(base.format(R1="R1 a b 1k"), "r1")
    b = parse_netlist(base.format(R1="R1 b a 1k"), "r2")
    assert equivalent(a, b, "strict")


# ----------------------------------------------------------------------------- 7. LTspice reference, independent reader
def _lt_items():
    if not (RAW / "circuits_ltspice").exists():
        pytest.skip("LTspice data only on the server")
    return D.circuits_ltspice()


@pytest.mark.skipif(not (WEAVE_VERIFY.exists() and shutil.which("node")), reason="Weave verify.js / node only on the server")
def test_I7_GUARD_ltspice_reference_connectivity_agrees_with_weave_reader():
    """The benchmark 'source netlist' of Circuits-LTSpice is built by OUR .asc reader (datasets.py:126-131), the same
    reader family that later reads drawings. Weave's verify.js parses the .asc independently (its own symbol table
    and wire union) and compares pin partitions. Round 2: 53/54 MATCH; the 54th has an instance whose name does
    not start with its SPICE letter (V source 'Mains_voltage'), which Weave's netlist grammar cannot express.
    The read_asc rewrite (values, K, directives) must keep this at 100% of the comparable files."""
    tmp = Path(tempfile.mkdtemp(prefix="i7lt_"))
    bad, comparable = [], 0
    for it in _lt_items():
        c, sch = it["circuit"], it["ref_schematic"]
        if any(d.name[:1].upper() != SPICE_LETTER.get(d.kind, "?") for d in c.devices):
            continue
        comparable += 1
        lines = ["* " + c.name]
        for d in c.devices:
            inst = sch.insts.get((getattr(d, "params", {}) or {}).get("inst"))
            nets = list(d.pins.values())
            if d.kind in ("nmos", "pmos") and inst is not None and inst.sym.name.endswith("_lt3"):
                nets = nets[:3] + [nets[2]]
            tail = {"nmos": "NMOS", "pmos": "PMOS", "npn": "NPN", "pnp": "PNP", "cccs": "Vdummy 1",
                    "ccvs": "Vdummy 1", "vsrc": "SINE(0 1 1k)", "isrc": "SINE(0 1 1k)"}.get(d.kind, "1")
            lines.append(f"{d.name} {' '.join(nets)} {tail}")
        nf = tmp / (c.name + ".net")
        nf.write_text("\n".join(lines + [".end"]))
        r = subprocess.run(["node", str(WEAVE_VERIFY), str(nf), it["path"]], capture_output=True, text=True, timeout=60)
        part = [l for l in r.stdout.splitlines() if l.startswith(("missing net", "extra net"))]
        if part or "MATCH=" not in r.stdout:
            bad.append((c.name, part[:3] or r.stderr[-200:]))
    assert comparable >= 50 and not bad, f"our LTspice reading disagrees with Weave's on {len(bad)}/{comparable}: {bad[:5]}"


def test_I7_ltspice_values_match_an_independent_symattr_scan():
    """Values of the LTspice reference must equal the SYMATTR text of the .asc, read here by an independent 10-line
    scanner (round 2: all 468 'SYMATTR Value*' lines of the 54 included files are dropped)."""
    missing, total = [], 0
    for it in _lt_items():
        vals, cur = {}, None
        for ln in Path(it["path"]).read_text(errors="ignore").splitlines():
            t = ln.split(None, 2)
            if t and t[0] == "SYMBOL":
                cur = {}
            elif len(t) == 3 and t[0] == "SYMATTR" and cur is not None:
                cur[t[1]] = t[2].strip()
                if t[1] == "InstName":
                    vals[t[2].strip()] = cur
        devs = {d.name: d for d in it["circuit"].devices}
        for name, attrs in vals.items():
            if "Value" not in attrs or name not in devs:
                continue
            total += 1
            d = devs[name]
            blob = " ".join([d.model or ""] + [str(v) for k, v in d.params.items() if k != "inst"]
                            + [str(v) for v in (getattr(d, "params_raw", {}) or {}).values()])
            if " ".join(attrs["Value"].split()) not in " ".join(blob.split()):
                missing.append((it["id"], name, attrs["Value"]))
    assert total > 0 and not missing, f"{len(missing)}/{total} SYMATTR Value texts missing from the reference IR, e.g. {missing[:5]}"


# ----------------------------------------------------------------------------- MVP stretch: parameter-only ECO
DIVIDER = """* divider driving a sized device
V1 vin 0 DC 1.8
R1 vin vout 1k
R2 vout 0 2k
R3 vin d 5k
M1 d vout 0 0 nch W=1u L=0.18u m=2
.end"""


def test_I7_parameter_only_update_keeps_geometry_and_reverifies():
    """MVP stretch (design section 4.7): a value change is patched into the existing file; geometry is untouched."""
    try:
        from n2s.eco import update
        from n2s.reverify import reverify
    except ImportError as e:
        pytest.fail(f"n2s.eco / n2s.reverify missing (proposed I7 interface): {e}")
    from n2s.agent import realize_intent
    from n2s.drawio import read_drawio, to_drawio
    from n2s.recognize import recognize
    c = parse_netlist(DIVIDER, "div")
    sch, _ = realize_intent(c, recognize(c), {}, seed=0)
    old = to_drawio(sch)
    c2 = parse_netlist(DIVIDER.replace("R2 vout 0 2k", "R2 vout 0 5k"), "div")
    new, report = update(old, c2)
    geo = lambda t: sorted((i.id, i.x, i.y, i.flipH, i.flipV) for i in read_drawio(t).insts.values())
    wires = lambda t: sorted(tuple(map(tuple, w.pts)) for w in read_drawio(t).wires)
    assert geo(new) == geo(old) and wires(new) == wires(old), f"geometry changed by a parameter-only ECO: {report}"
    assert reverify(new, source=c2).verified is True and reverify(new, source=c).verified is False
