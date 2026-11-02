"""Round 7 (NSX generality test): the dev-pool pipeline helpers of scripts/r7_nsx/ (no network, no EDA tool needed
except where marked). Run with N2S_PROFILE=r3 and PYTHONPATH=src:.:scripts (as the acceptance suite)."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
R7 = ROOT / "scripts" / "r7_nsx"
for p in (ROOT / "src", ROOT, ROOT / "scripts", R7):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
LOCK = ROOT / "data" / "locked" / "nsx_v1"
XSCHEM_DEVICES = Path("/root/eda/envs/eda/share/xschem/xschem_library/devices")

P0_ANALOG = "c_e55725e64f16"     # IHP-AnalogAcademy dynamic comparator (NSX-dev P0)


def test_blinding_guard_refuses_frame_and_unknown_ids():
    import r7common as R
    frame = json.loads((LOCK / "candidates.json").read_text(encoding="utf-8"))["candidates"]
    with pytest.raises(SystemExit):
        R.require_p0([frame[0]["id"]])              # a frame cell: refused before anything is read or fetched
    with pytest.raises(SystemExit):
        R.require_p0(["c_000000000000"])
    got = R.require_p0([P0_ANALOG])
    assert got[P0_ANALOG]["repo"] == "IHP-GmbH/IHP-AnalogAcademy"


def test_blinding_guard_refuses_p0_cells_listed_in_the_frame_file():
    """A P0 drawing that candidates.json lists (as a partner of a human-human ceiling pair) is a listed cell: the
    task rule forbids opening it, so the guard refuses it although it is in nsx_dev_pool.json."""
    import re
    import r7common as R
    p0 = R.p0_cells()
    listed = set(re.findall(r"\bc_[0-9a-f]{12}\b", (LOCK / "candidates.json").read_text(encoding="utf-8")))
    listed_p0 = sorted(listed & set(p0))
    assert listed_p0                                  # four ceiling partners at the time of writing
    refused = R.blinding_refusal(listed_p0)
    assert set(refused) == set(listed_p0)
    for i in listed_p0:
        with pytest.raises(SystemExit):
            R.require_p0([i])


def test_p0_and_frame_are_disjoint():
    import r7common as R
    listed_ids, listed_files, listed_shas, _ = R._frame_keys()
    p0 = R.p0_cells()
    frame = {c["id"] for c in json.loads((LOCK / "candidates.json").read_text(encoding="utf-8"))["candidates"]}
    assert not set(p0) & frame
    allowed = {i: c for i, c in p0.items() if i not in listed_ids}
    own = [(c["repo"], f) for c in allowed.values() for f in c["closure"] if not R.is_pdk_lib_file(c, f["path"])]
    assert not {(r, f["path"]) for r, f in own} & listed_files
    assert not {f.get("sha256") for _, f in own} & listed_shas
    assert not R.blinding_refusal(sorted(allowed))     # the guard refuses exactly the listed P0 cells


def test_tcl_hook_scan(tmp_path):
    import r7common as R
    cell = {"repo": "o/r", "closure": [{"path": "a/x.sch"}, {"path": "sky130_fd_pr/nfet_01v8.sym"}]}
    base = tmp_path / "o__r"
    (base / "a").mkdir(parents=True)
    (base / "sky130_fd_pr").mkdir(parents=True)
    (base / "a" / "x.sch").write_text("v {xschem version=3.4.5}\nC {devices/res.sym} 0 0 0 0 {name=R1}\n")
    (base / "sky130_fd_pr" / "nfet_01v8.sym").write_text("T {tcleval(gm=[ngspice::get_node x])} 0 0 0 0 0.1 0.1 {}\n")
    s = R.tcl_scan(cell, tmp_path)
    assert not s["hook"] and len(s["hits"]) == 1 and s["hits"][0]["pdk"]       # PDK-library hook only: allowed
    (base / "a" / "x.sch").write_text('C {devices/launcher.sym} 0 0 0 0 {tclcommand="exec rm -rf /"}\n')
    assert R.tcl_scan(cell, tmp_path)["hook"]


def test_passive_cards_wrapper_adds_model_cards():
    from make_inputs import passive_cards_wrapper
    from n2s.pdk import to_primitive_spice
    text = ("** sch_path: /x/ota.sch\n**.subckt ota a b vss\n*.iopin a\n"
            "XM1 a b vss vss sg13_lv_nmos w=1u l=0.13u ng=1 m=1\nXC2 a b cap_cmim w=1e-6 l=1e-6 m=1\n"
            "XR3 a b vss rppd w=0.5e-6 l=1e-6 m=1 b=0\n**.ends\n.end\n")
    conv, rep = to_primitive_spice(text)
    # round 7 (generality, P1 fixed in n2s.wpi.pdk): the converter itself writes the passive cards, so the diagnostic
    # wrapper finds nothing left to add (before the fix: MOS polarity cards only, finding F1)
    assert ".model cap_cmim c" in conv and ".model rppd r" in conv
    conv2, rep2 = passive_cards_wrapper(to_primitive_spice)(text)
    assert conv2 == conv and "diag_passive_cards" not in rep2


def test_craw_deck_round_trip(tmp_path):
    """C-raw item -> deck -> load_item gives the same devices, ports (with directions) and rails."""
    import n2s.datasets as D
    from make_inputs import deck_text, diff_sig, signature
    from run_align_deepseek import load_item
    text = ("** sch_path: /x/ota.sch\n**.subckt ota vdd vin vout vss\n*.iopin vdd\n*.ipin vin\n*.opin vout\n"
            "*.iopin vss\nXM1 vout vin vss vss sg13_lv_nmos w=1u l=0.13u ng=1 m=1\n"
            "XM2 vout vout vdd vdd sg13_lv_pmos w=2u l=0.13u ng=1 m=1\nXM3 n1 vin vss vss sg13_lv_nmos w=1u l=1u ng=2 m=1\n"
            "XM4 n1 n1 vdd vdd sg13_lv_pmos w=2u l=1u ng=1 m=2\n**.ends\n.end\n")
    from n2s.pdk import to_primitive_spice
    conv, rep = to_primitive_spice(text, "sg13g2")
    c = D.load_spice_top(conv, "ota")
    ports = D.spice_ports(text, top="ota")
    c.interface.ports = ports
    item = {"id": "t", "circuit": c, "top_ports": ports, "title": "ota"}
    cr = D.make_condition(item, "raw", seed=0)
    deck = tmp_path / "t.sp"
    deck.write_text(deck_text(cr["circuit"], cr["top_ports"]))
    back = load_item(deck)["circuit"]
    assert diff_sig(signature(cr["circuit"]), signature(back)) == []
    assert [(p.name, p.direction) for p in back.interface.ports] == [("vdd", "inout"), ("vin", "in"),
                                                                       ("vout", "out"), ("vss", "inout")]
    assert "* top" == deck.read_text().splitlines()[0] and "ota" not in deck.read_text()   # no title / path leaks


def test_ngspice_checker_reads_craw_deck(tmp_path):
    """scripts/r6_ngspice_check.py side A reads a C-raw deck: one subckt, PDK MOS by model card, PDK passives."""
    import r6_ngspice_check as R6
    deck = tmp_path / "t.sp"
    deck.write_text("* top\n*n2s:version 1\n*.ipin a\n.model sg13_lv_nmos nmos\n.model cap_cmim c\n"
                    ".subckt top a b vss\nM1 a b vss vss sg13_lv_nmos w=1u l=0.13u ng=1 m=1\n"
                    "C2 a b cap_cmim w=1e-6 l=2e-6 m=1\n.ends top\n.end\n")
    s = R6.side_original(deck)
    kinds = {p.name: (p.kind, p.pol) for p in s["prims"]}
    assert kinds == {"m1": ("mos", "n"), "c2": ("cap", "")} and not s["unsupported"]


@pytest.mark.skipif(not XSCHEM_DEVICES.is_dir(), reason="xschem device library not installed")
def test_net_islands_label_split(tmp_path):
    """A net drawn as two wire islands joined only by equal-name labels is a label net; a single island is not."""
    from annotate_from_sch import net_islands
    from n2s.eda.xschem_read import read_sch
    sch = tmp_path / "t.sch"
    sch.write_text("v {xschem version=3.4.5 file_version=1.2}\nG {}\nK {}\nV {}\nS {}\nE {}\n"
                   "N 0 -30 0 -60 {lab=a}\nN 100 -30 100 -60 {lab=a}\n"
                   "C {res.sym} 0 0 0 0 {name=R1 value=1k}\nC {res.sym} 100 0 0 0 {name=R2 value=1k}\n"
                   "C {lab_pin.sym} 0 -60 0 0 {name=l1 lab=a}\nC {lab_pin.sym} 100 -60 0 0 {name=l2 lab=a}\n"
                   "N 0 30 100 30 {lab=b}\n")
    s = read_sch(str(sch), [str(XSCHEM_DEVICES.parent), str(XSCHEM_DEVICES)])
    isl = net_islands(s)
    assert isl["a"]["islands"] == 2 and isl["a"]["labels"] == 2
    pins = s.meta["xschem"]["devices"]["R1"]["pins"]
    other = next(n for n in pins.values() if n != "a")        # the bottom wire joins R1 and R2 directly
    assert other == s.meta["xschem"]["devices"]["R2"]["pins"][next(r for r, n in pins.items() if n == other)]
    assert isl[other]["islands"] == 1 and isl[other]["labels"] == 0


def test_ngspice_diag_ignores_only_sky130_lvs_keys():
    """The diagnostic wrapper drops 'only on the original' issues for the sky130 LVS-dropped keys only."""
    from types import SimpleNamespace as NS
    from ngspice_diag import wrap_param_issues
    issues = ["m1.ad only on the original ('x')", "m1.w 1 vs 2", "m1.foo only on the original (3)",
              "m1.mult only on the original (4)"]
    f = wrap_param_issues(lambda a, b: list(issues))
    sky = NS(model="sky130_fd_pr__nfet_01v8")
    assert f(sky, sky) == ["m1.w 1 vs 2", "m1.foo only on the original (3)"]
    ihp = NS(model="sg13_lv_nmos")
    assert f(ihp, ihp) == issues


def test_supply_ports_are_kept_out_of_the_port_side_term(tmp_path):
    """ALIGN convention: supply / ground pins are not scored by port_side (load_reference reads only pin_stub)."""
    from n2s.designer_fidelity import load_reference
    ann = {"circuit": "t", "devices": [{"netlist_name": "M1", "netlist_kind": "nmos", "center": [0, 0]},
                                       {"netlist_name": "M2", "netlist_kind": "nmos", "center": [100, 0]}],
           "ports": [{"net": "vin", "anchor": [-50, 0], "drawn_as": "pin_stub"},
                     {"net": "vdd", "anchor": [50, -80], "drawn_as": "supply_pin_stub"}],
           "rails": [{"net": "vdd"}], "net_presentation": [], "symmetry": []}
    deck = tmp_path / "t.sp"
    deck.write_text("* t\n.model n nmos\n.subckt top vin vdd\nM1 vdd vin 0 0 n\nM2 vdd vdd 0 0 n\n.ends top\n.end\n")
    p = tmp_path / "t.json"
    p.write_text(json.dumps(ann))
    ref = load_reference(p, netlist=deck)
    assert set(ref.layout.ports) == {"vin"} and set(ref.port_sides) == {"vin"}


@pytest.mark.skipif(not Path("/tmp/claude-0/r7/nsx/annotations/c_e55725e64f16.json").exists(),
                    reason="dev-cell annotations not built on this machine")
def test_dev_annotation_marks_rail_ports_unscored():
    a = json.loads(Path("/tmp/claude-0/r7/nsx/annotations/c_e55725e64f16.json").read_text(encoding="utf-8"))
    rails = {r["net"] for r in a["rails"]}
    for p in a["ports"]:
        assert (p["drawn_as"] == "supply_pin_stub") == (p["net"] in rails), p
        assert p["side"] in ("left", "right", "top", "bottom", "interior")


def test_orientation_terms_use_gate_side_and_source_direction():
    """gate_side / source_toward of the annotation are scored (outside DF); drain / source are matched by net."""
    from types import SimpleNamespace as NS
    from layout_fidelity import orientation_terms
    ref = NS(layout=NS(gate_side={"m1": "left", "m2": "left"}, source_toward={"m1": "down", "m2": "down"}))
    gen = NS(centers={"m1": (0, 0), "m2": (100, 0)},
             pins={"m1": {"g": (-20, 0), "d": (20, -30), "s": (20, 30)},       # gate left, source down
                   "m2": {"g": (120, 0), "d": (120, 30), "s": (120, -30)}})    # gate right, drawn d/s swapped
    t = orientation_terms(gen, ref, False, drawn_nets={"m1": ("a", "0"), "m2": ("0", "b")},
                          input_nets={"m1": ("a", "0"), "m2": ("b", "0")})
    assert t["gate_side_agree"] == 0.5 and t["source_dir_agree"] == 1.0      # m2's source (net 0) is drawn below
    t = orientation_terms(gen, ref, True, drawn_nets={"m1": ("a", "0"), "m2": ("0", "b")},
                          input_nets={"m1": ("a", "0"), "m2": ("b", "0")})
    assert t["gate_side_agree"] == 0.5                                          # mirrored: m2 agrees, m1 not
    t = orientation_terms(gen, ref, False, drawn_nets={"m1": ("x", "x")}, input_nets={"m1": ("x", "x")})
    assert t["n_source_dir_skipped"] == 2 and t["source_dir_agree"] is None    # d = s (MOS cap) / unknown: skipped


def test_check_craw_finds_conversion_errors():
    """The independent designer -> C-raw check accepts a faithful conversion and reports injected errors."""
    from check_craw import check_input
    sim = ("** sch_path: /x/t.sch\n**.subckt t vin vout gnd\n*.ipin vin\n*.opin vout\n*.iopin gnd\n"
           "XM3 vout vin gnd gnd sg13_lv_nmos w=1u l=0.13u ng=1 m=1\n"
           "XR1 vout net1 gnd rppd w=0.5e-6 l=1e-6 m=1 b=0\n**.ends\n.end\n")
    deck = ("* top\n*n2s:version 1\n*.ipin vin\n*.opin vout\n*.iopin gnd\n.model sg13_lv_nmos nmos\n"
            ".subckt top vin vout gnd\nM1 vout vin 0 0 sg13_lv_nmos w=1u l=0.13u ng=1 m=1\n"
            "R2 vout net1 rppd w=0.5e-6 l=1e-6 m=1 b=0 n2s_b=gnd\n.ends top\n.end\n")
    ren = {"dev": {"M1": "M3", "R2": "R1"}, "net": {"vin": "vin", "vout": "vout", "gnd": "0", "net1": "net1"}}
    r = check_input(ren, deck, sim)
    assert r["ok"], r["issues"]
    assert r["spice_ground_alias"] == ["gnd"]
    bad = [deck.replace("M1 vout vin 0 0", "M1 vin vout 0 0"),                 # drain / gate exchanged
           deck.replace("ng=1 m=1\nR2", "ng=2 m=1\nR2"),                        # a parameter changed
           deck.replace("M1 vout vin 0 0 sg13_lv_nmos", "M1 vout vin 0 0 sg13_lv_pmos"),   # polarity
           deck.replace("n2s_b=gnd", "n2s_b=vout"),                             # body pin lost / moved
           deck.replace("*.opin vout", "*.ipin vout")]                          # port direction
    for b in bad:
        assert not check_input(ren, b, sim)["ok"], b


def test_sample_mode_needs_the_freeze_tag(tmp_path, monkeypatch):
    """Round 7: the drawn sample's cells are allowed only with a manifest whose freeze tag exists at its commit."""
    import json
    import pytest
    sys_path = str(ROOT / "scripts" / "r7_nsx")
    import sys
    if sys_path not in sys.path:
        sys.path.insert(0, sys_path)
    import r7common as R
    man = tmp_path / "sample.json"
    man.write_text(json.dumps({"freeze_tag": "r7-no-such-tag", "freeze_commit": "0" * 40,
                               "candidates_sha256": "x", "sample": [{"id": "c_000000000000"}]}))
    monkeypatch.setenv(R.SAMPLE_ENV, str(man))
    with pytest.raises(SystemExit):
        R.sample_cells()
    monkeypatch.delenv(R.SAMPLE_ENV)
    assert R.sample_cells() == {}


