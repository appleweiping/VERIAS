"""WP-I (group DATA) -- PDK registry and converter, NSX-dev loader, lock guards (I8 §4.2-4.3; METHOD_V3 §4.4, §6.1;
ROUND3_DECISIONS §3.1). PDK symbol checks and NSX data run on pw-server and skip elsewhere.
    PYTHONHASHSEED=0 python -m pytest -q tests/round3/test_DATA_pdk_nsx.py
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
if str(REPO / "src") not in sys.path:
    sys.path.insert(0, str(REPO / "src"))

from n2s import datasets as D  # noqa: E402
from n2s import pdk as P  # noqa: E402
from n2s.netlist import parse_netlist  # noqa: E402

PDK_ROOT = Path("/media/lenovo/data2/netlist2schematic/pdk")


@pytest.mark.parametrize("model,kind,pins", [
    ("sky130_fd_pr__nfet_01v8", "nmos", ("d", "g", "s", "b")),
    ("sky130_fd_pr__pfet_01v8_lvt", "pmos", ("d", "g", "s", "b")),
    ("sky130_fd_pr__nfet_g5v0d10v5", "nmos", ("d", "g", "s", "b")),
    ("sky130_fd_pr__res_xhigh_po_0p35", "res", ("p", "n", "b")),
    ("sky130_fd_pr__res_generic_po", "res", ("p", "n", "b")),
    ("sky130_fd_pr__cap_mim_m3_1", "cap", ("p", "n")),
    ("sky130_fd_pr__pnp_05v5_W3p40L3p40", "pnp", ("c", "b", "e")),
    ("sky130_fd_pr__npn_05v5_W1p00L1p00", "npn", ("c", "b", "e", "s")),
    ("sky130_fd_pr__diode_pw2nd_05v5", "diode", ("a", "k")),
    ("sg13_lv_nmos", "nmos", ("d", "g", "s", "b")),
    ("sg13_hv_pmos", "pmos", ("d", "g", "s", "b")),
    ("rppd", "res", ("p", "n", "b")),
    ("cap_cmim", "cap", ("p", "n")),
    ("npn13G2", "npn", ("c", "b", "e", "s")),
    ("npn13G2_5t", "npn", ("c", "b", "e", "s", "t")),
    ("pnpMPA", "pnp", ("c", "b", "e")),
])
def test_lookup_rules(model, kind, pins):
    assert P.lookup(model) == (kind, pins)


def test_lookup_rejects_non_primitives_and_detects_the_pdk():
    assert P.lookup("ota_5t") is None and P.lookup("") is None
    assert P.detect_pdk(["sky130_fd_pr__nfet_01v8", "ota"]) == "sky130"
    assert P.detect_pdk(["sg13_lv_nmos", "rhigh"]) == "sg13g2"
    assert P.detect_pdk(["nmos", "pmos"]) is None


def test_converter_rewrites_x_called_primitives_and_never_drops_silently():
    text = ("** sch_path: /x/c.sch\n**.subckt c a b\n"
            "XM1[3] d[3] g s vss sky130_fd_pr__nfet_01v8 L=0.15 W=1 nf=1 ad='int((nf+1)/2) * W/nf * 0.29' m=1\n"
            "XR1 a b vss sky130_fd_pr__res_xhigh_po_0p35 L=3.5 mult=1 m=1\n"
            "XQ1 c b e sub! npn13G2 Nx=1\nx2 a b ota\n.control\nop\n.endc\n**.ends\n.end\n")
    out, rep = P.to_primitive_spice(text)
    c = parse_netlist(out, "c")
    kinds = {d.name: d.kind for d in c.devices}
    assert kinds == {"M1[3]": "nmos", "R1": "res", "Q1": "npn", "x2": "subckt"}
    m = next(d for d in c.devices if d.name == "M1[3]")
    assert tuple(m.pins.values()) == ("d[3]", "g", "s", "vss") and m.params["ad"] == "'int((nf+1)/2)*W/nf*0.29'"
    assert rep["extra_pins"] == {"R1": {"b": "vss"}, "Q1": {"s": "sub!"}}
    assert rep["control_blocks"] == 1 and rep["kept_x"] == ["x2"] and rep["ok"]
    assert out.splitlines()[0].startswith("** sch_path")             # the first line is still the first line
    assert rep["name_map"] == {"M1[3]": "M1[3]", "R1": "R1", "Q1": "Q1"}


def test_converter_flags_unknown_pdk_models_and_bad_pin_counts():
    _, rep = P.to_primitive_spice("XM1 a b c sky130_fd_pr__mystery_device W=1\n")
    assert not rep["ok"] and rep["unknown_models"] == ["sky130_fd_pr__mystery_device"]
    _, rep = P.to_primitive_spice("XM1 a b sky130_fd_pr__nfet_01v8 W=1\n")
    assert not rep["ok"] and rep["pin_count_errors"]


def test_convert_devices_types_x_called_primitives_in_a_parsed_circuit():
    # This converter is the legacy untyped-X path. The default front end
    # already registers these primitives and retains all physical terminals.
    c = parse_netlist("XQ1 c b e sub! npn13G2\nXR1 a b vss rppd\n.end", "x", profile="r2")
    assert {d.kind for d in c.devices} == {"subckt"}
    assert P.convert_devices(c) == 2
    q = next(d for d in c.devices if d.name == "XQ1")
    assert q.kind == "npn" and q.pins == {"c": "c", "b": "b", "e": "e"} and q.params["n2s_s"] == "sub!"
    r = c.device("XR1")
    assert r.kind == "res" and r.pins == {"p": "a", "n": "b"} and r.params["n2s_b"] == "vss"


def test_registered_r3_primitives_keep_physical_extra_terminals_without_legacy_conversion():
    c = parse_netlist("XQ1 c b e sub! npn13G2\nXR1 a b vss rppd\n.end", "x", profile="r3")
    before = {d.name: (d.kind, dict(d.pins), str(d.model), dict(d.params_raw)) for d in c.devices}
    assert P.convert_devices(c) == 0
    assert {d.name: (d.kind, dict(d.pins), str(d.model), dict(d.params_raw)) for d in c.devices} == before
    assert c.device("XQ1").pins == {"c": "c", "b": "b", "e": "e", "s": "sub!"}
    assert c.device("XR1").pins == {"p": "a", "n": "b", "b": "vss"}
    assert all(not any(k.startswith("n2s_") for k in d.params) for d in c.devices)


def _sym_pins(path: Path):
    from n2s.eda.xschem_read import parse_xschem
    from n2s.wpi.xschem_read import SymDef
    sd = SymDef(path.name, str(path), parse_xschem(path.read_text()))
    return sd.pin_order + (["@body"] if sd.body else [])


@pytest.mark.skipif(not PDK_ROOT.exists(), reason="pinned PDK libraries only on pw-server")
def test_rule_pin_orders_match_the_pinned_pdk_symbols():
    """Each rule's terminal count equals the pinned symbol's @pinlist (+ @body) and the MOS/BJT terminals map by
    name (D G S B, C B E S, collector base emitter)."""
    libs = {"sky130": PDK_ROOT / "sky130A/libs.tech/xschem/sky130_fd_pr",
            "sg13g2": PDK_ROOT / "ihp-sg13g2/libs.tech/xschem/sg13g2_pr"}
    checked = 0
    for pdk, rules in P.PDK_MAPS.items():
        for r in rules:
            for sym in [s.strip().split(" ")[0] for s in r.symbol.split(",") if s.strip()]:
                p = libs.get(pdk, Path("/nonexistent")) / sym
                if not p.exists():
                    continue
                order = _sym_pins(p)
                assert (r.min_pins or len(r.pins)) <= len(order) <= len(r.pins), (pdk, sym, order, r.pins)
                if r.prim in ("nmos", "pmos", "npn", "pnp"):
                    assert [o[0].lower() for o in order] == [x[0] for x in r.pins[:len(order)]], (sym, order)
                checked += 1
    assert checked >= 15


def test_p0_split_rule():
    import hashlib
    for cid in ("c_5b60e850a224", "c_010b113f8045", "x"):
        want = "T" if int(hashlib.sha256(("m3-split|" + cid).encode()).hexdigest()[:8], 16) % 3 == 0 else "C"
        assert D.p0_split(cid) == want


def test_nsx_locked_refuses_before_the_draw(tmp_path):
    with pytest.raises(ValueError, match="drawn only after the freezes"):
        D.nsx_locked(str(tmp_path / "manifest.json"))
    fake = tmp_path / "manifest.json"
    fake.write_text(json.dumps({"candidates_sha256": "0" * 64, "sample": []}))
    with pytest.raises(ValueError):
        D.nsx_locked(str(fake))


HAVE_NSX = (D.NSX_DIR / "netlists" / "sim").exists()


@pytest.mark.skipif(not HAVE_NSX, reason="NSX-dev netlists only on pw-server")
def test_nsx_dev_opens_only_p0_cells_and_ingests_through_the_converter():
    pool = {c["id"] for c in json.loads((D.NSX_LOCK_DIR / "nsx_dev_pool.json").read_text())["cells"]}
    items, rej = D.nsx_dev(pools=("P0",), with_rejects=True, opaque=True)
    assert {it["id"] for it in items} | {r["id"] for r in rej} <= pool
    assert all(it["pool"] == "P0" and re.fullmatch(r"nsd\d{3}", it["circuit"].name) for it in items)
    ok = [it for it in items if it["ingest_ok"]]
    assert len(ok) >= 0.8 * len(items)                     # METHOD_V3 §6.1 converter gate (>= 80% green)
    assert {it["split"] for it in items} == {"T", "C"}


@pytest.mark.skipif(not HAVE_NSX, reason="NSX-dev drawings only on pw-server")
def test_nsx_dev_reference_acceptance_on_a_p0_cell():
    items = D.nsx_dev(pools=("P0",), opaque=False)
    it = next(i for i in items if i["id"] == "c_5b60e850a224")       # IHP AnalogAcademy two-stage OTA
    rec = D.nsx_reference(it)
    assert rec["accepted"] and it["ref_schematic"] is not None
    assert rec["mirror_pairs"] == [["M1", "M2"], ["M3", "M4"], ["M5", "M6"]]
    names = {d.name for d in it["circuit"].devices}
    assert {i.dev for i in it["ref_schematic"].insts.values() if i.role == "device"} == names


def test_nsx_tools_dev_split_selftest():
    p = subprocess.run([sys.executable, str(REPO / "scripts" / "nsx_tools" / "dev_split.py"), "--selftest"],
                       capture_output=True, text=True, timeout=120)
    assert p.returncode == 0 and "selftest ok" in p.stdout, p.stdout + p.stderr
