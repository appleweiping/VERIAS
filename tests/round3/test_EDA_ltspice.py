"""WP-E (EDA): LTspice .asc reader (I7 §4.8): values, K couplings, TEXT directives, IOPIN, line ledger, rejection
of unsupported symbols by name; connectivity identical to the round-2 reader (Weave GUARD); profile 'r2' unchanged.

The .asc pin table is Weave's symbols.json (server only), so every test here skips without it.
Run (server): bash eda_t.sh -q tests/round3/test_EDA_ltspice.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from n2s.eda.ltspice import decode_asc, read_asc, read_asc_file  # noqa: E402

RAW = Path("/media/lenovo/data2/netlist2schematic/data/raw/circuits_ltspice")
SYMS = Path("/media/lenovo/data2/netlist2schematic/tools/weave/cli/symbols.json")
needs_syms = pytest.mark.skipif(not SYMS.exists(), reason="Weave symbols.json (LTspice pin table) only on the server")

TRAFO = """Version 4
SHEET 1 880 680
WIRE 240 -32 0 -32
WIRE 0 16 0 -32
WIRE 240 16 240 -32
WIRE 432 32 400 32
WIRE 400 64 400 32
WIRE 240 176 240 96
WIRE 400 208 400 144
WIRE 512 208 512 32
WIRE 0 224 0 96
FLAG 0 224 0
FLAG 240 176 0
FLAG 400 208 0
FLAG 512 208 0
FLAG 432 32 out
IOPIN 432 32 Out
SYMBOL voltage 0 0 R0
WINDOW 123 0 0 Left 2
SYMATTR SpiceLine Rser=0.0001
SYMATTR InstName V1
SYMATTR Value SINE(0 10 50Hz)
SYMATTR Value2 AC 1
SYMBOL ind2 224 0 R0
SYMATTR InstName L1
SYMATTR Value 16µ
SYMATTR Type ind
SYMBOL ind2 416 160 R180
WINDOW 0 36 80 Left 2
SYMATTR InstName L2
SYMATTR Value 4µ
SYMATTR Type ind
SYMBOL res 528 16 R90
SYMATTR InstName R2
SYMATTR Value 1
TEXT 320 -24 Left 2 !K1 L1 L2 1
TEXT 568 40 Left 2 !.tran 0 100ms 0 0.5ms
TEXT 600 40 Left 2 !.model D1N4148 D(Is=2.52n Rs=.568)\\n.param rr = 2k
TEXT 568 72 Left 2 ;Step down 2:1
"""


def _ir(c):
    return {d.name: (d.kind, dict(d.pins)) for d in c.devices if d.kind != "coupling"}


@needs_syms
def test_values_k_directives_and_ports():
    c, sch = read_asc(TRAFO, "trafo")
    devs = {d.name: d for d in c.devices}
    assert devs["V1"].params["value"] == "SINE(0 10 50Hz)" and devs["V1"].params["value2"] == "AC 1"
    assert devs["V1"].params["rser"] == "0.0001"
    assert devs["V1"].params_raw == {"value": "SINE(0 10 50Hz)", "value2": "AC 1", "spiceline": "Rser=0.0001"}
    assert devs["L1"].params["value"] == "16µ" and devs["R2"].params["value"] == "1"
    k = devs["K1"]
    assert k.kind == "coupling" and k.refs["l"] == [("L1",), ("L2",)] and k.params["k"] == "1"
    assert devs["L1"].oriented and devs["L2"].oriented and not devs["R2"].oriented
    assert c.requires >= {"K"} and c.dialect == "ltspice"
    assert [s.raw for s in c.directives] == [".tran 0 100ms 0 0.5ms"]
    assert "D1N4148" in c.models and c.models["D1N4148"].type == "D"
    assert c.params["rr"].text == "2k"
    assert [(p.name, p.direction) for p in c.interface.ports] == [("out", "out")]
    led = c.meta["asc_ledger"]
    assert led.complete and len({s.lines[0] for s in led.statements}) == len(TRAFO.splitlines())
    assert c.meta["asc_attrs"]["L1"] == {"Type": "ind"}


@needs_syms
def test_profile_r2_is_the_round2_reader():
    from n2s.baselines.weave import asc_to_schematic
    from n2s.extract import extract
    c2, _ = read_asc(TRAFO, "trafo", profile="r2")
    ref, _ = extract(asc_to_schematic(TRAFO, "trafo"), name="trafo")
    assert [(d.name, d.kind, d.pins, d.model, d.params) for d in c2.devices] == \
           [(d.name, d.kind, d.pins, d.model, d.params) for d in ref.devices]
    c3, _ = read_asc(TRAFO, "trafo")
    assert _ir(c3) == _ir(c2)                                          # values never change connectivity


@needs_syms
def test_unsupported_symbols_are_rejected_by_name():
    from n2s.spice.ledger import UnsupportedNetlistError
    bad = TRAFO + "SYMBOL Opamps\\\\opamp 100 100 R0\nSYMATTR InstName U1\nDATAFLAG 1 2 x\n"
    c, _ = read_asc(bad, "bad")
    led = c.meta["asc_ledger"]
    rej = [s for s in led.statements if s.disposition == "rejected"]
    assert not led.complete and any("Opamps" in (s.reason or "") for s in rej) and any("DATAFLAG" in (s.reason or "") for s in rej)
    with pytest.raises(UnsupportedNetlistError, match="opamp"):
        read_asc(bad, "bad", strict=True)


def test_decode_asc_keeps_micro_sign():
    assert decode_asc("SYMATTR Value 16µ\n".encode("latin-1")).strip().endswith("16µ")
    assert decode_asc("SYMATTR Value 1k\n".encode("utf-16")).strip() == "SYMATTR Value 1k"
    assert decode_asc(b"SYMATTR Value 1k\n").strip() == "SYMATTR Value 1k"


def _benchmark_files():
    if not RAW.exists():
        pytest.skip("Circuits-LTSpice only on the server")
    return sorted(RAW.rglob("*.asc"))


@needs_syms
def test_every_value_text_is_in_the_ir_and_connectivity_is_unchanged():
    """The independent 10-line SYMATTR scan of test_I7_ltspice_values_match_an_independent_symattr_scan, applied to
    read_asc over every file the round-2 loader admits; and r3 connectivity == r2 connectivity on each of them."""
    missing, total, n_files, conn = [], 0, 0, []
    for p in _benchmark_files():
        text = p.read_text(errors="ignore")
        c2, _ = read_asc(text, p.stem, profile="r2")
        c, sch = read_asc(text, p.stem)
        if not c.meta["asc_ledger"].complete:
            continue                                       # rejected by name (round 2: skipped as 'unsupported')
        if not c2.devices or c2.meta["extract_stats"].get("unattached_pins", 0) > 0:
            continue
        n_files += 1
        if _ir(c) != _ir(c2):
            conn.append(p.stem)
        vals, cur = {}, None
        for ln in text.splitlines():
            t = ln.split(None, 2)
            if t and t[0] == "SYMBOL":
                cur = {}
            elif len(t) == 3 and t[0] == "SYMATTR" and cur is not None:
                cur[t[1]] = t[2].strip()
                if t[1] == "InstName":
                    vals[t[2].strip()] = cur
        devs = {d.name: d for d in c.devices}
        for name, attrs in vals.items():
            if "Value" not in attrs or name not in devs:
                continue
            total += 1
            d = devs[name]
            blob = " ".join([d.model or ""] + [str(v) for k, v in d.params.items() if k != "inst"]
                            + [str(v) for v in (getattr(d, "params_raw", {}) or {}).values()])
            if " ".join(attrs["Value"].split()) not in " ".join(blob.split()):
                missing.append((p.stem, name, attrs["Value"]))
    assert n_files >= 50 and total > 400 and not missing, (n_files, total, missing[:5])
    assert not conn, conn


@needs_syms
def test_benchmark_transformer_keeps_k_and_values():
    p = RAW / "Transformer" / "Transformer-step-down-2-1.asc"
    if not p.exists():
        pytest.skip("LTspice data only on the server")
    c, _ = read_asc_file(p)
    devs = {d.name: d for d in c.devices}
    assert "K1" in devs and devs["V1"].params["value"] == "SINE(0 10 50Hz)" and devs["R2"].params["value"] == "1"
    assert devs["L1"].params["value"] == "16µ"                    # Latin-1 file: the micro sign is kept