# ------------------------------------------------------------------ round 7: hierarchical cells (found before the freeze)
def test_pragma_restored_hierarchical_path():
    """A flattened hierarchical device restored from a '*n2s:map' pragma keeps the path ('x1', 'M2'), so every writer
    and checker spells it as the deck does ('M.x1.M2'), not 'Mx1/M2' (reader: _flatten_r3 leaf)."""
    import sys
    sys.path[:0] = [str(ROOT / "src")]
    from n2s.eda import names as N
    from n2s.netlist import parse_top
    deck = ("* top\n*n2s:version 1\n*n2s:map inst M.x1.M2 x1/M2\n.model nch nmos\n"
            ".subckt top a b vss\nM.x1.M2 a b vss vss nch w=1u l=1u\nM3 b a vss vss nch w=1u l=1u\n.ends top\n.end\n")
    c = parse_top(deck, "t", profile="r3", title=False)
    by = {d.name: d for d in c.devices}
    assert by["x1/M2"].path == ("x1", "M2") and by["M3"].path == ("M3",)
    nm = N.build_map(c, "xschem")
    assert nm.inst["x1/M2"] == "M.x1.M2" and nm.inst["M3"] == "M3"


def test_check_craw_flattens_designer_hierarchy():
    import check_craw as K
    text = ("**.subckt top vdd vi vo gnd\n*.ipin vi\n*.opin vo\nXM5 vo vi gnd gnd nm w=3u\n"
            "x1 vdd vi vo gnd inv\n**.ends\n.subckt inv vdd vi vo gnd\n*.ipin vo\nXM5 vo vi vdd vdd pm w=800n\n"
            "XM7 vo vi n1 gnd nm w=400n\n.ends\n.end\n")
    P = K.parse(text)
    assert P["devices"]["XM5"]["model"] == "nm" and P["devices"]["x1/XM5"]["model"] == "pm"
    assert P["devices"]["x1/XM7"]["pins"] == ["vo", "vi", "x1/n1", "gnd"]
    assert P["ports"] == ["vdd", "vi", "vo", "gnd"] and P["dirs"] == {"vi": "in", "vo": "out"}
    assert K.designer_instance(P["devices"], "x1/M5") == "x1/XM5"
    assert K.craw_name({"x1/m5_": "x1/M5_"}, "M.x1.M5_") == "x1/M5_"
    d = K.parse("*n2s:map inst M.x1.M5_ x1/M5_\n.subckt top a\nM.x1.M5_ a a a a nm\n.ends top\n")
    assert list(d["devices"]) == ["x1/M5_"]


