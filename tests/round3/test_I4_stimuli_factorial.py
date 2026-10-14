"""I4 (final design, review B must-fix 3) -- stimulus primitives for the label-vs-wire manipulations.

1. Router-level per-net toggle: realize_intent(..., wire_label_nets=<set>) wires only the listed intent label nets at
   the SAME placement (place() still receives the full intent label set, so the island cut of place.py L428/L454-455 is
   unchanged); ev['net_styles'][net] reports style and crossings on that net's wire. Used for C1w and its variants.
   It does NOT hold the other wires fixed: toggling a second LLM net added a crossing on the traced net in 1/64
   geometry-matched AG-test items, and drawing a traced net's crossers as labels kept its geometry in only 5/113
   (r3/I4/I4_fin2_factorial.out, I4_fin2_factorial2.out).
2. Drawing-level editor n2s.stimuli (used for the orthogonal calibration block): edits ONE drawing, never re-places or
   re-routes, and every result must pass the exactness check.
     label_net(sch, c, net)        -> net's wire tree removed, one label per pin (10 px stub, as realize.py L236-237)
     bridge_crossings(sch, c, net) -> every wire crossing `net` is cut around the crossing and closed by a same-name label
                                      pair; `net` keeps its exact geometry and ends with 0 crossings
   Geometric feasibility on AG-test C1w drawings at ANCHOR's selected seeds (r3/I4/I4_fin2_bridge.out): label_net
   positions free for 110/116 toggled nets; straight-cut bridges for 13 (+-20 px) to 32 (+-12 px) of the 74 nets with
   >= 1 crossing.
Fails today: realize_intent has no wire_label_nets parameter; n2s.stimuli does not exist.
"""
from __future__ import annotations

import importlib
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
from n2s.agent import realize_intent  # noqa: E402
from n2s.drawio import read_drawio, to_drawio  # noqa: E402
from n2s.extract import extract  # noqa: E402
from n2s.graph import equivalent  # noqa: E402
from n2s.netlist import parse_netlist  # noqa: E402
from n2s.recognize import recognize  # noqa: E402

AMP2 = """* two-stage amplifier with two bias nets
M1 x vinp tail 0 NMOS
M2 o1 vinn tail 0 NMOS
M3 x x vdd vdd PMOS
M4 o1 x vdd vdd PMOS
M5 tail vb 0 0 NMOS
M6 out o1 vdd vdd PMOS
M7 out vb2 0 0 NMOS
M8 vb vb 0 0 NMOS
M9 vb2 vb2 0 0 NMOS
Ib1 vdd vb 10u
Ib2 vdd vb2 10u
.end
"""


def _pos(sch):
    return {i.dev: (i.x, i.y, i.flipH, i.flipV) for i in sch.insts.values() if i.role == "device"}


def _segs(sch, net):
    return sorted((tuple(a), tuple(b)) for w in sch.wires if (w.net or "").lower() == net for a, b in zip(w.pts, w.pts[1:]))


def test_per_net_toggle_keeps_placement_and_other_labels():
    c = parse_netlist(AMP2, name="amp2")
    intent = {"label_nets": ["vb", "vb2"]}
    sch_ll, ev_ll = realize_intent(c, recognize(c), intent, seed=0)
    sch_wl, ev_wl = realize_intent(c, recognize(c), intent, seed=0, wire_label_nets={"vb2"})
    sch_ww, ev_ww = realize_intent(c, recognize(c), intent, seed=0, wire_label_nets={"vb", "vb2"})
    for ev in (ev_ll, ev_wl, ev_ww):
        assert ev["exact_strict"]
    assert _pos(sch_ll) == _pos(sch_wl) == _pos(sch_ww)
    assert ev_ll["placement_hash"] == ev_wl["placement_hash"] == ev_ww["placement_hash"]
    assert ev_wl["net_styles"]["vb"]["style"] == "label" and ev_wl["net_styles"]["vb2"]["style"] == "wire"
    assert ev_ww["net_styles"]["vb"]["style"] == "wire"
    assert isinstance(ev_ww["net_styles"]["vb2"]["crossings"], int)


def test_wire_label_nets_true_is_the_full_toggle():
    c = parse_netlist(AMP2, name="amp2")
    intent = {"label_nets": ["vb", "vb2"]}
    _, ev_all = realize_intent(c, recognize(c), intent, seed=0, wire_label_nets=True)
    _, ev_set = realize_intent(c, recognize(c), intent, seed=0, wire_label_nets={"vb", "vb2"})
    assert ev_all["crossings"] == ev_set["crossings"] and ev_all["label_wire_syms"] == ev_set["label_wire_syms"] == 0


def test_drawing_editor_changes_only_the_target_net():
    stim = importlib.import_module("n2s.stimuli")
    c = parse_netlist(AMP2, name="amp2")
    sch, ev = realize_intent(c, recognize(c), {}, seed=0)            # everything wired
    lab = stim.label_net(sch, c, "vb")
    assert equivalent(c, extract(read_drawio(to_drawio(lab)))[0], "strict")
    assert _pos(lab) == _pos(sch)
    assert _segs(lab, "vb") == [] and sum(1 for i in lab.insts.values() if i.role == "netlabel" and i.label == "vb") >= 2
    for n in ("vb2", "o1", "out", "x", "tail"):
        assert _segs(lab, n) == _segs(sch, n), n                  # every other wire is untouched
    br = stim.bridge_crossings(sch, c, "o1")
    assert equivalent(c, extract(read_drawio(to_drawio(br)))[0], "strict")
    assert _segs(br, "o1") == _segs(sch, "o1")                    # the traced net keeps its exact geometry
    assert stim.net_crossings(br, "o1") == 0
