"""I7 (round 3) -- completeness of the netlist front end (n2s.netlist.parse_netlist / flatten_circuit,
n2s.datasets.load_spice_top, the LTspice .asc reader used for Circuits-LTSpice).

Contract asserted here: every statement of the source netlist is either represented in the Circuit or rejected /
flagged EXPLICITLY (an exception that names it, or an audit record on the Circuit that names it). Nothing may be
dropped, invented (phantom devices) or re-bound (wrong nets / wrong model) silently, because the downstream
verification only ever sees the parsed Circuit.

Every test asserts the CORRECT behaviour and therefore FAILS on the round-2 code (dev checkout = repo HEAD).
Run on the server:
  PYTHONPATH=/media/lenovo/data2/netlist2schematic/dev/src \
  /media/lenovo/data2/anaconda3/envs/n2s/bin/python -m pytest -q test_I7_input_completeness.py
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

import pytest

DEV = Path(os.environ.get("N2S_DEV", "/media/lenovo/data2/netlist2schematic/dev"))
for p in (DEV / "src", Path(__file__).resolve().parents[2] / "src"):
    if p.exists() and str(p) not in sys.path:
        sys.path.insert(0, str(p))

from n2s import datasets as D  # noqa: E402
from n2s.netlist import flatten_circuit, parse_netlist  # noqa: E402

RAW = Path("/media/lenovo/data2/netlist2schematic/data/raw")
WEAVE_SYMBOLS = Path("/media/lenovo/data2/netlist2schematic/tools/weave/cli/symbols.json")


# ----------------------------------------------------------------------------- helpers
def _audit_text(c):
    """Everything the Circuit records about its source (ledger or a legacy audit attribute), as text."""
    parts = []
    led = getattr(c, "ledger", None)
    if led is not None:
        for s in getattr(led, "statements", []) or []:
            parts.append(f"{getattr(s, 'cls', '')}:{getattr(s, 'disposition', '')}:{getattr(s, 'raw', '')}")
    parts += [str(getattr(c, a, "")) for a in ("audit", "report", "coverage", "unsupported")]
    return " ".join(parts)


def _ledger_rejected(c, names):
    """Names (of `names`) that the ledger does NOT list as rejected; None when there is no ledger.
    A ledger that merely LISTS a statement (every statement is listed) does not count as flagging it."""
    led = getattr(c, "ledger", None)
    if led is None:
        return None
    rej = " ".join(str(getattr(s, "raw", "")) for s in getattr(led, "statements", []) or []
                   if getattr(s, "disposition", "") == "rejected")
    return [n for n in names if n.lower() not in rej.lower()]


def _explicit(text, names, kept, name="t", **kw):
    """Parse `text`. Accept (a) a rejection whose message names every statement in `names`, (b) a Circuit for
    which kept(c) holds, or (c) a Circuit whose ledger lists every named statement with disposition 'rejected'
    (lenient mode), or -- legacy -- an audit attribute naming them. Anything else is a SILENT loss and fails."""
    try:
        c = parse_netlist(text, name, **kw)
    except TypeError as e:
        if "unexpected keyword" in str(e):
            pytest.fail(f"parse_netlist does not accept {sorted(kw)} (proposed I7 interface): {e}")
        raise
    except Exception as e:  # noqa: BLE001  -- an explicit rejection is a correct outcome if it names the statements
        missing = [n for n in names if n.lower() not in str(e).lower()]
        assert not missing, f"rejected, but the error does not name {missing}: {str(e)[:300]}"
        return None
    if kept(c):
        return c
    missing = _ledger_rejected(c, names)
    if missing is None:
        audit = " ".join(str(getattr(c, a, "")) for a in ("audit", "report", "coverage", "unsupported"))
        missing = [n for n in names if n.lower() not in audit.lower()]
    assert not missing, (f"silently lost {missing}: parsed devices = {[(d.name, d.kind) for d in c.devices]}; "
                         f"no exception and no ledger/audit record that rejects them")
    return c


def _names(c):
    return {d.name for d in c.devices}


_SCALE = {"t": 1e12, "g": 1e9, "meg": 1e6, "k": 1e3, "m": 1e-3, "u": 1e-6, "n": 1e-9, "p": 1e-12, "f": 1e-15}


def _num(v):
    """SPICE number -> float (accepts floats, '2u', '2e-6', '4')."""
    if isinstance(v, (int, float)):
        return float(v)
    m = re.fullmatch(r"\s*([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)\s*(meg|[tgkmunpf])?[a-z]*\s*", str(v).lower())
    if not m:
        raise ValueError(f"not a resolved number: {v!r}")
    return float(m.group(1)) * _SCALE.get(m.group(2) or "", 1.0)


# ----------------------------------------------------------------------------- 1. the user's counterexample
SIX = """* six device statements: behavioural source, switch, mutual inductance
V1 in 0 DC 1
L1 in 0 10u
L2 out 0 10u
K1 L1 L2 0.99
B1 bo 0 V=V(out)*2
S1 bo 0 in 0 SMOD
.model SMOD SW(Ron=1 Roff=1Meg Vt=0.5)
.end"""


def test_I7_user_counterexample_six_statements_not_silently_truncated():
    _explicit(SIX, ["B1", "S1", "K1"], kept=lambda c: _names(c) >= {"V1", "L1", "L2", "K1", "B1", "S1"})


def test_I7_truncated_parse_is_not_reported_as_verified():
    """End to end: the 'verified' flag must cover the SOURCE netlist, not the truncated Circuit."""
    try:
        c = parse_netlist(SIX, "six")
    except Exception as e:  # noqa: BLE001
        assert all(n in str(e) for n in ("B1", "S1", "K1")), str(e)[:300]
        return
    from n2s.agent import realize_intent
    from n2s.recognize import recognize
    _, ev = realize_intent(c, recognize(c), {}, seed=0)
    claimed = bool(ev.get("exact_strict")) and ev.get("input_complete", True)
    assert not claimed, (f"source had 6 device statements, Circuit has {len(c.devices)} "
                         f"({sorted(_names(c))}), yet evaluate() reports exact_strict={ev.get('exact_strict')} "
                         f"with no input-completeness qualifier")


# ----------------------------------------------------------------------------- 2. every SPICE element letter
BASE = "V1 a 0 1\nR1 a b 1k\nL1 a 0 1u\nL2 b 0 1u\n"
ELEMENTS = {
    "B": "B1 n1 0 V=V(a)*2",                 # behavioural source (ngspice/LTspice/Xyce)
    "S": "S1 a b n1 0 SMOD",                 # voltage-controlled switch
    "W": "W1 a b V1 WMOD",                   # current-controlled switch
    "K": "K1 L1 L2 0.9",                     # mutual inductance
    "J": "J1 a n1 b J2N3819",                # JFET
    "Z": "Z1 a n1 b MESMOD",                 # MESFET
    "T": "T1 a 0 b 0 Z0=50 TD=1n",           # lossless transmission line
    "O": "O1 a 0 b 0 LOSSYMOD",              # lossy transmission line
    "U": "U1 a b 0 URCMOD L=1u",             # uniform RC line
    "A": "A1 a b XSPICEMOD",                 # XSPICE code model
    "N": "N1 a n1 b 0 osdi_hicum",           # OSDI / Verilog-A compact model instance (ngspice >= 39)
}


@pytest.mark.parametrize("letter", sorted(ELEMENTS))
def test_I7_element_letter_not_silently_dropped(letter):
    line = ELEMENTS[letter]
    inst = line.split()[0]
    _explicit(BASE + line + "\n.end", [inst], kept=lambda c: inst in _names(c))


# ----------------------------------------------------------------------------- 3. phantom devices
CONTROL_AND_TAIL = """* RC test bench
V1 in 0 PULSE(0 1 0 1n 1n 5n 10n)
R1 in out 1k
C1 out 0 1p
.tran 0.1n 20n
.control
run
meas tran tmax MAX v(out)
let gain = v(out)/v(in)
echo simulation is done now
iplot v(out) v(in)
.endc
.end
R9 x y 1k
"""


def test_I7_control_block_and_text_after_end_create_no_devices():
    c = parse_netlist(CONTROL_AND_TAIL, "rc")
    extra = sorted((d.name, d.kind) for d in c.devices if d.name not in {"V1", "R1", "C1"})
    assert not extra, f"phantom devices invented from .control commands / text after .end: {extra}"


TITLED = "Current mirror bias circuit\nR1 a 0 1k\nM1 a a 0 0 nmos\n.end"
AG_LIKE = "M0 (IOUT1 net4 VSS VSS) nmos4\nR1 (IOUT1 VSS) resistor\n"   # every AnalogGenie netlist starts like this


def test_I7_declared_title_is_consumed_and_recorded():
    """In SPICE decks (ngspice, HSPICE, LTspice .net) the first line is the title; the consumed text must stay
    visible in the ledger."""
    c = parse_netlist(TITLED, "t", title=True)
    assert _names(c) == {"R1", "M1"}, f"title line parsed as a device: {[(d.name, d.kind, d.pins) for d in c.devices]}"
    assert "Current mirror bias circuit" in _audit_text(c), "consumed title text is not recorded"


def test_I7_title_line_never_becomes_a_phantom_device_by_default():
    """Default policy (no title declared): line 1 is either rejected with an error that names it, or consumed and
    recorded -- never turned into capacitor 'Current' between 'mirror' and 'bias' (round-2 behaviour)."""
    try:
        c = parse_netlist(TITLED, "t")
    except Exception as e:  # noqa: BLE001
        assert "Current" in str(e) and re.search(r"line\s*1\b|:1\b", str(e)), f"error does not name line 1: {e}"
        return
    assert "Current" not in _names(c), f"phantom device from the title: {[(d.name, d.kind, d.pins) for d in c.devices]}"
    assert "Current mirror bias circuit" in _audit_text(c), "first line dropped without a record"


def test_I7_auto_title_policy_rejects_an_ambiguous_first_line():
    """title='auto' must not swallow a valid element (the AnalogGenie hazard): strict mode raises and names it."""
    with pytest.raises(Exception) as ei:
        parse_netlist(AG_LIKE, "ag", title="auto", strict=True)
    msg = str(ei.value)
    assert "M0" in msg and "title" in msg.lower(), f"not an explicit title-ambiguity error: {msg[:300]}"


def test_I7_auto_title_policy_consumes_a_non_element_first_line():
    c = parse_netlist("This is my amplifier\nR1 a 0 1k\n.end", "t", title="auto")
    assert _names(c) == {"R1"} and "This is my amplifier" in _audit_text(c)


def test_I7_no_title_policy_keeps_the_first_element():
    c = parse_netlist(AG_LIKE, "ag", title=False)
    assert {"M0", "R1"} <= _names(c), sorted(_names(c))


def test_I7_ledger_covers_every_physical_line_and_token():
    """Statement-level dispositions cannot catch 'parsed but mis-bound'; every physical line must belong to exactly
    one statement and every token of an element must carry a declared role."""
    c = parse_netlist(CONTROL_AND_TAIL, "rc", title=True)
    led = getattr(c, "ledger", None)
    assert led is not None, "Circuit carries no ledger"
    n = len(CONTROL_AND_TAIL.splitlines())
    owner = dict(getattr(led, "line_owner", {}) or {})
    assert sorted(owner) == list(range(1, n + 1)), f"physical lines without exactly one owner: {sorted(set(range(1, n + 1)) ^ set(owner))}"
    loose = [(s.raw, [t.text for t in s.tokens if not getattr(t, "role", None)])
             for s in led.statements if getattr(s, "cls", "") == "element"]
    loose = [x for x in loose if x[1]]
    assert not loose, f"element tokens without a role: {loose}"


# token-level mis-binding: (line, instance, predicate the correct parse satisfies)
MISBIND = {
    "mos_5_nodes": ("M1 d g s b t5 nch_dnw w=1u l=0.1u", "M1",
                    lambda d: d.model == "nch_dnw" and list(d.pins.values()) == ["d", "g", "s", "b", "t5"]),
    "mos_6_nodes": ("M2 d g s b t5 t6 nch_soi", "M2",
                    lambda d: d.model == "nch_soi" and list(d.pins.values()) == ["d", "g", "s", "b", "t5", "t6"]),
    "dollar_comment": ("X1 a b mysub $note", "X1", lambda d: d.model == "mysub" and list(d.pins.values()) == ["a", "b"]),
    "spaced_equals": ("M3 d g s b nch w = 1u l=0.1u", "M3",
                      lambda d: "" not in d.params and abs(_num(d.params.get("w")) - 1e-6) < 1e-15),
    "params_keyword": ("X2 a b sub params: w=1u", "X2", lambda d: d.model == "sub" and list(d.pins.values()) == ["a", "b"]),
    "bjt_substrate_area": ("Q1 c b e sub QPNP_HV 2", "Q1",
                           lambda d: d.model == "QPNP_HV" and "sub" in d.pins.values() and _num(d.params.get("area")) == 2),
    "diode_area": ("D1 a k dmod 3", "D1", lambda d: d.model == "dmod" and _num(d.params.get("area")) == 3),
}


@pytest.mark.parametrize("case", sorted(MISBIND))
def test_I7_tokens_bound_to_declared_roles_or_rejected(case):
    line, inst, ok = MISBIND[case]
    try:
        c = parse_netlist(line + "\n.end", "t")
    except Exception as e:  # noqa: BLE001
        assert inst in str(e), f"rejected without naming {inst}: {str(e)[:300]}"
        return
    d = next((d for d in c.devices if d.name == inst), None)
    try:
        good = d is not None and ok(d)
    except (ValueError, TypeError):
        good = False
    assert good, f"{line!r} silently mis-bound -> {[(x.name, x.kind, x.model, list(x.pins.values()), x.params) for x in c.devices]}"


# ----------------------------------------------------------------------------- 3b. semantic directives
PARHIER = """* precedence of a global .param over a subckt default
.param w=5u
.subckt cs d g s b w=1u
M1 d g s b nch W={w} L=0.1u
.ends cs
X1 out in 0 0 cs
.end"""


@pytest.mark.parametrize("dialect,extra,want", [("hspice", "", 5e-6),                       # PARHIER=GLOBAL default
                                                ("hspice", ".option parhier=local\n", 1e-6),
                                                ("ngspice", "", 1e-6)])                     # subckt-local default
def test_I7_param_precedence_follows_the_dialect(dialect, extra, want):
    # Match the directive, not the title's prose "global .param over ...".
    text = PARHIER.replace("\n.param", "\n" + extra + ".param", 1)
    c = parse_netlist(text, "p", flatten=True, dialect=dialect)
    (m1,) = [d for d in c.devices if d.kind == "nmos"]
    assert abs(_num(m1.params.get("w")) - want) < 1e-12, f"{dialect} {extra.strip()}: W resolved to {m1.params.get('w')}"


def test_I7_param_precedence_collision_without_dialect_is_rejected():
    with pytest.raises(Exception) as ei:
        parse_netlist(PARHIER, "p", flatten=True)
    msg = str(ei.value)
    assert re.search(r"\bw\b", msg) and re.search(r"parhier|precedence|dialect", msg, re.I), msg[:300]


def test_I7_option_scale_is_applied_or_rejected():
    text = "* scaled\n.option scale=1e-6\nM1 d g 0 0 nch w=2 l=0.18\n.end"
    try:
        c = parse_netlist(text, "s", dialect="hspice")
    except TypeError as e:
        pytest.fail(f"parse_netlist has no dialect= (proposed I7 interface): {e}")
    except Exception as e:  # noqa: BLE001
        assert "scale" in str(e).lower(), str(e)[:300]
        return
    m = c.devices[0]
    assert abs(_num(m.params["w"]) - 2e-6) < 1e-15 and abs(_num(m.params["l"]) - 0.18e-6) < 1e-15, \
        f".option scale ignored: {m.params}"


def test_I7_temp_directive_is_applied_not_dropped():
    c = parse_netlist("* t\n.temp 85\nR1 a 0 1k\n.end", "t")
    led = getattr(c, "ledger", None)
    assert led is not None, "Circuit carries no ledger"
    st = [s for s in led.statements if str(getattr(s, "raw", "")).strip().lower().startswith(".temp")]
    assert st and st[0].disposition in ("applied", "rejected"), f".temp not applied: {[(s.raw, s.disposition) for s in st]}"


@pytest.mark.parametrize("line,token", [(".option foo=1", "foo"), (".alter\nR1 a 0 2k", "alter")])
def test_I7_unclassified_semantic_directive_is_rejected_in_strict_mode(line, token):
    with pytest.raises(Exception) as ei:
        parse_netlist("* t\nR1 a 0 1k\n" + line + "\n.end", "t")
    assert token in str(ei.value).lower(), str(ei.value)[:300]


def test_I7_GUARD_meg_and_milli_suffixes():
    c = parse_netlist("R1 a 0 1Meg\nR2 a 0 1M\nR3 a 0 1MEG\n.end", "t")
    v = {d.name: _num(d.params["value"]) for d in c.devices}
    assert v == {"R1": 1e6, "R2": 1e-3, "R3": 1e6}, v


# ----------------------------------------------------------------------------- 4. continuation / hierarchy syntax
RING = """.subckt inv VDD VSS VIN VOUT
M1 VOUT VIN VSS VSS nmos
M2 VOUT VIN VDD VDD pmos
.ends inv
.subckt ring VDD VSS o1 o2 \\
    o3