def test_ngspice_match_keeps_letter_of_flattened_names():
    import r6_ngspice_check as G

    class P:
        def __init__(self, n):
            self.name = n
    a = [P("m.x1.m5_"), P("m3")]
    b = [P("m.x1.m5_"), P("m3")]
    assert G.match_devices(a, b) == {"m.x1.m5_": "m.x1.m5_", "m3": "m3"}


def test_spice_ports_ignore_subcell_pin_comments():
    """xschem writes each sub-cell's definition, with its own *.ipin lines, after the top cell: those are not ports."""
    from n2s.datasets import spice_ports
    text = ("**.subckt top a b vss\n*.ipin a\n*.opin b\nM1 b a vss vss nch\nx1 b vss inv\n**.ends\n"
            ".subckt inv vin vout\n*.ipin vin\n*.opin vout\nM2 vout vin 0 0 nch\n.ends\n.end\n")
    assert [(p.name, p.direction) for p in spice_ports(text, top="top")] == [("a", "in"), ("b", "out"), ("vss", None)]


def test_defined_subckt_name_that_reads_like_an_expression():
    """xschem cell names such as 'ota-5t' are subcircuit names when the deck defines them; PDK body nets of
    flattened passives (n2s_b=<net>) are mapped through the instance's pins."""
    from n2s.netlist import parse_top
    deck = (".subckt top a b vss\nx1 a b vss res-13k\n.ends top\n"
            ".subckt res-13k rp rn bn\nR1 rp rn rmod r=1k n2s_b=bn\n.ends\n.model rmod r\n")
    c = parse_top(deck, "top", profile="r3", title=False)
    (d,) = c.devices
    assert d.name == "x1/R1" and d.path == ("x1", "R1") and dict(d.pins).get("p", list(d.pins.values())[0]) == "a"
    assert str(d.params_raw.get("n2s_b")) == "vss"


