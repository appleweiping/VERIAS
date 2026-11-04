"""Property mutants must change the fields consumed by actual exporters."""
import copy
from decimal import Decimal
import hashlib
import random

import pytest

from n2s.netlist import parse_netlist, parse_top
from n2s.semantics import Canon, effective_params
import mutation_verify as mutations
from oracles import netgen_lvs as native_lvs


class WidthChoice:
    def choice(self, candidates):
        return next(candidate for candidate in candidates if candidate[1] == "w")


def test_l6_changes_actual_export_and_preserves_the_stale_mutant_control(tmp_path):
    source = parse_netlist("M1 out in 0 0 nmos w=2u l=1u\n", name="top")
    stale = copy.deepcopy(source)
    stale.devices[0].params["w"] = "4e-06"
    mutant, note = mutations.netlist_mutant(source, "L6", WidthChoice())
    assert note == "property M1.w"
    before = native_lvs.write_lvs_spice(source, "top")
    stale_export = native_lvs.write_lvs_spice(stale, "top")
    after = native_lvs.write_lvs_spice(mutant, "top")
    assert stale_export == before  # the original bug really left the deck unchanged
    assert after != before and "w=4e-06" in after
    assert mutant.devices[0].params_raw["w"] == "4e-06"
    assert source.devices[0].params_raw["w"] == "2u"
    for label, text in (("source", before), ("stale", stale_export), ("mutant", after)):
        (tmp_path / f"{label}.sp").write_text(text)
        (tmp_path / f"{label}.sha256").write_text(hashlib.sha256(text.encode()).hexdigest())
    if native_lvs.available():
        assert native_lvs.lvs_circuits(source, stale)["verdict"] == "MATCH"
        assert native_lvs.lvs_circuits(source, mutant)["verdict"] == "MATCH_PROPERTY_ERRORS"


def test_l6_replaces_bound_expression_without_stale_canonical_or_scope_cache():
    source = parse_top(""".subckt child d g s b params: ww=2u
M1 d g s b nmos w={ww} l=1u
.ends child
X1 out in 0 0 child ww=3u
""", "top", profile="r3", title=False)
    original = source.devices[0]
    assert original.params["w"].value == Decimal("3e-6")
    assert "w" in original.specialized_params
    mutant, _ = mutations.netlist_mutant(source, "L6", WidthChoice())
    device = mutant.devices[0]
    assert isinstance(device.params["w"], Canon)
    assert device.params["w"].value == Decimal("6e-6")
    assert Decimal(effective_params(device)["w"]) == Decimal("6e-6")
    assert "w" not in device.__dict__.get("_pvalues", {})
    assert "w" not in device.param_scope and "w" not in device.specialized_params
    assert original.params_raw["w"] == "{ww}"  # reference provenance remains untouched
    assert "w=0.000006" in native_lvs.write_lvs_spice(mutant, "top")


@pytest.mark.parametrize("typed", [False, True])
def test_parallel_split_and_unit_spelling_update_raw_and_typed_fields_together(typed):
    source = parse_netlist("M1 out in 0 0 nmos w=2u l=1u m=2\nR1 out 0 1k\n",
                           "top", profile="r3" if typed else None)
    parallel, _ = mutations.netlist_mutant(source, "H2", random.Random(0))
    for device in parallel.devices:
        if device.kind == "nmos":
            assert str(device.params["m"]) == device.params_raw["m"] == "1"
            assert device.mult == Decimal(1)
            assert isinstance(device.params["m"], Canon) is typed
    spelling, _ = mutations.netlist_mutant(source, "H5", random.Random(0))
    resistor = next(d for d in spelling.devices if d.kind == "res")
    assert str(resistor.params["value"]) == resistor.params_raw["value"] == "1.000000e+03"
