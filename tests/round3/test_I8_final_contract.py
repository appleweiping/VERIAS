"""I8 final design (round 3, after review_c) -- acceptance tests for the review's must-fix items that the earlier
I8 test files do not cover.

  1. No title / cell / path leak into the LLM prompt (review must-fix 1). Circuit.to_spice() starts with
     '* {self.name}' (netlist.py:91) and agent.planner_messages / critic_messages paste it into the prompt
     (agent.py:88, :247). ALIGN and LTspice circuit names are functional titles (al_five_transistor_ota,
     lt_Full_bridge_rectifier), so the round-2 "no description" runs had one.
  2. Condition builders (review must-fix 1 and should-fix "order-free names"): C-raw strips title, comments, the
     xschem sch_path and pin-direction comments (directions move into structured top_ports), renames the cell,
     shuffles device lines and re-numbers auto-numbered instance names within their letter class; C-anon in
     addition gives every non-rail net (ports included) a uniform n<k> name, so port identity does not leak
     through the naming (review must-fix 3).
  3. Hierarchical parameter fidelity (review must-fix 9): flatten_circuit copies dict(sd.params) (netlist.py:360)
     without binding .subckt defaults, instance overrides or .param values.
  4. Order agreement must have zero expectation under OWN-SLOT permutation (review must-fix 4): the legacy
     ref_agree counts generated-level pairs as disagreement (metrics.py:341-343), so its chance level depends on
     each method's geometry.
  5. Mirrored pairs from pin geometry and terminal-order agreement without recognizer roles (review must-fix 5).
  6. Lock integrity (review must-fix 8): pre-freeze NSX tooling exists and imports nothing from n2s.

Every test asserts the CORRECT behaviour and therefore FAILS on the round-2 code (HEAD 6ca9248).
Server run: bash /media/lenovo/data2/netlist2schematic/r3/I8/final_c/run_tests.sh
"""
from __future__ import annotations

import copy
import os
import random
import re
import sys
from pathlib import Path

import pytest

DEV = Path(os.environ.get("N2S_DEV", "/media/lenovo/data2/netlist2schematic/dev"))
REPO = Path(__file__).resolve().parents[2]
for p in (DEV / "src", DEV / "scripts", REPO / "src", REPO / "scripts"):
    if p.exists() and str(p) not in sys.path:
        sys.path.insert(0, str(p))

from n2s import agent as A  # noqa: E402
from n2s import datasets as D  # noqa: E402
from n2s import metrics as MET  # noqa: E402
from n2s.netlist import is_ground, is_supply, parse_netlist  # noqa: E402
from n2s.recognize import recognize  # noqa: E402

RUNS = Path(os.environ.get("N2S_RUNS", "/media/lenovo/data2/netlist2schematic/runs"))

# xschem-style top-level netlist (format of `xschem -n` without top_subckt): sch_path comment, commented subckt line,
# pin-direction comments, auto-numbered instances plus one semantic name
XSCHEM_OTA = """** sch_path: /home/designer/ota_lib/xschem/five_transistor_ota.sch
**.subckt five_transistor_ota vdd vss vinp vinn vout vbn
*.ipin vinp
*.ipin vinn
*.ipin vbn
*.opin vout
*.iopin vdd
*.iopin vss
M1 net1 vinp tail vss nmos W=2u L=0.5u m=1
M2 vout vinn tail vss nmos W=2u L=0.5u m=1
M3 net1 net1 vdd vdd pmos W=4u L=0.5u m=1
M4 vout net1 vdd vdd pmos W=4u L=0.5u m=1
Mtail tail vbn vss vss nmos W=4u L=1u m=2
**.ends
.end
"""
PORT_DIRS = {"vinp": "in", "vinn": "in", "vbn": "in", "vout": "out", "vdd": "inout", "vss": "inout"}
LEAKS = ("five_transistor_ota", "five transistor", "sch_path", "/home/designer", "ota_lib", ".ipin", ".opin")


def _prompt_text(c, caption=None):
    # METHOD_V3 §2.5 and agent.semantic_plan: production uses PLAN_V3;
    # planner_messages/critic_messages remain frozen round-2 cache APIs.
    from probe.m3.agent import render_plan_v3
    from probe.m3.config import ProbeConfig
    from probe.m3.context import build_ctx
    ctx = build_ctx({"id": c.name, "circuit": c, "caption": caption},
                    cfg=ProbeConfig(production=True), craw=False)
    return "\n".join(m["content"] for m in render_plan_v3(ctx))