def test_check_craw_reads_bjt_lines():
    import check_craw as K
    P = K.parse(".subckt top a b c\nQ2 a b c pnpMPA a=2e-12 m=2\nXQ1 a b c pnpMPA a=2e-12\n.ends\n")
    assert P["devices"]["Q2"]["pins"] == ["a", "b", "c"] and P["devices"]["Q2"]["model"] == "pnpMPA"
    assert P["devices"]["XQ1"]["pins"] == ["a", "b", "c"] and P["devices"]["XQ1"]["model"] == "pnpMPA"


def test_ngspice_check_supports_bjts():
    """Round 7 (generality): Q-lines (and X-called BJT masters with an npn / pnp card) are BJT primitives with a
    generic Gummel-Poon model by polarity, so a bandgap is checked instead of reported UNSUPPORTED."""
    import r6_ngspice_check as G
    deck = (".model pnpMPA pnp\n.subckt top a b\nQ1 0 0 a pnpMPA a=2e-12 m=2\nR1 a b 1k\n.ends top\n")
    side = G.side_netlist(deck)
    assert not side["unsupported"]
    q = next(p for p in side["prims"] if p.kind == "bjt")
    assert q.pol == "pnp" and q.values["M"] == 2 and abs(q.values["AREA"] - 2.0) < 1e-9


