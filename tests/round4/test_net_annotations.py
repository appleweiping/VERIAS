"""Round 4: node-name annotations (n2s.net_annotations) and the reverify fixes they exposed.

* every internal wired net gets its name as a non-electrical text beside its own wire; rails, ports and labelled
  nets are skipped; the drawing's devices, wires and labels (designer-fidelity inputs) are unchanged;
* reverify checks node names on the saved file (a wrong name or a detached name is an error);
* reverify restores `n2s_kind_source`, so heuristic-kind decks (ALIGN 'n'/'p' models) no longer give a false
  VisibleTextMismatch; a typed text cell is no longer reported as UntypedText.
The reverify tests need the full verifier (OR-Tools); they are skipped where it is not installed.
"""
from __future__ import annotations

import importlib.util
import re
from pathlib import Path

import pytest

from n2s.designer_fidelity import layout_from_drawio
from n2s.drawio import read_drawio, to_drawio
from n2s.net_annotations import annotate_net_names, is_net_annotation, named_nets, strip_net_annotations

ROOT = Path(__file__).resolve().parents[2]
FV4 = ROOT / "results/round3b_final/formal_v4"
OTA5 = FV4 / "primary/artifacts/al_five_transistor_ota__anchor_v3_twinE__s0.drawio"
DECK5 = FV4 / "inputs/five_transistor_ota.sp"
HSC = FV4 / "primary/artifacts/al_high_speed_comparator__anchor_v3_twinE__s0.drawio"
DECKH = FV4 / "inputs/high_speed_comparator.sp"
needs_verifier = pytest.mark.skipif(importlib.util.find_spec("ortools") is None, reason="full verifier needs OR-Tools")


def _annotated(path, tmp_path):
    sch = read_drawio(path.read_text(encoding="utf-8"), path.stem)
    rec = annotate_net_names(sch)
    out = tmp_path / (path.stem + ".named.drawio")
    out.write_text(to_drawio(sch), encoding="utf-8")
    return sch, rec, out


def test_every_internal_wired_net_is_named_once(tmp_path):
    sch, rec, _ = _annotated(HSC, tmp_path)
    wired = {w.net for w in sch.wires}
    internal = wired - named_nets(sch)
    assert rec["placed"] and not rec["unplaced"]
    assert set(rec["placed"]) == internal                    # exactly the nets whose name was not visible
    notes = [i for i in sch.insts.values() if is_net_annotation(i)]
    assert sorted(i.label for i in notes) == sorted(internal)
    assert all(i.role == "annot" and not i.sym.pins for i in notes)


def test_rails_never_get_a_node_name(tmp_path):
    """An unnamed ground glyph's net ('0') is a rail, not an internal node (regression: '0' was written next to the
    ground wire of the telescopic OTA's bias device)."""
    tel = FV4 / "primary/artifacts/al_telescopic_ota__anchor_v3_twinE__s0.drawio"
    for path in (tel, HSC, OTA5):
        sch, rec, _ = _annotated(path, tmp_path)
        rails = {w.net for w in sch.wires if str(w.net).lower() in ("0", "gnd", "vss", "vdd", "vcc")}
        assert not rails & set(rec["placed"]), (path.name, rails & set(rec["placed"]))


def test_annotation_round_trips_and_is_idempotent(tmp_path):
    sch, rec, out = _annotated(HSC, tmp_path)
    back = read_drawio(out.read_text(encoding="utf-8"), "x")
    notes = {i.label for i in back.insts.values() if is_net_annotation(i)}
    assert notes == set(rec["placed"])
    again = annotate_net_names(back)                          # strips and re-places: same names, no duplicates
    assert set(again["placed"]) == notes
    assert sum(is_net_annotation(i) for i in back.insts.values()) == len(notes)
    assert strip_net_annotations(back) == len(notes)


def test_designer_fidelity_inputs_unchanged(tmp_path):
    _, _, out = _annotated(HSC, tmp_path)
    a, b = layout_from_drawio(HSC), layout_from_drawio(out)
    assert a.centers == b.centers and a.label_nets == b.label_nets and a.ports == b.ports


@needs_verifier
def test_reverify_accepts_heuristic_kind_deck():
    from n2s.reverify import reverify
    rep = reverify(str(OTA5), source=str(DECK5))
    assert rep.verified, sorted({i.code for i in rep.issues})
    assert "VisibleTextMismatch" not in {i.code for i in rep.issues}


@needs_verifier
def test_reverify_checks_node_names(tmp_path):
    from n2s.reverify import reverify
    _, rec, out = _annotated(HSC, tmp_path)
    rep = reverify(str(out), source=str(DECKH))
    assert rep.verified, sorted({i.code for i in rep.issues})
    assert rep.lint["net_annotations"] == {"n": len(rec["placed"]), "checked": len(rec["placed"])}
    assert not {"UntypedText", "FreeTextNearWire"} & {i.code for i in rep.issues}
    text = out.read_text(encoding="utf-8")
    m = re.search(r'<object id="(netname_\d+)" label="([^"]+)"', text)
    other = next(n for n in rec["placed"] if n != m.group(2))
    wrong = tmp_path / "wrong.drawio"
    wrong.write_text(text.replace(f'label="{m.group(2)}"', f'label="{other}"', 1), encoding="utf-8")
    bad = reverify(str(wrong), source=str(DECKH))
    assert not bad.verified and "NetAnnotationMismatch" in {i.code for i in bad.issues}
    g = re.search(r'(<object id="' + m.group(1) + r'".*?<mxGeometry x=")([\d.\-]+)(" y=")([\d.\-]+)', text, re.S)
    far = text[:g.start(2)] + str(float(g.group(2)) + 600) + text[g.end(2):g.start(4)] + \
        str(float(g.group(4)) + 600) + text[g.end(4):]
    det = tmp_path / "far.drawio"
    det.write_text(far, encoding="utf-8")
    bad = reverify(str(det), source=str(DECKH))
    assert not bad.verified and "NetAnnotationDetached" in {i.code for i in bad.issues}