def _ota_item():
    return {"id": "five_transistor_ota", "circuit": D.load_spice_top(XSCHEM_OTA, "five_transistor_ota"),
            "caption": "Five-transistor OTA with NMOS input pair", "source": "unit", "spice_text": XSCHEM_OTA}


def _ports(item):
    ps = item.get("top_ports") or getattr(item["circuit"], "top_ports", None) or []
    out = {}
    for p in ps:
        name = getattr(p, "name", None) or p[0]
        d = getattr(p, "direction", None) or p[1]
        out[name] = d
    return out


def _sig(d):
    return (d.kind, tuple(d.pins.values()))


# ----------------------------------------------------------------------------- 1. title leak (existing loaders)
@pytest.mark.parametrize("loader,cid,title_words", [
    ("align", "al_five_transistor_ota", "five_transistor_ota"),
    ("ltspice", "lt_Full_bridge_rectifier", "Full-bridge-rectifier"),
])
def test_llm_prompt_carries_no_circuit_title(loader, cid, title_words):
    items = D.align() if loader == "align" else D.circuits_ltspice()
    it = next(i for i in items if i["id"] == cid)
    txt = _prompt_text(it["circuit"], it.get("caption"))
    assert title_words.lower() not in txt.lower(), (
        f"the {loader} prompt contains the functional title {title_words!r}: first netlist line is "
        f"{[l for l in txt.splitlines() if l.startswith('* ')][:1]}")


# ----------------------------------------------------------------------------- 2. condition builders
def test_raw_condition_strips_title_comments_and_path_and_keeps_port_directions():
    make = getattr(D, "make_condition", None)
    assert make is not None, "datasets.make_condition(item, condition, seed) is missing"
    out = make(_ota_item(), "raw", seed=0)
    assert out.get("caption") is None, "C-raw must not carry a description"
    txt = _prompt_text(out["circuit"], out.get("caption")).lower()
    leaked = [w for w in LEAKS if w.lower() in txt]
    assert not leaked, f"C-raw prompt leaks {leaked}"
    assert _ports(out) == PORT_DIRS, f"port directions must move into structured top_ports, got {_ports(out)}"
    names = {d.name for d in out["circuit"].devices}
    assert "Mtail" in names, "semantic instance names are part of a raw netlist and must be kept in C-raw"


def test_raw_condition_is_order_free_shuffles_lines_and_renumbers_auto_names():
    make = getattr(D, "make_condition", None)
    assert make is not None, "datasets.make_condition(item, condition, seed) is missing"
    src = D.load_spice_top(XSCHEM_OTA, "five_transistor_ota")
    src_order = [_sig(d) for d in src.devices]
    src_name = {_sig(d): d.name for d in src.devices}
    order_changed = name_changed = False
    for seed in range(5):
        c = make(_ota_item(), "raw", seed=seed)["circuit"]
        assert {d.name for d in c.devices} == {d.name for d in src.devices}, "renumbering must stay type-preserving"
        order_changed |= [_sig(d) for d in c.devices] != src_order
        name_changed |= any(src_name[_sig(d)] != d.name for d in c.devices if d.name != "Mtail")
    assert order_changed, "C-raw must shuffle device lines (xschem line order follows drawing order)"
    assert name_changed, "C-raw must re-number auto-numbered instances (M1..Mn follow drawing order)"


def test_anon_condition_names_carry_no_port_identity_and_ports_stay_structured():
    make = getattr(D, "make_condition", None)
    assert make is not None, "datasets.make_condition(item, condition, seed) is missing"
    out = make(_ota_item(), "anon", seed=0)
    c = out["circuit"]
    nonrail = [n for n in c.nets() if not (is_ground(n) or is_supply(n))]
    bad = [n for n in nonrail if not re.fullmatch(r"n\d+", n)]
    assert not bad, f"C-anon must name every non-rail net n<k> (ports included), got {bad}"
    assert sorted(_ports(out).values()) == sorted(PORT_DIRS.values()), "port directions must survive as top_ports"
    assert all(re.fullmatch(r"M\d+", d.name) for d in c.devices), \
        f"C-anon device names must be type-only, got {sorted(d.name for d in c.devices)}"
    txt = _prompt_text(c, out.get("caption")).lower()
    leaked = [w for w in LEAKS + ("vinp", "vout", "mtail") if w.lower() in txt]
    assert not leaked, f"C-anon prompt leaks {leaked}"