def test_check_craw_binds_bjt_pins_by_position():
    import check_craw as K
    ren = {"dev": {"Q1": "Q1"}, "net": {"a": "a", "b": "b", "c": "c"}}
    sim = "**.subckt top a b c\nXQ1 a b c pnpMPA a=1\n**.ends\n"
    draw = ".subckt top a b c\nQ1 a b c pnpMPA a=1\n.ends\n"
    r = K.check_drawing(ren, sim, draw, draw)
    assert r.get("connectivity_ok") is not False and not any("body" in i for i in r.get("issues", []))


def test_draw_deadline_skips_routed_rungs(monkeypatch):
    """Round 7 (generality): past the search budget (ctx._draw_deadline) an attempt in progress skips its remaining
    routed rungs and draws the all-label fallback; without a deadline the whole ladder runs as before."""
    import types
    import n2s.realize as Rz
    import probe.m3.drawing as Dr
    calls = []

    class S:
        def __init__(self, lab):
            self.meta, self.lab = {}, lab

    def fake_realize(c, pl, st, label_nets=(), pitch=None, rail_labels=False, **kw):
        calls.append(pitch)
        return S(label_nets)
    monkeypatch.setattr(Rz, "realize", fake_realize)
    monkeypatch.setattr(Dr, "verify", lambda ctx, sch, gate: (len(sch.lab) > 1, "t"))   # only all-label verifies
    mk = lambda dl: types.SimpleNamespace(c=types.SimpleNamespace(nets=lambda: ["a", "b", "vdd"]), st=None,  # noqa: E731
                                          rm=types.SimpleNamespace(supply=["vdd"], ground=["gnd"]), _draw_deadline=dl)
    sch, rung, ok, _ = Dr.draw(mk(0.0), None, frozenset(), None)
    assert ok and rung == len(Dr.PITCH_LADDER) and len(calls) == 2 and sch.meta.get("deadline_skip")
    calls.clear()
    sch, rung, ok, _ = Dr.draw(mk(None), None, frozenset(), None)
    assert ok and rung == len(Dr.PITCH_LADDER) and len(calls) == len(Dr.PITCH_LADDER) + 1
    assert not sch.meta.get("deadline_skip")


