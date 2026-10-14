"""I4 (final design) -- name-anchored read-back scoring that separates error TYPES (review must-fix 8).

Contract:  n2s.evals.score_readback(c, rc, drawing=None) -> dict with
  exact_iso        name-agnostic isomorphism (the legacy vrt_exact, kept as a column)
  exact_named      every original net is read with exactly the right (device, pin-class) members AND every named port
                   net carries its name -- after tolerant device-name matching
  error_class      None | 'name_typo_only' | 'port_binding' | 'device_identity' | 'net_membership'
  name_typos       number of reader device names matched only by tolerant matching (same kind, edit distance <= 1, or a
                   hierarchy prefix such as xi0_mn0 -> mn0, unique)
  nets             per-net records: net, correct, name_ok, style (wire|label|tag|rail when `drawing` is given)
OCR-level name slips (ALIGN al_inverter_current_starved: mmn1 read as mnn1) are not comprehension errors; an M1/M2 role
swap (al_telescopic_ota, opus) and a vinp/vinn swap are. Fails today (score_readback missing).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path


def _repo():
    here = Path(__file__).resolve()
    for p in (here.parents[2], Path(os.environ.get("N2S_REPO", "/media/lenovo/data2/netlist2schematic/dev"))):
        if (p / "src" / "n2s").exists():
            return p
    raise RuntimeError("cannot locate the repository (set N2S_REPO)")


REPO = _repo()
sys.path.insert(0, str(REPO / "src"))
import n2s.evals as E  # noqa: E402
from n2s.netlist import parse_netlist  # noqa: E402

AMP = """* two-stage amplifier
MMN1 x vinp tail 0 NMOS
MMN2 o1 vinn tail 0 NMOS
M3 x x vdd vdd PMOS
M4 o1 x vdd vdd PMOS
M5 tail vb 0 0 NMOS
M6 out o1 vdd vdd PMOS
M7 out vb 0 0 NMOS
.end
"""
TYPO = AMP.replace("MMN1 ", "MNN1 ").replace("MMN2 ", "MNN2 ")
PORTS = AMP.replace("vinp", "@@").replace("vinn", "vinp").replace("@@", "vinn")
IDENT = AMP.replace("MMN1 ", "@@ ").replace("MMN2 ", "MMN1 ").replace("@@ ", "MMN2 ")
BROKEN = AMP.replace("M7 out vb 0 0", "M7 out o1 0 0")


def _score(text):
    return E.score_readback(parse_netlist(AMP, name="amp"), parse_netlist(text, name="read"))


def test_exact_reading():
    r = _score(AMP)
    assert r["exact_iso"] and r["exact_named"] and r["error_class"] is None and r["name_typos"] == 0


def test_ocr_name_typos_are_tolerated_and_counted():
    r = _score(TYPO)
    assert r["exact_named"] is True and r["error_class"] == "name_typo_only" and r["name_typos"] == 2


def test_port_binding_and_identity_errors_are_not_exact():
    rp, ri = _score(PORTS), _score(IDENT)
    assert rp["exact_iso"] and not rp["exact_named"] and rp["error_class"] == "port_binding"
    assert ri["exact_iso"] and not ri["exact_named"] and ri["error_class"] == "device_identity"


def test_membership_errors():
    r = _score(BROKEN)
    assert not r["exact_iso"] and r["error_class"] == "net_membership"
    bad = {n["net"] for n in r["nets"] if not n["correct"]}
    assert "vb" in bad and "o1" in bad