# ----------------------------------------------------------------------------- 3. hierarchical parameters
HIER = """* parameterized hierarchy
.param lglob=0.5u
.subckt inv a y vdd vss wn=1u wp=2u
M1 y a vss vss nmos W={wn} L={lglob}
M2 y a vdd vdd pmos W={wp} L={lglob} m=2
.ends
X1 in mid vdd 0 inv wn=3u
X2 mid out vdd 0 inv
.end
"""
_SCALE = {"t": 1e12, "g": 1e9, "meg": 1e6, "k": 1e3, "m": 1e-3, "u": 1e-6, "n": 1e-9, "p": 1e-12, "f": 1e-15,
          "mil": 25.4e-6}


def _si(v):
    s = str(v).strip().strip("{}'\"").lower()
    m = re.match(r"^([+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?)(meg|mil|[tgkmunpf])?", s)
    return None if not m else float(m.group(1)) * _SCALE.get(m.group(2) or "", 1.0)


def test_flatten_binds_subckt_defaults_instance_overrides_and_params():
    c = parse_netlist(HIER, "top", flatten=True)
    by = {d.name: d for d in c.devices}

    def dev(inst, sub):
        ks = [k for k in by if k.lower().startswith(inst.lower()) and k.lower().endswith(sub.lower())]
        assert len(ks) == 1, f"flattened device {inst}/{sub} not found in {sorted(by)}"
        return by[ks[0]]

    expect = {("X1", "M1"): {"w": 3e-6, "l": 0.5e-6}, ("X2", "M1"): {"w": 1e-6, "l": 0.5e-6},
              ("X1", "M2"): {"w": 2e-6, "l": 0.5e-6, "m": 2}, ("X2", "M2"): {"w": 2e-6, "l": 0.5e-6, "m": 2}}
    wrong = {}
    for (inst, sub), kv in expect.items():
        d = dev(inst, sub)
        for k, v in kv.items():
            got = _si(d.params.get(k))
            if got is None or abs(got - v) > 1e-12 * max(1.0, abs(v)) * 1e6:
                wrong[f"{inst}.{sub}.{k}"] = d.params.get(k)
    assert not wrong, f"per-instance parameter binding missing (expected evaluated values): {wrong}"
    raw = getattr(dev("X1", "M1"), "params_raw", {}) or {}
    assert str(raw.get("w", "")).strip() in ("{wn}", "wn"), "the symbolic expression must be kept next to the value"
    h = getattr(c, "hierarchy", None)
    assert h, "flattening must keep the instance tree (Circuit.hierarchy)"


# ----------------------------------------------------------------------------- 4. own-slot chance
def _headline_order_agreement(s, r):
    f = getattr(MET, "order_agreement", None)
    if f is not None:
        return f(s, r)["tau"]
    return MET.reference_agreement(s, r)["ref_agree"]


def _own_slot_mean(sch, ref, n=60, seed=0):
    rng = random.Random(seed)
    names = [(i.dev or i.label or "").split(":")[0] for i in sch.insts.values() if i.role == "device"]
    vals = []
    for _ in range(n):
        perm = names[:]
        rng.shuffle(perm)
        s2 = copy.deepcopy(sch)
        for inst, nm in zip([i for i in s2.insts.values() if i.role == "device"], perm):
            inst.dev = nm
            inst.label = nm
        v = _headline_order_agreement(s2, ref)
        if v is not None:
            vals.append(v)
    return sum(vals) / len(vals)


@pytest.mark.parametrize("cid,method", [("lt_AM_modulator_bjt", "elk__elk"),
                                        ("lt_professional_input_stage", f"agent_labels__claude-sonnet-5")])
def test_reported_order_agreement_has_zero_expectation_under_own_slot_permutation(cid, method):
    from n2s.drawio import read_drawio
    p = RUNS / "D3_lt" / "artifacts" / f"{cid}__{method}.drawio"
    if not p.exists():
        pytest.skip(f"frozen artifact not available here: {p}")
    ref = next(i for i in D.circuits_ltspice() if i["id"] == cid)["ref_schematic"]
    sch = read_drawio(p.read_text(), name=cid)
    m = _own_slot_mean(sch, ref)
    assert abs(m) <= 0.05, (f"the reported order-agreement value has expectation {m:.3f} when device names are "
                            f"permuted over this drawing's own slots; it must be chance-free (0)")


