"""WP-I (group DATA) -- evaluation conditions, opaque names, loaders and their round-2 invariance (plan §4.2, I8 §4.4,
§4.2 loaders; ROUND3_DECISIONS §1 U3 data rules). Data-backed cases skip without the server data.
    PYTHONHASHSEED=0 python -m pytest -q tests/round3/test_DATA_conditions.py
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
if str(REPO / "src") not in sys.path:
    sys.path.insert(0, str(REPO / "src"))

from n2s import datasets as D  # noqa: E402
from n2s.netlist import is_ground, is_supply, parse_netlist  # noqa: E402

XSCHEM = """** sch_path: /home/someone/lib/xschem/bias_cell.sch
**.subckt bias_cell vdd vss iout ibias
*.ipin ibias
*.opin iout
*.iopin vdd
*.iopin vss
M1 ibias ibias vss vss nmos W=1u L=1u
M2 iout ibias vss vss nmos W=1u L=1u
M3 a ibias vss vss nmos W=1u L=1u
M4 a a vdd vdd pmos W=1u L=1u
Rload iout vdd 10k
L1 a b 1u
L2 b vss 1u
F1 iout vss V1 2
V1 b vss 0
**.ends
.end
"""


def _item():
    c = D.load_spice_top(XSCHEM, "bias_cell")
    c.directives.append("K1 L1 L2 0.9")
    return {"id": "bias_cell", "circuit": c, "caption": "A bias cell", "source": "unit", "spice_text": XSCHEM,
            "title": "bias_cell"}


def test_raw_condition_keeps_semantic_names_and_records_maps():
    out = D.make_condition(_item(), "raw", seed=3)
    c = out["circuit"]
    assert c.name == "top" and c.title is None and out["caption"] is None and out["condition"] == "raw"
    assert "Rload" in {d.name for d in c.devices}
    assert {d.name for d in c.devices} == {d.name for d in _item()["circuit"].devices}
    assert set(out["dev_rename"]) == {d.name for d in _item()["circuit"].devices}
    assert out["dev_name_map"] == {v: k for k, v in out["dev_rename"].items()}
    assert out["net_rename"] == {}
    assert [(p.name, p.direction) for p in out["top_ports"]] == [("vdd", "inout"), ("vss", "inout"), ("iout", "out"),
                                                                 ("ibias", "in")]
    assert c.interface.ports == out["top_ports"]


def test_renumbering_updates_control_and_coupling_references():
    for seed in range(6):
        out = D.make_condition(_item(), "raw", seed=seed)
        c = out["circuit"]
        names = {d.name for d in c.devices}
        f = next(d for d in c.devices if d.kind == "cccs")
        assert f.params["ctrl"] in names and next(d for d in c.devices if d.name == f.params["ctrl"]).kind == "vsrc"
        k = c.directives[0].split()
        assert k[1] in names and k[2] in names
        inv = out["dev_name_map"]
        assert {inv[k[1]], inv[k[2]]} == {"L1", "L2"}


def test_anon_condition_types_rails_and_renames_everything_else():
    out = D.make_condition(_item(), "anon", seed=1)
    c = out["circuit"]
    for n in c.nets():
        assert is_ground(n) or is_supply(n) or re.fullmatch(r"n\d+", n), n
    assert {"vdd", "vss"} <= set(c.nets())
    letters = {d.kind: d.name[0] for d in c.devices}
    assert letters["nmos"] == "M" and letters["res"] == "R" and letters["cccs"] == "F"
    assert all(re.fullmatch(r"[A-Z]\d+", d.name) for d in c.devices)
    assert sorted(p.direction for p in out["top_ports"]) == ["in", "inout", "inout", "out"]
    assert out["id"] == "bias_cell_anon" and out["caption"] is None and out["rename"] == out["net_rename"]
    # the rename maps reproduce the original circuit exactly
    inv_n = {v: k for k, v in out["net_rename"].items()}
    inv_d = out["dev_name_map"]
    orig = {d.name: (d.kind, tuple(d.pins.values())) for d in _item()["circuit"].devices}
    back = {inv_d[d.name]: (d.kind, tuple(inv_n[x] for x in d.pins.values())) for d in c.devices}
    assert back == orig


def test_conditions_are_deterministic_and_seed_dependent():
    a = D.make_condition(_item(), "anon", seed=7)["circuit"]
    b = D.make_condition(_item(), "anon", seed=7)["circuit"]
    assert a.to_spice() == b.to_spice()
    others = {D.make_condition(_item(), "anon", seed=s)["circuit"].to_spice() for s in range(5)}
    assert len(others) > 1


def test_declared_supply_without_a_rail_name_stays_typed_under_anon():
    from n2s.netlist import RailDecl
    it = _item()
    c = it["circuit"]
    for d in c.devices:
        d.pins = {r: ("VBATT" if n == "vdd" else n) for r, n in d.pins.items()}
    c.interface.rails["VBATT"] = RailDecl(net="VBATT", kind="supply", source="declared")
    out = D.make_condition(it, "anon", seed=0)
    assert "vdd" in out["circuit"].nets() and "VBATT" not in out["circuit"].nets()


def test_desc_title_and_keepdesc_conditions():
    it = _item()
    with pytest.raises(ValueError):
        D.make_condition(it, "desc")
    it["desc"] = "A current mirror bias cell."
    assert D.make_condition(it, "desc")["caption"] == "A current mirror bias cell."
    t = D.make_condition(it, "title")
    assert t["circuit"].name == "top" and t["title_line"] == "bias_cell" and t["caption"] is None
    assert t["circuit"].meta["prompt_title"] == "bias_cell"
    k = D.make_condition(it, "anon_keepdesc")
    assert k["caption"] == "A bias cell" and {d.name for d in k["circuit"].devices} == {d.name for d in it["circuit"].devices}
    with pytest.raises(ValueError):
        D.make_condition(it, "nope")


def test_hier_condition_reparses_the_hierarchical_source():
    text = ".subckt inv a y vdd vss\nM1 y a vss vss nmos\nM2 y a vdd vdd pmos\n.ends\nX1 in mid vdd 0 inv\nX2 mid out vdd 0 inv\n.end\n"
    it = {"id": "chain", "circuit": parse_netlist(text, "chain", flatten=True), "spice_text": text, "title": "chain",
          "source": "unit"}
    out = D.make_condition(it, "hier", seed=0)
    assert out["circuit"].name == "top" and len(out["circuit"].devices) == 4 and "hier" in out


def test_anonymize_r2_is_the_round2_function():
    c = parse_netlist("M1 out in 0 0 nmos\nR1 vdd out 1k\n.end", "x")
    a = D.anonymize_r2({"id": "x", "circuit": c, "caption": "cap", "source": "s"}, 0)
    assert a["caption"] == "cap" and a["circuit"].name == "x_anon" and a["id"] == "x_anon"
    assert {d.name for d in a["circuit"].devices} == {"M1", "R1"}
    assert "vdd" not in a["circuit"].nets() and "0" in a["circuit"].nets()


def test_renumber_auto_names_is_type_preserving():
    import random
    names = ["M1", "M2", "M3", "Mtail", "R1", "XM1[0]", "XM1[1]", "XM2", "C10"]
    ren = D.renumber_auto_names(names, random.Random(0))
    new = [ren.get(n, n) for n in names]
    assert len(set(new)) == len(new) and "Mtail" not in ren
    assert {n for n in new if n.startswith("M") and n != "Mtail"} == {"M1", "M2", "M3"}
    assert ren.get("C10", "C10") == "C10"                     # a class with one member keeps its number


def test_spice_ports_from_pininfo_and_subckt_line():
    ps = D.spice_ports("*.PININFO a:I b:O c:B\nM1 a b c c nmos\n")
    assert [(p.name, p.direction) for p in ps] == [("a", "in"), ("b", "out"), ("c", "inout")]
    ps = D.spice_ports(".subckt amp in out vdd vss\nM1 out in vss vss nmos\n.ends\n", top="amp")
    assert [p.name for p in ps] == ["in", "out", "vdd", "vss"] and ps[2].role == "supply" and ps[3].role == "ground"


def test_asc_directives_k_and_function_flags():
    from n2s.netlist import Circuit
    asc = ("TEXT 256 40 Left 2 !K L1 L2 0.9\nTEXT 0 0 Left 2 !.tran 1m\\n.function f(x) x*2\n"
           "TEXT 0 0 Left 2 ;comment\n")
    c = Circuit("t", [])
    dirs = D._flag_asc(c, asc)
    assert dirs == ["K L1 L2 0.9", ".tran 1m", ".function f(x) x*2"]
    assert c.requires == {"K", "func"} and c.directives == ["K L1 L2 0.9", ".function f(x) x*2"]


def test_opaque_flag_and_profile_default(monkeypatch):
    monkeypatch.delenv("N2S_PROFILE", raising=False)
    assert D._r3_default() is False
    monkeypatch.setenv("N2S_PROFILE", "r3")
    assert D._r3_default() is True


def test_ltspice_loader_flags_and_manifest_with_local_symbols(tmp_path, monkeypatch):
    """Exercise the loader contract with synthetic geometry, independent of Weave installation."""
    import json
    from n2s.baselines import weave

    source = tmp_path / "source"
    source.mkdir()
    symbols = tmp_path / "symbols.json"
    symbols.write_text(json.dumps({"ind2": {"pins": [[0, 0], [0, 80]], "bbox": [-16, 0, 16, 80]}}))
    text = ("Version 4\nSHEET 1 880 680\nWIRE 0 80 160 80\n"
            "FLAG 0 80 0\nFLAG 0 0 vin\nIOPIN 0 0 In\nFLAG 160 0 vout\nIOPIN 160 0 Out\n"
            "SYMBOL ind2 0 0 R0\nSYMATTR InstName L1\nSYMATTR Value 10u\n"
            "SYMBOL ind2 160 0 R0\nSYMATTR InstName L2\nSYMATTR Value 20u\n"
            "TEXT 0 120 Left 2 !K1 L1 L2 0.9\n")
    (source / "coupled_a.asc").write_text(text)
    (source / "coupled_b.asc").write_text(text)
    (source / "malformed.asc").write_text("SYMBOL ind2 invalid 0 R0\n")
    monkeypatch.setattr(D, "LT_DIR", source)
    monkeypatch.setenv("N2S_PROFILE", "r3")
    monkeypatch.setenv("N2S_WEAVE_SYMBOLS", str(symbols))
    weave._symbols.cache_clear()
    try:
        items, rej = D.circuits_ltspice(opaque=True, with_rejects=True)
        assert len(items) == 2 and len(rej) == 1
        assert all(re.fullmatch(r"lt\d{3}", it["circuit"].name) for it in items)
        assert len({it["opaque_id"] for it in items}) == 2
        for it in items:
            c = it["circuit"]
            assert "K" in it["requires"] and any(str(d).startswith("K1 L1 L2") for d in c.directives)
            assert c.device("L1").params["value"] == "10u" and c.device("L2").params["value"] == "20u"
            assert [(p.name, p.direction) for p in c.interface.ports] == [("vin", "in"), ("vout", "out")]
        assert "ValueError" in rej[0]["reason"] and rej[0]["path"].endswith("malformed.asc")
        manifest_dir = tmp_path / "manifest"
        man = D.write_manifest("ltspice", items, rej, manifest_dir)
        assert man["n_items"] == 2 and (manifest_dir / "ltspice.rejects.json").exists()
        assert len(items) + len(rej) == len(list(source.rglob("*.asc")))
    finally:
        weave._symbols.cache_clear()


HAVE_SERVER_DATA = D.ALIGN_DIR.exists() and D.AG_PATH.exists()


@pytest.mark.skipif(not HAVE_SERVER_DATA, reason="benchmark data only on pw-server")
def test_align_loader_round2_names_unless_opaque_and_rejects_reported():
    a = D.align(opaque=False)
    items, rej = D.align(opaque=True, with_rejects=True)
    assert [i["id"] for i in a] == [i["id"] for i in items]
    for x, y in zip(a, items):
        assert x["circuit"].name == x["id"].removeprefix("al_") and re.fullmatch(r"al\d{3}", y["circuit"].name)
        assert y["title"] == x["circuit"].name and y["opaque_id"] == y["circuit"].name
        assert [(d.name, d.kind, d.pins) for d in x["circuit"].devices] == \
               [(d.name, d.kind, d.pins) for d in y["circuit"].devices]
    assert len(items) + len(rej) == len(list(D.ALIGN_DIR.glob("*.sp")))
    assert all(r["reason"] for r in rej)


@pytest.mark.skipif(not HAVE_SERVER_DATA, reason="benchmark data only on pw-server")
def test_ag_items_declare_vss_as_the_dataset_ground():
    it = D.analoggenie()[0]
    c = it["circuit"]
    assert c.interface.ground_alias == "VSS" and c.interface.rails["VSS"].kind == "ground"
    assert c.interface.rails["VSS"].source == "declared" and "VSS" in c.globals


@pytest.mark.skipif(not (HAVE_SERVER_DATA and D.LT_DIR.exists()), reason="LTspice data only on pw-server")
def test_ltspice_loader_flags_and_manifest(tmp_path):
    items, rej = D.circuits_ltspice(opaque=True, with_rejects=True)
    assert items and all(re.fullmatch(r"lt\d{3}", it["circuit"].name) for it in items)
    assert len({it["opaque_id"] for it in items}) == len(items)
    k_items = [it for it in items if "K" in it["requires"]]
    assert k_items and all(any(str(x).startswith("K") for x in it["circuit"].directives) for it in k_items)
    man = D.write_manifest("ltspice", items, rej, tmp_path)
    assert man["n_items"] == len(items) and (tmp_path / "ltspice.rejects.json").exists()
    assert len(items) + len(rej) == len(list(D.LT_DIR.rglob("*.asc")))


@pytest.mark.skipif(not HAVE_SERVER_DATA, reason="benchmark data only on pw-server")
def test_anon_test_arm_has_no_description_and_type_only_names():
    sys.path.insert(0, str(REPO / "scripts"))
    from run_bench import load_set
    items = load_set("anon_test", 30, 1)
    assert len(items) == 45 and not any(it.get("caption") for it in items)
    for it in items:
        assert all(re.fullmatch(r"[A-Z]\d+", d.name) for d in it["circuit"].devices)
        assert it["orig_circuit"] is not None and it["rename"]