xI1 VDD VSS o1 o2 inv p=1 \\
    q=2
xI2 VDD VSS o2 o3 inv
xI3 VDD VSS o3 o1 inv
.ends ring
"""


def test_I7_backslash_continuation_keeps_instances_and_ports():
    c = D.load_spice_top(RING, "ring")
    assert c.ports == ["VDD", "VSS", "o1", "o2", "o3"], f"subckt port list mis-parsed: {c.ports}"
    bad = [(d.name, d.model) for d in c.devices if d.kind == "subckt"]
    assert not bad and len(c.devices) == 6, f"instances bound to model '\\\\' and left unexpanded: {bad}"


VCO_REF = {"VCO_type2_65.sp": 32, "vco_dtype_12_hierarchical.sp": 144,
           "vco_dtype_12_hierarchical_res.sp": 158, "vco_dtype_12_hierarchical_res_constrained.sp": 158}


@pytest.mark.skipif(not (RAW / "align_examples").exists(), reason="ALIGN data only on the server")
@pytest.mark.parametrize("fname", sorted(VCO_REF))
def test_I7_align_vco_flattens_to_reference_device_count(fname):
    """Reference counts from the independent scanner in r3/I7/I7_audit_inputs.py (8 x 4-MOS inverters = 32, ...)."""
    c = D.load_spice_top((RAW / "align_examples" / fname).read_text(errors="ignore"), Path(fname).stem)
    residual = sorted({d.model for d in c.devices if d.kind == "subckt"})
    assert len(c.devices) == VCO_REF[fname] and not residual, \
        f"{fname}: {len(c.devices)} devices (reference {VCO_REF[fname]}), unexpanded models {residual}"


SPECTRE_HIER = """simulator lang=spectre
subckt inv (vin vout vdd vss)
  M0 (vout vin vss vss) nmos4
  M1 (vout vin vdd vdd) pmos4