# ----------------------------------------------------------------------------- 5. geometry-defined metrics
def test_mirrored_pairs_are_defined_by_pin_geometry_not_flip_flags():
    f = getattr(MET, "mirror_pairs_from_pins", None)
    assert f is not None, "metrics.mirror_pairs_from_pins(pins, kinds, tol) is missing"
    pins = {
        "MA": {"d": (-20, -30), "g": (-40, 0), "s": (-20, 30)},          # gate left
        "MB": {"d": (20, -30), "g": (40, 0), "s": (20, 30)},             # reflection of MA about x=0
        "MC": {"d": (180, 170), "g": (160, 200), "s": (180, 230)},       # gate left
        "MD": {"d": (300, 170), "g": (280, 200), "s": (300, 230)},       # translated copy of MC: not mirrored
        "ME": {"d": (500, 370), "g": (480, 400), "s": (500, 430)},
        "MF": {"d": (540, 380), "g": (560, 410), "s": (540, 440)},       # reflected in x but 10 lower: not a row
    }
    kinds = {k: "nmos" for k in pins}
    got = {frozenset(p) for p in f(pins, kinds, tol=5.0)}
    assert got == {frozenset({"MA", "MB"})}, f"got {got}"


def test_terminal_order_agreement_uses_pin_identity_only():
    f = getattr(MET, "terminal_order_agreement", None)
    assert f is not None, "metrics.terminal_order_agreement(pins_gen, pins_ref, tol) is missing"
    ref = {"Q1": {"c": (0, -30), "b": (-20, 0), "e": (0, 30)}, "R1": {"p": (50, -30), "n": (50, 30)},
           "R2": {"p": (100, 0), "n": (160, 0)}}                              # R2 level in the reference: skipped
    same = {"Q1": {"c": (0, -30), "b": (-20, 0), "e": (0, 30)}, "R1": {"p": (80, 40), "n": (80, 100)},
            "R2": {"p": (0, 0), "n": (0, 60)}}
    flip = {"Q1": {"c": (0, 30), "b": (-20, 0), "e": (0, -30)}, "R1": {"p": (80, 100), "n": (80, 40)},
            "R2": {"p": (0, 60), "n": (0, 0)}}
    assert f(same, ref, tol=5.0) == pytest.approx(1.0)
    assert f(flip, ref, tol=5.0) == pytest.approx(0.0)


# ----------------------------------------------------------------------------- 5b. xschem simulation-mode netlist cases
# (review should-fix: bus-instance expansion, 3-terminal PDK resistors, IHP HBTs; pin orders to be confirmed
# against the pinned PDK symbol files when the toolchain is installed)
@pytest.mark.parametrize("line,kind,first_pins", [
    ("XM1[3] d[3] g s vss sky130_fd_pr__nfet_01v8 L=0.15 W=1 nf=1 ad='int((nf+1)/2) * W/nf * 0.29' m=1",
     "nmos", ("d[3]", "g", "s")),
    ("XR1 a b vss sky130_fd_pr__res_xhigh_po_0p35 L=3.5 mult=1 m=1", "res", ("a", "b")),
    ("XQ1 c b e sub! npn13G2 Nx=1", "npn", ("c", "b", "e")),
])
def test_xschem_sim_mode_primitives_are_typed_devices(line, kind, first_pins):
    c = parse_netlist(f"** sch_path: /x/cell.sch\n**.subckt cell\n{line}\n**.ends\n.end\n", "cell")
    assert len(c.devices) == 1, f"expected one device, got {[(d.name, d.kind) for d in c.devices]}"
    d = c.devices[0]
    assert d.kind == kind, f"{line.split()[0]} parsed as kind {d.kind!r} (model {d.model!r}), expected {kind!r}"
    assert tuple(list(d.pins.values())[:len(first_pins)]) == first_pins, f"pins {list(d.pins.values())}"


# ----------------------------------------------------------------------------- 6. lock integrity
def test_pre_freeze_nsx_tools_exist_and_import_nothing_from_n2s():
    roots = [r for r in (REPO / "scripts" / "nsx_tools", DEV / "scripts" / "nsx_tools") if r.exists()]
    assert roots, "scripts/nsx_tools (pre-freeze NSX enumeration, independent of n2s) does not exist"
    offenders = []
    for r in roots:
        for f in r.rglob("*.py"):
            t = f.read_text(errors="ignore")
            if re.search(r"^\s*(from|import)\s+n2s\b", t, re.M):
                offenders.append(str(f))
    assert not offenders, f"pre-freeze NSX tools must not import n2s: {offenders}"