def test_ngspice_check_supports_diodes():
    import r6_ngspice_check as G
    side = G.side_netlist(".model dio1 d\n.subckt top a b\nD1 a b dio1 area=2\nR1 a b 1k\n.ends top\n")
    assert not side["unsupported"]
    d = next(p for p in side["prims"] if p.kind == "dio")
    assert d.nodes == ["a", "b"] and d.values["AREA"] == 2


# ------------------------------------------------------------- round 7: fixes after the one-shot run (protocol §6)
def test_ds_swap_carries_per_terminal_params():
    """A MOS drawn with drain and source exchanged keeps each per-terminal parameter with its terminal."""
    from n2s.realize import swap_ds_attrs
    a = {"n2s_p_ad": "A1", "n2s_p_as": "A2", "n2s_p_PD": "P1", "n2s_p_PS": "P2", "n2s_v_nrd": "1", "n2s_p_w": "1u"}
    b = swap_ds_attrs(a)
    assert b == {"n2s_p_as": "A1", "n2s_p_ad": "A2", "n2s_p_PS": "P1", "n2s_p_PD": "P2", "n2s_v_nrs": "1",
                 "n2s_p_w": "1u"}


def test_unresolved_multiplicity_stays_unresolved():
    from n2s.netlist import parse_top
    from n2s.semantics import canon_params
    c = parse_top(".subckt top d g s b\nM1 d g s b pch w=W_P l=1u m=M_P\n.ends top\n.model pch pmos\n", "top",
                  profile="r3", title=False)
    (d,) = c.devices
    cp = canon_params(d)
    assert "m" in cp and cp["m"].value is None and cp["m"].text == "M_P"


def test_spice_ports_bus_lists_and_repeated_ports():
    from n2s.datasets import spice_ports
    t = "**.subckt cell top bot\n*.iopin vss\n*.ipin ctl[1],ctl[0]\n*.iopin bot\n*.iopin top\n**.ends\n"
    assert [p.name for p in spice_ports(t, top="cell")] == ["top", "bot", "vss", "ctl[1]", "ctl[0]"]
    t2 = "**.subckt th IREF out nCLK nCLK in\n**.ends\n"
    assert [p.name for p in spice_ports(t2, top="th")] == ["IREF", "out", "nCLK", "in"]


def test_ihp_rf_device_names():
    from n2s.pdk import rule_for
    assert rule_for("rfnmos", "sg13g2").prim == "nmos" and rule_for("rfcmim", "sg13g2").prim == "cap"
    assert rule_for("rfpmos", "sg13g2").prim == "pmos"


def test_name_bound_reads_continued_subckt_line():
    import r4_native_lvs as L
    from n2s.netlist import parse_top
    c = parse_top("*.iopin a\n*.iopin b\n.subckt top a b\nR1 a b 1k\n.ends top\n", "top", profile="r3", title=False)
    xs = ".subckt extracted a\n+ b\nR1 a b 1k\n.ends\n"
    r = L.name_bound(c, xs)
    assert not any("is not a pin" in i for i in r["issues"])


def test_check_craw_evaluates_subcell_expressions():
    import check_craw as K
    assert abs(K.evaluate("L_N/2", {"l_n": "20u"}) - 1e-5) < 1e-18 and K.evaluate("foo(1)", {}) is None
    P = K.parse("**.subckt top a b\nx1 a b inv L_N=20u\n**.ends\n.subckt inv a b L_N=1u\nXM1 a b b b nm l=L_N/2\n.ends\n")
    assert abs(float(P["devices"]["x1/XM1"]["params"]["l"]) - 1e-5) < 1e-18


