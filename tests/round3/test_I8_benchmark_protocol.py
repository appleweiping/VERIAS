"""I8 -- benchmark protocol: the generalization arms must actually remove the information they claim to remove,
and a locked new-source test set must exist.

Each test asserts the CORRECT behaviour and therefore FAILS on the round-2 code (HEAD 6ca9248).
Run (server):
  cd /media/lenovo/data2/netlist2schematic/r3/I8 && PYTHONPATH=/media/lenovo/data2/netlist2schematic/dev/src:\
/media/lenovo/data2/netlist2schematic/dev/scripts /media/lenovo/data2/anaconda3/envs/n2s/bin/python -m pytest -q test_I8_benchmark_protocol.py
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

DEV = Path(os.environ.get("N2S_DEV", "/media/lenovo/data2/netlist2schematic/dev"))
for p in (DEV / "src", DEV / "scripts", Path(__file__).resolve().parents[2] / "src", Path(__file__).resolve().parents[2] / "scripts"):
    if p.exists() and str(p) not in sys.path:
        sys.path.insert(0, str(p))

from n2s import datasets as D  # noqa: E402
from n2s.netlist import parse_netlist  # noqa: E402

HAVE_AG = D.AG_PATH.exists()

OTA = """* 5T OTA with role-bearing instance names (common in hand-written and PDK netlists)
Minp  x    vinp tail 0 nmos
Minn  vout vinn tail 0 nmos
Mload1 x   x    vdd vdd pmos
Mload2 vout x   vdd vdd pmos
Mtail tail vbn  0   0 nmos
.end"""


def _item():
    return {"id": "hm_ota", "circuit": parse_netlist(OTA, "hm_ota"),
            "caption": "Five-transistor OTA: Minp/Minn form the differential pair, Mtail is the tail current source.",
            "source": "handmade"}


def test_anonymized_variant_drops_the_description():
    """The 'no names' arm is meant to test generalization to raw netlists. datasets.anonymize() keeps the
    caption ('Captions are kept', datasets.py:149/162), so the LLM still reads the circuit's function."""
    a = D.anonymize(_item(), seed=0)
    assert a.get("caption") in (None, ""), f"anonymized item still carries the description: {a['caption']!r}"


def test_anonymized_variant_renames_role_bearing_device_names():
    """anonymize() renames nets but copies d.name verbatim (datasets.py:159), so instance names such as
    Mtail / Minp keep the roles that net renaming was supposed to hide."""
    a = D.anonymize(_item(), seed=0)
    orig = {d.name for d in _item()["circuit"].devices}
    kept = sorted(orig & {d.name for d in a["circuit"].devices})
    assert not kept, f"device names survive anonymization: {kept}"


@pytest.mark.skipif(not HAVE_AG, reason="AnalogGenie data not present (run on the server)")
def test_heldout_anonymized_arm_is_a_raw_netlist_condition():
    """The AG-test anonymized arm used in the paper (run_bench.load_set('anon_test')) must contain raw netlists:
    no description. Today all 45 items keep their AnalogGenie caption."""
    from run_bench import load_set
    items = load_set("anon_test", 30, 1)
    with_cap = [it["id"] for it in items if it.get("caption")]
    assert not with_cap, f"{len(with_cap)}/{len(items)} anonymized held-out items still carry a description"


def test_locked_new_source_test_set_is_available_and_hash_frozen():
    """A test set from sources never used in development, frozen (sha256 manifest + freeze date) BEFORE the
    final method is run. run_bench.load_set knows only AnalogGenie, ALIGN, LTspice and their variants."""
    from run_bench import load_set
    try:
        items = load_set("newsrc_locked", 0, 0)
    except ValueError as e:
        pytest.fail(f"no locked new-source test set: load_set raised {e!r}")
    assert items, "locked set is empty"
    for it in items:
        prov = it.get("provenance") or {}
        for k in ("repo", "commit", "path", "license", "sha256", "frozen_at"):
            assert prov.get(k), f"{it['id']}: provenance field {k!r} missing"
        assert it["source"] not in ("AnalogGenie", "ALIGN", "Circuits-LTSpice", "handmade")
