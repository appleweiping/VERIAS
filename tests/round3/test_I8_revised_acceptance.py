"""I8 (final design, after review) -- acceptance tests added by the revised design.

They replace the outcome-targeting test
  test_I8_eval_noncircular.py::test_convention_score_does_not_rank_rules_above_the_human_reference
(which asserted a particular score ordering on one circuit and would invite tuning the metric to it) with a
PROVENANCE test, and they pin the properties the reviewer required of the new evaluation conditions:

  1. evaluation against a supplied ground truth must not call any generator component (recognize, classify_port,
     upper_lower) -- the convention score's circularity is a provenance property, not an outcome;
  2. the LLM label gate must be name-independent (agent.validate_intent today admits a net only if
     classify_port(name) is not None, so renaming nets to n<k> silently switches the LLM channel off);
  3. the anonymized condition must keep typed rails, drop the description and rename devices
     (datasets.anonymize today renames vdd to n<k>, keeps the caption and every device name);
  4. placement + routing must not depend on the order of device lines (the input order of a designer's netlist
     follows the designer's drawing, so an order-dependent placer inherits agreement with the human drawing);
  5. the order-agreement metric must be chance-corrected (Kendall tau-b per axis; content-free layouts -> ~0).

Every test asserts the CORRECT behaviour and therefore FAILS on the round-2 code (HEAD 6ca9248).
Run (server):
  cd /media/lenovo/data2/netlist2schematic/r3/I8/final && PYTHONPATH=/media/lenovo/data2/netlist2schematic/dev/src:\
/media/lenovo/data2/netlist2schematic/dev/scripts /media/lenovo/data2/anaconda3/envs/n2s/bin/python -m pytest -q test_I8_revised_acceptance.py
"""
from __future__ import annotations

import os
import random
import sys
from pathlib import Path

import pytest

DEV = Path(os.environ.get("N2S_DEV", "/media/lenovo/data2/netlist2schematic/dev"))
for p in (DEV / "src", DEV / "scripts", Path(__file__).resolve().parents[2] / "src", Path(__file__).resolve().parents[2] / "scripts"):
    if p.exists() and str(p) not in sys.path:
        sys.path.insert(0, str(p))

from n2s import datasets as D  # noqa: E402
from n2s.netlist import Circuit, Device, is_ground, is_supply, parse_netlist  # noqa: E402

OTA = """* 5T OTA with role-bearing names, a named bias line and a named internal node
Minp  x    vinp tail 0 nmos
Minn  vout vinn tail 0 nmos
Mload1 x   x    vdd vdd pmos
Mload2 vout x   vdd vdd pmos
Mtail tail vbn  0   0 nmos
Mb    vbn  vbn  0   0 nmos
Ib    vdd  vbn  10u
.end"""

# diode bridge with RC load: its rules layout changes when the device lines are permuted (observed on HEAD 6ca9248:
# shuffle seeds 1,2,4,5 change the layout, seeds 2,3 change the crossing count 0 -> 1)
BRIDGE = """* diode bridge rectifier with RC load
V1 ac1 ac2 10
D1 ac1 p dmod
D2 ac2 p dmod
D3 n ac1 dmod
D4 n ac2 dmod
R1 p n 1k
C1 p n 10u
.end"""


def _layout(c):
    from n2s.agent import realize_intent
    from n2s.metrics import _center, _dev_insts
    from n2s.recognize import recognize
    sch, ev = realize_intent(c, recognize(c), {}, seed=0)
    cen = {k: _center(v) for k, v in _dev_insts(sch).items()}
    mx = min(x for x, _ in cen.values())
    my = min(y for _, y in cen.values())
    return {k: (round(x - mx, 1), round(y - my, 1)) for k, (x, y) in cen.items()}, ev["crossings"]


# ------------------------------------------------------------------------------------------- 1 provenance
def test_evaluate_with_ground_truth_does_not_call_generator_components(monkeypatch):
    """With an annotated ground truth (gt_ports, gt_structures), evaluation must not consult the generator's own
    recognizer or name classifier. Today evaluate() has no gt parameter and always calls recognize() (pipeline.py:30)
    and classify_port() (pipeline.py:43); conventions() calls recognize() (metrics.py:194)."""
    import n2s.metrics as M
    import n2s.pipeline as PL
    import n2s.recognize as RC
    from n2s.agent import realize_intent
    c = parse_netlist(OTA, "ota")
    sch, _ = realize_intent(c, RC.recognize(c), {}, seed=0)
    gt = {"ports": {"vinp": "in", "vinn": "in", "vout": "out", "vbn": "bias"},
          "structures": {"mirror_pairs": [["Mload1", "Mload2"]], "diff_pairs": [["Minp", "Minn"]]}}

    def boom(*a, **k):
        raise AssertionError("generator component called during ground-truth evaluation")
    for mod in (M, PL, RC):
        for name in ("recognize", "classify_port", "upper_lower"):
            if hasattr(mod, name):
                monkeypatch.setattr(mod, name, boom)
    try:
        ev = PL.evaluate(c, sch, gt=gt)
    except TypeError as e:
        pytest.fail(f"evaluate() cannot take an independent ground truth: {e}")
    assert "convention_score" not in ev or "convention_score_internal" in ev