def test_ngspice_check_pairs_per_terminal_params_by_terminal():
    """F7 (checker): a drawn MOS with drain and source exchanged carries ad / as with their terminals (F1); the static
    comparison pairs them by terminal through the net correspondence, and a genuine area change is still reported."""
    import r6_ngspice_check as G
    orig = (".model nm nmos\n.subckt top a b c\nM1 a c b 0 nm w=1u l=1u ad=X1 as=X2\n"
            "M2 a c 0 0 nm w=1u l=1u\nR1 b c 1k\n.ends top\n")
    drawn = (".model nm nmos\n.subckt top a b c\nM1 b c a 0 nm w=1u l=1u ad=X2 as=X1\n"
             "M2 a c 0 0 nm w=1u l=1u\nR1 b c 1k\n.ends top\n")
    wrong = drawn.replace("ad=X2 as=X1", "ad=X1 as=X2")
    A, B, W = (G.side_netlist(t) for t in (orig, drawn, wrong))
    mp = G.match_devices(A["prims"], B["prims"])
    nm = G.net_correspondence(A["prims"], B["prims"], mp, A["ports"], B["ports"])
    a1 = next(p for p in A["prims"] if p.name == "m1")
    b1 = next(p for p in B["prims"] if p.name == "m1")
    w1 = next(p for p in W["prims"] if p.name == "m1")
    assert G.ds_swap_of(a1, b1, nm) is True
    assert G.param_issues(a1, b1, True) == [] and G.param_issues(a1, b1, False)
    assert G.param_issues(a1, w1, True)                      # the drain area moved to the other net: reported
    a2 = next(p for p in A["prims"] if p.name == "m2")
    assert G.ds_swap_of(a2, next(p for p in B["prims"] if p.name == "m2"), nm) is False


def test_ngspice_check_simulates_sides_in_the_original_order():
    """F7 (checker): a drawn side is simulated with each MOS in its original orientation and the devices in the
    original's order, so equivalent netlists give the same ngspice deck (a multistable cell cannot flip state)."""
    import r6_ngspice_check as G
    orig = ".model nm nmos\n.subckt top a b c\nM1 a c b 0 nm w=1u l=1u ad=X1 as=X2\nR1 b c 1k\nR2 a c 2k\n.ends top\n"
    drawn = ".model nm nmos\n.subckt top a b c\nR2 a c 2k\nR1 b c 1k\nM1 b c a 0 nm w=1u l=1u ad=X2 as=X1\n.ends top\n"
    A, B = G.side_netlist(orig), G.side_netlist(drawn)
    v = G.sim_view(B["prims"], A["prims"], A["ports"], B["ports"])
    assert [p.name for p in v] == [p.name for p in A["prims"]]
    m1 = next(p for p in v if p.name == "m1")
    assert m1.nodes == next(p for p in A["prims"] if p.name == "m1").nodes and m1.raw["ad"] == "X1"
    assert next(p for p in B["prims"] if p.name == "m1").nodes[0] == "b"    # the side itself is not changed


def test_text_width_uses_arial_widths_never_narrower():
    """Round 7 (NSX visual review): capitals are wider than the 0.6 em estimate; a wire through 'M7_DUMMY' passed G5."""
    from n2s.display import CHAR_W, text_width_em
    assert text_width_em("M7_DUMMY") > 8 * CHAR_W + 0.5
    assert text_width_em("ill") == 3 * CHAR_W            # narrow text keeps the pre-registered estimate


def test_floating_port_glyph_detected():
    from n2s.metrics import floating_port_glyphs
    from n2s.netlist import parse_top
    from n2s.schematic import Inst, Schematic, Wire
    from n2s.symbols import LIB
    c = parse_top(".subckt top a b\nR1 a b 1k\n.ends top\n", "top", profile="r3", title=False)
    sch = Schematic(name="t")
    r = Inst(id="dev_R1", sym=LIB["res_v"], x=100, y=100, role="device", dev="R1", pin_map={"p": "p", "n": "n"})
    sch.add(r)
    port = LIB.get("port_in") or LIB.get("port")
    if port is None:
        pytest.skip("no port symbol in LIB")
    sch.add(Inst(id="port_a", sym=port, x=0, y=0, role="port", net="a", label="a"))
    assert floating_port_glyphs(sch, c) == ["port_a"]
    px, py = sch.insts["port_a"].pin_xy(next(iter(port.pins)))
    sch.wires.append(Wire(net="a", pts=[(px, py), (px, r.pin_xy("p")[1]), r.pin_xy("p")]))
    assert floating_port_glyphs(sch, c) == []