ends inv
I0 (a b vdd 0) inv
I1 (b c vdd 0) inv
"""


def test_I7_spectre_subckt_definition_is_not_leaked_into_top():
    """MVP: Spectre 'subckt/ends' is outside the supported subset and rejected with its line (design 4.2, 5);
    full fix: expanded. Never: the body leaked into the top level as in round 2."""
    try:
        c = parse_netlist(SPECTRE_HIER, "chain", flatten=True)
    except Exception as e:  # noqa: BLE001
        assert re.search(r"subckt", str(e), re.I) and re.search(r"line\s*2\b|:2\b", str(e)), str(e)[:300]
        return
    kinds = sorted((d.name, d.kind) for d in c.devices)
    assert len(c.devices) == 4 and all(k in ("nmos", "pmos") for _, k in kinds) \
        and not {"M0", "M1"} & _names(c), f"Spectre 'subckt/ends' ignored: {kinds}"


SPECTRE_MODELS = """simulator lang=spectre
model nch_lvt bsim4 type=n
model pch_lvt bsim4 type=p
M0 (out in 0 0) nch_lvt w=1u l=100n
M1 (out in vdd vdd) pch_lvt w=2u l=100n
"""


def test_I7_spectre_model_statement_resolves_device_type():
    """MVP: Spectre 'model' statements are rejected with their line; full fix: type=n/p applied.
    Never: PDK MOS silently typed 'subckt' as in round 2."""
    try:
        c = parse_netlist(SPECTRE_MODELS, "inv")
    except Exception as e:  # noqa: BLE001
        assert "nch_lvt" in str(e) and re.search(r"line\s*2\b|:2\b", str(e)), str(e)[:300]
        return
    kinds = {d.name: d.kind for d in c.devices}
    assert kinds == {"M0": "nmos", "M1": "pmos"}, f"Spectre 'model ... type=n/p' ignored -> {kinds}"


def test_I7_unresolved_include_is_flagged():
    text = """.include 'models/opamp_macro.lib'