# ------------------------------------------------------------------------------------------- 2 label gate
def test_llm_label_gate_is_name_independent():
    """The set of nets the LLM may draw as labels must not change when nets are bijectively renamed to n<k>.
    Today agent.validate_intent (agent.py:140-142) admits a net only if classify_port(name) is not None, so
    'vbn','x','tail' are admissible but their renamed copies 'n1','n2','n3' are not (E3_anon: 0/45 label sets)."""
    # METHOD_V3 removes LLM label proposals; current label search uses
    # the explicit structural g_free space, not legacy validate_intent.
    from probe.m3.labels import label_space
    c = parse_netlist(OTA, "ota")
    sig = sorted(n for n in c.nets() if not (is_ground(n) or is_supply(n)))
    ren = {n: f"n{k + 1}" for k, n in enumerate(sig)}
    devs = [Device(d.name, d.kind, {r: ren.get(x, x) for r, x in d.pins.items()}, d.model, dict(d.params)) for d in c.devices]
    c2 = Circuit(name="ota_ren", devices=devs)
    a1 = set(label_space(c, "g_free"))
    a2 = set(label_space(c2, "g_free"))
    assert {ren[n] for n in a1} == a2, f"admissible before renaming {sorted(a1)}, after renaming {sorted(a2)}"


# ------------------------------------------------------------------------------------------- 3 anonymized condition
def test_anonymized_condition_keeps_typed_rails_drops_description_and_identity():
    """C-anon = what a raw netlist has, minus names. Rails stay typed (no real netlist hides its supplies), the caption
    is removed, device instance names are replaced, and a device rename map is kept for scoring.
    Today datasets.anonymize renames vdd -> n<k> (datasets.py:153-155), keeps the caption (162) and every d.name (159)."""
    item = {"id": "ota", "circuit": parse_netlist(OTA, "ota"), "caption": "5T OTA", "source": "handmade"}
    a = D.anonymize(item, seed=0)
    c2 = a["circuit"]
    assert any(is_supply(n) for n in c2.nets()), f"supply rail lost: nets {sorted(c2.nets())}"
    assert a.get("caption") in (None, ""), "description kept"
    assert not ({d.name for d in item["circuit"].devices} & {d.name for d in c2.devices}), "device names kept"
    assert a.get("dev_rename"), "no device rename map for scoring"


# ------------------------------------------------------------------------------------------- 4 order invariance
@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5])
def test_layout_does_not_depend_on_device_line_order(seed):
    """Permuting the device lines must give the same drawing (up to translation). Observed on LTspice: 31/54 layouts
    change and mean Kendall tau vs the human drawing drops 0.420 -> 0.275 (r3/I8/final/I8f_order.out), i.e. part of
    the agreement with the designer comes from the netlist order, not from the method."""
    c = parse_netlist(BRIDGE, "bridge")
    base = _layout(c)
    devs = list(c.devices)
    random.Random(seed).shuffle(devs)
    c2 = Circuit(name="bridge", devices=[Device(d.name, d.kind, dict(d.pins), d.model, dict(d.params)) for d in devs])
    assert _layout(c2) == base, f"device-order permutation (seed {seed}) changes the layout/crossings"


# ------------------------------------------------------------------------------------------- 5 chance-corrected agreement
def test_order_agreement_metric_is_chance_corrected():
    """metrics.order_agreement(sch, ref) -> {'tau_x','tau_y'} (Kendall tau-b, chance 0). Today only
    reference_agreement exists, whose content-free baseline is 0.357-0.378 on LTspice (r3/I8/I8_calibrate.out)."""
    import n2s.metrics as M
    assert hasattr(M, "order_agreement"), "no chance-corrected order-agreement metric (metrics.order_agreement)"
    from n2s.agent import realize_intent
    from n2s.recognize import recognize
    c = parse_netlist(OTA, "ota")
    sch, _ = realize_intent(c, recognize(c), {}, seed=0)
    r = M.order_agreement(sch, sch)
    assert abs(r["tau_x"] - 1) < 1e-9 and abs(r["tau_y"] - 1) < 1e-9