def test_spice_ports_bus_on_the_commented_subckt_line():
    """F3b: xschem writes a bus pin comma-joined on its `**.subckt` line too (vbiasSF); one port per bit, in order."""
    from n2s.datasets import spice_ports
    t = ("**.subckt vbiasSF VPWR VGND bias[2],bias[1],bias[0] Vbias\n*.iopin VPWR\n*.iopin VGND\n"
         "*.ipin bias[2],bias[1],bias[0]\n*.opin Vbias\nXM1 net1 bias[2] VPWR VPWR pfet L=1 W=0.5\n**.ends\n")
    assert [p.name for p in spice_ports(t, top="vbiasSF")] == ["VPWR", "VGND", "bias[2]", "bias[1]", "bias[0]", "Vbias"]


def test_netgen_original_deck_uses_the_xschem_pin_spelling():
    """F8 (checker): Netgen compares pins by name; the original deck's bus-bit ports take xschem's spelling of the
    drawn cell's pins (ctl[0] -> ctl_0_), comments untouched, a spelling already used in the deck left alone."""
    import r4_native_lvs as L
    deck = "* ctl[0] note\n.subckt top a ctl[0] ctl[1]\nR1 a ctl[0] 1k\nR2 a ctl[1] 1k w=ctl[1]\n.ends top\n"
    out = L.xschem_spelled_ports(deck, ["a", "ctl[0]", "ctl[1]"])
    assert ".subckt top a ctl_0_ ctl_1_" in out and "R1 a ctl_0_ 1k" in out and "w=ctl[1]" in out
    assert out.startswith("* ctl[0] note")
    assert L.xschem_spelled_ports("R1 a ctl_0_ 1k\nR2 a ctl[0] 1k\n", ["ctl[0]"]).count("ctl[0]") == 1


def test_g5_sees_a_wire_through_wide_capitals():
    """V4: a wire 5 px left of where the 0.6 em estimate ends 'M7_DUMMY' (left aligned at x=100, 12 px font: estimate
    57.6 px, Arial 69.4 px) crosses the drawn text; G5 reports it, the G3 text box stays as pre-registered."""
    import n2s.display as V
    cell = V.TextCell("dev_M7", role="device", lines=["M7_DUMMY"], style="align=left;fontSize=12;",
                      geom=(100, 100, 120, 20))
    x = 100 + 2 + 57.6 + 5
    sc = V.Scene(texts=[cell], wires=[[(x, 80), (x, 140)]])
    (lc,) = V.check_lines(sc)["dev_M7"]
    assert any(r.startswith("G5") for r in lc.reasons)
    b = V.text_box(cell)
    assert abs((b[2] - b[0]) - 8 * V.CHAR_W * 12) < 1e-9


# ------------------------------------------------- round 7: layout causes of the NSX diagnosis (before freeze 2)
def test_transmission_gate_and_channel_free_mos_are_no_inverter_halves():
    """Cause 2: a TG's nmos / pmos and a drain = source MOS never form a CMOS inverter column; a real inverter does."""
    from n2s.netlist import parse_top
    from probe.m3.place import no_inverter_half
    c = parse_top(".subckt top a b ctl ctlb vdd vss out\nMN a ctl b vss nch\nMP a ctlb b vdd pch\n"
                  "MD b ctl b vss nch\nMI1 out a vdd vdd pch\nMI2 out a vss vss nch\n.ends top\n"
                  ".model nch nmos\n.model pch pmos\n", "top", profile="r3", title=False)
    assert no_inverter_half(c.devices, {"vdd", "vss"}) == {"MN", "MP", "MD"}


def test_channel_free_mos_is_no_diff_seed():
    """Cause 2: a MOS with drain = source on a non-rail net is never half of a differential seed."""
    from types import SimpleNamespace
    from n2s.netlist import parse_top
    from probe.m3._vendor import proto_I6 as P
    deck = (".subckt top x y in z vss\nM1 x in tail vss nch\nM2 y z tail vss nch\nM3 tail y tail vss nch\n"
            "I1 tail vss 1u\n.ends top\n.model nch nmos\n")
    c = parse_top(deck, "top", profile="r3", title=False)
    rails = SimpleNamespace(supply=set(), ground={"vss"})
    seeds, _, _ = P.seeds_and_trees(c, rails, [], {d.name: 0 for d in c.devices}, {}, extend=False)
    assert ("M1", "M2") in seeds and not any("M3" in k for k in seeds)


def test_lc_tank_port_is_a_topology_supply():
    """Cause 1: a capacitor of a tank (its other end is an inductor load's other end) counts as a supply load."""
    from n2s.intent import topology_supplies
    from n2s.netlist import parse_top
    deck = (".subckt top VDC outp outn inp inn vss\nL1 VDC outp 1n\nC1 VDC outp 1p\nL2 VDC outn 1n\nC2 VDC outn 1p\n"
            "M1 outp inp t vss nch\nM2 outn inn t vss nch\nI1 t vss 1m\n.ends top\n.model nch nmos\n")
    assert topology_supplies(parse_top(deck, "top", profile="r3", title=False)) == ["VDC"]