R1 in inp 10k
R2 inp out 100k
X1 inp 0 out vdd vss OPAMP_MACRO
.end"""
    _explicit(text, ["opamp_macro.lib"], kept=lambda c: False)


# ----------------------------------------------------------------------------- 5. flattening semantics
PARAMS = """.param wn=2u
.subckt cs d g s b w=1u m=1
M1 d g s b nch W={w} L=0.1u m={m}
.ends cs
X1 out in 0 0 cs w={wn} m=4
.end"""


def test_I7_param_and_instance_parameters_are_resolved_on_flatten():
    c = parse_netlist(PARAMS, "cs", flatten=True)
    (m1,) = [d for d in c.devices if d.kind in ("nmos", "pmos")]
    try:
        w, m = _num(m1.params.get("w")), _num(m1.params.get("m"))
    except ValueError as e:
        pytest.fail(f"unresolved parameters after flatten: {m1.params} ({e})")
    assert abs(w - 2e-6) < 1e-12 and m == 4, f"instance binding w={{wn}}, m=4 lost: {m1.params}"


GLOBAL = """.global vbn
.subckt stage in out
M1 out in 0 0 nmos
M2 out vbn 0 0 nmos
.ends stage
X1 a b stage
X2 b c stage
Vb vbn 0 0.6
.end"""


def test_I7_global_declaration_survives_flatten():
    c = parse_netlist(GLOBAL, "g", flatten=True)
    gates = {d.name: d.pins["g"] for d in c.devices if d.name.endswith("M2")}
    vb = next(d for d in c.devices if d.name == "Vb").pins["p"]
    assert set(gates.values()) == {vb}, f".global vbn ignored: tail gates on {gates}, bias source on {vb!r}"


LOCAL_RAILNAME = """.subckt cp in out
C1 in vneg 1p
D1 vneg out dmod
.ends cp
X1 a b cp
X2 c d cp
.end"""


def test_I7_local_net_named_like_a_rail_is_not_merged_across_instances():
    c = parse_netlist(LOCAL_RAILNAME, "cp", flatten=True)
    caps = {d.name: d.pins["n"] for d in c.devices if d.kind == "cap"}
    assert len(set(caps.values())) == 2, f"local node 'vneg' of X1 and X2 shorted together by name: {caps}"


BLACKBOX = """.subckt bb y a
* @: Generator(name='black_box')
.ends bb
M1 y a 0 0 nmos
X1 z y bb
.end"""


def test_I7_blackbox_instance_does_not_vanish_on_flatten():
    """Kept as a black-box device, or rejected with X1 named; a truthy audit attribute alone does not count."""
    _explicit(BLACKBOX, ["X1"], flatten=True,
              kept=lambda c: any(d.name == "X1" and (getattr(d, "blackbox", False) or d.kind == "blackbox")
                                 for d in c.devices))


# ----------------------------------------------------------------------------- 6. tokenisation / binding
def test_I7_brace_expression_with_spaces_does_not_rebind_pins():
    c = parse_netlist("X1 a b mysub W={ w * 2 }\nR1 a b { rval * 2 }\n.end", "t")
    x1 = next(d for d in c.devices if d.name == "X1")
    r1 = next(d for d in c.devices if d.name == "R1")
    assert x1.model == "mysub" and list(x1.pins.values()) == ["a", "b"], \
        f"X1 bound to model {x1.model!r} with pins {list(x1.pins.values())}"
    assert r1.params.get("value", "").replace(" ", "") == "{rval*2}", f"R1 value truncated: {r1.params}"


def test_I7_bjt_substrate_node_and_model_are_kept():
    c = parse_netlist("Q1 c b e sub QPNP_HV\n.end", "q")
    q = c.devices[0]
    assert q.model == "QPNP_HV" and "sub" in q.pins.values() and q.kind == "pnp", \
        f"Q1 parsed as kind={q.kind} model={q.model!r} pins={q.pins}"


# ----------------------------------------------------------------------------- 7. LTspice .asc reader (Circuits-LTSpice)
LT_FILE = RAW / "circuits_ltspice" / "Transformer" / "Transformer-step-down-2-1.asc"


@pytest.mark.skipif(not (LT_FILE.exists() and WEAVE_SYMBOLS.exists()), reason="LTspice data only on the server")
def test_I7_ltspice_mutual_inductance_directive_not_dropped():
    """'TEXT ... !K1 L1 L2 1' couples the two inductors; the reader ignores TEXT, the item is still benchmarked."""
    items = [it for it in D.circuits_ltspice() if it["path"] == str(LT_FILE)]
    if not items:                       # rejecting the file is acceptable; including it without K1 is not
        return
    names = _names(items[0]["circuit"])
    assert "K1" in names, f"transformer benchmarked without its coupling: devices {sorted(names)}"


@pytest.mark.skipif(not (LT_FILE.exists() and WEAVE_SYMBOLS.exists()), reason="LTspice data only on the server")
def test_I7_ltspice_device_values_are_kept():
    items = [it for it in D.circuits_ltspice() if it["path"] == str(LT_FILE)]
    assert items, "file not in the benchmark"
    devs = {d.name: d for d in items[0]["circuit"].devices}
    got = {n: (devs[n].params.get("value"), devs[n].params.get("spiceline")) for n in ("V1", "R2") if n in devs}
    assert got.get("V1", (None,))[0] == "SINE(0 10 50Hz)" and got.get("R2", (None,))[0] == "1", \
        f"SYMATTR Value/SpiceLine dropped: {got}"
