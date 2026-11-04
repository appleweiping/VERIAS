"""I1 (round 3, design stage) -- the parts of the verification contract added after the design review.

Each test asserts the CORRECT behaviour of the final design (refine-logs/round3/I1_design.md) and FAILS on the
round-2 code, except the ones marked GUARD (they pass today and must keep passing).

  A. dialect-aware numbers (Spectre scale factors are case-sensitive, 'M' = mega) and model tokens that look like
     numbers (2N3904, 1N4148) stay identifiers
  B. relations beyond F/H: K couplings (5 of the 54 LTspice benchmark circuits use them), parameter directives
  C. MOS drain/source interchange carries the pin-attached parameters (ad/as, pd/ps, nrd/nrs)
  D. the draw.io reader must accept draw.io's own <object>/<UserObject> wrapper (written as soon as a user uses
     Edit Data), and a drawing re-saved by draw.io itself must still verify (GUARD; needs the draw.io app)
  E. display policy: attributes that tell same-kind devices apart are visible on the device; constant ones are
     visible once (legend)
  F. result reporting: separate levels, attribute columns N/A when the input carries no attributes
  G. Weave adapter: true values reach Weave's .asc and are read back; symbol polarity matches the netlist
     (replaces test_I1_param_equivalence.py::test_weave_adapter_passes_true_values, which asserted the wrong fix)

Run (server):
  cd /media/lenovo/data2/netlist2schematic/r3/I1 && PYTHONPATH=/media/lenovo/data2/netlist2schematic/dev/src \
  /media/lenovo/data2/anaconda3/envs/n2s/bin/python -m pytest -q -p no:cacheprovider -rA test_I1_contract_r3.py
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from n2s.agent import realize_intent
from n2s.drawio import read_drawio, to_drawio
from n2s.extract import extract
from n2s.graph import equivalent
from n2s.netlist import parse_netlist
from n2s.pipeline import evaluate
from n2s.recognize import recognize

DRAWIO_APP = Path("/media/lenovo/data2/netlist2schematic/tools/drawio-app/drawio")

_SFX = [("meg", 1e6), ("mil", 25.4e-6), ("t", 1e12), ("g", 1e9), ("k", 1e3), ("m", 1e-3), ("u", 1e-6),
        ("n", 1e-9), ("p", 1e-12), ("f", 1e-15), ("a", 1e-18)]


def spice_num(s):
    s = str(s).strip().lower().strip("{}'\"")
    m = re.fullmatch(r"([-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?)([a-z]*)", s)
    if not m:
        return None
    x, sfx = float(m.group(1)), m.group(2)
    for k, f in _SFX:
        if sfx.startswith(k):
            return x * f
    return x


def eq(a, b, mode="strict", **kw):
    return equivalent(parse_netlist(a, "a", **kw), parse_netlist(b, "b", **kw), mode)


def draw(c):
    sch, ev = realize_intent(c, recognize(c), {})
    return sch, ev


def cell_index(root):
    """{id: (holder, mxCell)} for bare mxCells and for <object>/<UserObject>-wrapped cells (draw.io's encoding)."""
    out = {}
    for el in root.iter():
        if el.tag in ("object", "UserObject"):
            inner = el.find("mxCell")
            if inner is not None:
                out[el.get("id")] = (el, inner)
        elif el.tag == "mxCell" and el.get("id") is not None:
            out[el.get("id")] = (el, el)
    return out


def visible_text(holder, cell):
    """What the reader of the drawing sees: the label (object) or value (bare cell), placeholders resolved."""
    raw = holder.get("label") if holder is not cell else cell.get("value")
    raw = raw or ""
    if holder is not cell and holder.get("placeholders") == "1":
        raw = re.sub(r"%([A-Za-z0-9_]+)%", lambda m: holder.get(m.group(1), ""), raw)
    raw = re.sub(r"(?i)<br\s*/?>|</div>|<div[^>]*>", "\n", raw)
    raw = re.sub(r"<[^>]+>", "", raw).replace("&nbsp;", " ")
    return raw


# ============================================================================== A. dialect-aware numbers
SPECTRE_1M = "simulator lang=spectre\nV1 (a 0) vsource dc=1\nR1 (a 0) resistor r=1M\n"


def test_spectre_capital_M_is_mega_not_milli():
    """Spectre scale factors are case-sensitive: M = 1e6, m = 1e-3. SPICE 'R1 a 0 1M' is 1 milliohm."""
    assert not equivalent(parse_netlist(SPECTRE_1M, "s"), parse_netlist("V1 a 0 1\nR1 a 0 1M", "p"), "strict"), \
        "a 1 Mohm Spectre resistor is reported equivalent to a 1 mohm SPICE resistor"


def test_GUARD_spectre_1M_equals_spice_1meg():
    assert equivalent(parse_netlist(SPECTRE_1M, "s"), parse_netlist("V1 a 0 1\nR1 a 0 1Meg", "p"), "strict")


def test_spectre_scale_factors_are_case_sensitive():
    a = parse_netlist("simulator lang=spectre\nV1 (a 0) vsource dc=1\nR1 (a 0) resistor r=1m\n", "a")
    b = parse_netlist("simulator lang=spectre\nV1 (a 0) vsource dc=1\nR1 (a 0) resistor r=1M\n", "b")
    assert not equivalent(a, b, "strict"), "Spectre r=1m (milliohm) and r=1M (megohm) reported equivalent"


def test_GUARD_spice_scale_factors_are_case_insensitive():
    assert eq("V1 a 0 1\nR1 a 0 1M", "V1 a 0 1\nR1 a 0 1m")          # both milli in SPICE


def test_bjt_model_token_is_an_identifier_not_a_number():
    """LTspice benchmark values such as 2N3904 / 2N3906 / 1N4148 are model names; read as numbers they would all be
    'two nano' / 'one nano' and compare equal."""
    base = "V1 vcc 0 5\nR1 vcc c 1k\nR2 vcc b 100k\nQ1 c b 0 {}\n"
    assert not eq(base.format("2N3904"), base.format("2N3906")), "BJT model 2N3904 vs 2N3906 not compared"


# ============================================================================== B. relations and directives
def test_k_coupling_is_part_of_the_circuit():
    base = "V1 a 0 AC 1\nL1 a 0 1u\nL2 b 0 1u\nR1 b 0 50\n"
    assert not eq(base + "K1 L1 L2 0.99\n", base), "a transformer is reported equivalent to two separate inductors"
    assert not eq(base + "K1 L1 L2 0.99\n", base + "K1 L1 L2 0.5\n"), "coupling coefficient not compared"


def test_ltspice_benchmark_keeps_k_couplings():
    """5 of the 54 LTspice benchmark circuits contain K statements (TEXT '!K...'); the round-2 IR drops them, so
    their 'verified' drawings show uncoupled inductors."""
    from n2s import datasets as D
    item = next((it for it in D.circuits_ltspice() if it["id"].startswith("lt_Example_of_mutually_coupled")), None)
    if item is None:
        pytest.skip("benchmark circuit not available")
    c = item["circuit"]
    kept = any(getattr(d, "kind", "") == "coupling" for d in c.devices) or \
        any(str(x).lower().lstrip("!").startswith("k") for x in getattr(c, "directives", []) or [])
    assert kept, f"K coupling of {item['id']} is not in the benchmark IR: {[(d.name, d.kind) for d in c.devices]}"


def test_param_directive_value_is_part_of_the_design():
    text = ".param rb=20k\nV1 a 0 1\nR1 a b {rb}\nR2 b 0 10k\n"
    # R3 output verification needs the source's explicit typed/scoped values;
    # profile=None intentionally retains the legacy raw-value representation.
    c = parse_netlist(text, "p", profile="r3")
    sch, ev = draw(c)
    assert ev["verified"] and ev["exact_full"] is True
    other = parse_netlist(text.replace("rb=20k", "rb=30k"), "p", profile="r3")
    changed = evaluate(other, sch)
    # ACCEPTANCE.md S1: attribute/card changes use full fidelity; anonymous
    # topology is deliberately unchanged by the different parameter value.
    assert changed["exact_topo"] is True
    assert changed["exact_full"] is False and changed["verified"] is False, \
        "the drawing verifies against a different .param value"


# ============================================================================== C. pin-attached parameters
MOS_AD = "M1 {d} g {s} 0 nch W=1u L=1u ad={ad} as={as_}\nV1 d 0 1\nV2 g 0 1\nR1 s 0 1k\n"


def test_GUARD_drain_source_swap_with_areas_swapped_is_equivalent():
    a = MOS_AD.format(d="d", s="s", ad="1p", as_="2p")
    b = MOS_AD.format(d="s", s="d", ad="2p", as_="1p")
    assert eq(a, b)


def test_drain_source_swap_without_swapping_areas_is_a_change():
    a = MOS_AD.format(d="d", s="s", ad="1p", as_="2p")
    b = MOS_AD.format(d="s", s="d", ad="1p", as_="2p")      # drain area now sits on net s
    assert not eq(a, b), "pin-attached parameters (ad/as) are not tied to the terminal they describe"


def test_GUARD_multiplier_is_not_parallel_devices():
    """Structural policy (no series/parallel reduction): m=2 is not two drawn m=1 devices."""
    a = "M1 d g 0 0 nch W=1u L=1u m=2\nV1 d 0 1\nV2 g 0 1\n"
    b = "M1a d g 0 0 nch W=1u L=1u\nM1b d g 0 0 nch W=1u L=1u\nV1 d 0 1\nV2 g 0 1\n"
    assert not eq(a, b)


# ============================================================================== D. draw.io's own encoding
DIVIDER = "* divider\nV1 vin 0 DC 1.8\nR1 vin vout 1k\nR2 vout 0 2k\n.end"


def wrap_devices(xml):
    """What draw.io writes after Edit Data on a cell: <object label=.. id=..><mxCell (no id/value)/></object>."""
    root = ET.fromstring(xml)
    rt = root.find(".//root")
    wrapped = 0
    for i, cell in enumerate(list(rt)):
        if cell.tag in ("object", "UserObject") and cell.get("n2s_role") == "device":
            cell.tag = "UserObject"
            cell.set("note", "edited")
            wrapped += 1
            continue
        if cell.tag == "mxCell" and "n2s=device" in (cell.get("style") or ""):
            obj = ET.Element("object", {"label": cell.get("value") or "", "id": cell.get("id"), "note": "edited"})
            del cell.attrib["id"]
            cell.attrib.pop("value", None)
            rt.remove(cell)
            obj.append(cell)
            rt.insert(i, obj)
            wrapped += 1
    assert wrapped == 3, "the wrapper round trip must exercise all three real devices"
    return ET.tostring(root, encoding="unicode")


def test_object_wrapped_cells_are_read():
    c = parse_netlist(DIVIDER, "div", profile="r3")
    sch, ev = draw(c)
    assert ev["verified"] and ev["exact_full"] is True
    ext, _ = extract(read_drawio(wrap_devices(to_drawio(sch))))
    assert len(ext.devices) == 3 and equivalent(c, ext, "strict"), \
        f"after a user adds a property in draw.io the file no longer reads: {[d.name for d in ext.devices]}"


@pytest.mark.skipif(not DRAWIO_APP.exists() or shutil.which("xvfb-run") is None, reason="draw.io app not available")
def test_GUARD_drawio_resave_still_verifies():
    c = parse_netlist(DIVIDER, "div")
    sch, _ = draw(c)
    with tempfile.TemporaryDirectory() as td:
        src, dst = Path(td) / "d.drawio", Path(td) / "d.xml"
        src.write_text(to_drawio(sch))
        env = {k: v for k, v in os.environ.items() if k != "LD_LIBRARY_PATH"}
        subprocess.run(["timeout", "120", "xvfb-run", "-a", str(DRAWIO_APP), "--no-sandbox", "--disable-gpu", "-x",
                        "-f", "xml", "--uncompressed", "-o", str(dst), str(src)], capture_output=True, env=env)
        assert dst.exists(), "draw.io export failed"
        ext, _ = extract(read_drawio(dst.read_text()))
    assert equivalent(c, ext, "strict")


# ============================================================================== E. display policy
ALIGN_5T_OTA = """.subckt five_transistor_ota vbias vss vdd von vin vip
mn1 tail vbias vss vss n w=270e-9 l=20e-9 nfin=4 nf=2 m=8
mn2 von vin tail vss n w=270e-9 l=20e-9 nfin=4 nf=2 m=16
mn3 vop vip tail vss n w=270e-9 l=20e-9 nfin=4 nf=2 m=16
mp4 von vop vdd vdd p w=270e-9 l=20e-9 nfin=4 nf=2 m=4
mp5 vop vop vdd vdd p w=270e-9 l=20e-9 nfin=4 nf=2 m=4
.ends five_transistor_ota
"""


def test_distinguishing_attributes_visible_and_constants_in_legend():
    from n2s.datasets import load_spice_top
    c = load_spice_top(ALIGN_5T_OTA, "five_transistor_ota")
    sch, ev = draw(c)
    root = ET.fromstring(to_drawio(sch))
    idx = cell_index(root)
    texts = {i: visible_text(h, m) for i, (h, m) in idx.items()}
    dev_text = {d.name: texts.get(f"dev_{d.name}", "") for d in c.devices}
    missing = []
    for d in c.devices:                                     # m is the attribute that differs (8 / 16 / 4)
        toks = re.findall(r"(?i)\bm\s*=\s*([0-9.]+[a-z]*)", dev_text[d.name])
        if not any(spice_num(t) == spice_num(d.params["m"]) for t in toks):
            missing.append(d.name)
    assert not missing, f"multiplicity not shown on {missing}; device texts {dev_text}"
    allt = "\n".join(texts.values()).lower()
    for k, v in (("nfin", 4), ("nf", 2), ("w", 270e-9), ("l", 20e-9)):   # constant within each model: legend
        vals = [spice_num(x) for x in re.findall(rf"\b{k}\s*=\s*([0-9.e+-]+[a-z]*)", allt)]
        assert any(x is not None and abs(x - v) <= 1e-9 * v for x in vals), f"{k}={v} not visible anywhere"


# ============================================================================== F. reporting levels
def test_result_levels_are_separate_and_na_without_attributes():
    c = parse_netlist("M1 n1 vinp nt 0 nmos\nM2 vout vinn nt 0 nmos\nM3 n1 n1 vdd vdd pmos\n"
                      "M4 vout n1 vdd vdd pmos\nM5 nt vb 0 0 nmos\n", "ag_like")
    sch, ev = draw(c)
    need = {"exact_topo", "exact_bound", "exact_attr", "verify_level", "attr_total", "attr_preserved"}
    assert need <= set(ev), f"missing result keys {sorted(need - set(ev))}"
    assert ev["attr_total"] == 0 and ev["exact_attr"] is None, "attribute level must be N/A, not 'passed'"


# ============================================================================== G. Weave adapter
@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_weave_adapter_true_values_and_polarity():
    from n2s.baselines import weave
    if not (weave.WEAVE_DIR / "symbols.json").exists():
        pytest.skip("Weave not available")
    c = parse_netlist("V1 vdd 0 1.8\nR1 vdd out 47k\nC1 out 0 3.3p\nM1 out in 0 0 n w=1u l=180n\n"
                      "M2 out in vdd vdd p w=2u l=180n\nV2 in 0 0.9\n", "wv")
    sch, info = weave.run(c)
    ext, _ = extract(sch)
    kinds = {d.name: d.kind for d in ext.devices}
    assert kinds.get("M1") == "nmos" and kinds.get("M2") == "pmos", f"symbol polarity differs from the netlist: {kinds}"
    vals = {d.name: (d.params or {}).get("value", "") for d in ext.devices}
    assert spice_num(vals.get("R1", "")) == 47e3 and abs((spice_num(vals.get("C1", "")) or 0) - 3.3e-12) < 1e-24, \
        f"Weave's SYMATTR values not read back: {vals}; asc excerpt: {info.get('asc', '')[:300]}"
