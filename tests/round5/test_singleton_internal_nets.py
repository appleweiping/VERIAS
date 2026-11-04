"""An intentional one-pin internal source net has a real visible label and wire stub."""
from __future__ import annotations

import shutil

import pytest

from n2s.config import profile
from n2s.drawio import read_drawio, to_drawio
from n2s.extract import extract
from n2s.netlist import parse_netlist, parse_top
from n2s.pipeline import evaluate
from n2s.place import place
from n2s.realize import realize
from n2s.recognize import recognize


def circuit(role="s"):
    pins = dict(d="y", g="a", s="vss", b="vss")
    pins[role] = "solo"
    extra = ("R1 y solo 1k" if role == "passive" else
             "MX " + " ".join(pins[r] for r in ("d", "g", "s", "b")) + " nch w=1u l=1u")
    return parse_top(".subckt DUT a y vdd vss\n"
                     "MN y a vss vss nch w=1u l=1u\n"
                     "MP y a vdd vdd pch w=1u l=1u\n" + extra + "\n.ends DUT\n",
                     "singleton", top="DUT", profile="r3", title=False)


def draw(c, cfg=None):
    cfg = cfg or profile("r3").replace(bulk_rule="bulk4", containers="off")
    st = recognize(c, cfg=cfg)
    pl = place(c, st, cfg=cfg, seed=0, time_limit=0.3)
    return realize(c, pl, st, cfg=cfg, pitch=(240, 200)), cfg


@pytest.mark.parametrize("role", ("d", "g", "s", "b", "passive"))
def test_internal_singleton_gets_visible_label_and_routed_stub_after_serialization(role):
    c = circuit(role)
    source_pins = {d.name: dict(d.pins) for d in c.devices}
    sch, cfg = draw(c)
    assert sch.meta["singleton_named_nets"] == ["solo"]
    assert not sch.meta.get("singleton_unresolved")
    assert "solo" not in sch.meta["label_nets"]
    saved = read_drawio(to_drawio(sch), c.name)
    labels = [i for i in saved.insts.values() if i.role == "netlabel" and i.label == "solo"]
    assert len(labels) == 1
    assert not any(i.role == "port" and i.net == "solo" for i in saved.insts.values())
    assert any(w.net == "solo" and len(set(w.pts)) >= 2 for w in saved.wires)
    actual, stats = extract(saved, c.name)
    assert not stats["unattached_pins"] and not stats["dangling_ends"]
    assert {d.name: d.pins for d in actual.devices} == source_pins
    assert {d.name: d.pins for d in c.devices} == source_pins
    assert evaluate(c, saved, via_drawio=False, cfg=cfg)["verified"]


@pytest.mark.parametrize("damage", ("delete_label", "remove_stub"))
def test_singleton_label_or_stub_cannot_be_removed(damage):
    c = circuit()
    sch, cfg = draw(c)
    saved = read_drawio(to_drawio(sch), c.name)
    if damage == "delete_label":
        label = next(i for i in saved.insts.values() if i.role == "netlabel" and i.label == "solo")
        del saved.insts[label.id]
    else:
        saved.wires = [w for w in saved.wires if w.net != "solo"]
    assert not evaluate(c, saved, cfg=cfg)["verified"]


def test_no_space_for_singleton_label_remains_an_explicit_failed_drawing(monkeypatch):
    import n2s.realize as module

    original = module._place_label
    monkeypatch.setattr(module, "_place_label", lambda sch, t, net, *a, **kw:
                        None if net == "solo" else original(sch, t, net, *a, **kw))
    c = circuit()
    sch, cfg = draw(c)
    assert sch.meta["singleton_unresolved"] == ["solo"]
    assert not sch.meta.get("singleton_named_nets")
    actual = evaluate(c, sch, cfg=cfg)
    assert not actual["verified"]
    assert any(i["code"] == "UnattachedPin" for i in actual["issue_details"])


def test_formal_singleton_and_rails_keep_existing_symbols_and_multipin_wiring():
    c = parse_top(".subckt DUT a y spare vdd vss\n"
                  "MN n1 a vss vss nch w=1u l=1u\n"
                  "MP n1 a vdd vdd pch w=1u l=1u\n"
                  "R1 n1 y 1k\nR2 n1 spare 2k\n.ends DUT\n",
                  "boundaries", top="DUT", profile="r3", title=False)
    sch, cfg = draw(c)
    assert not sch.meta.get("singleton_named_nets")
    assert not sch.meta.get("singleton_unresolved")
    assert sch.insts["port_spare"].role == "port"
    assert any(i.role == "vdd" and i.net == "vdd" for i in sch.insts.values())
    assert any(i.role == "gnd" for i in sch.insts.values())
    assert any(w.net == "n1" and len(w.pts) >= 2 for w in sch.wires)
    assert not any(i.role == "netlabel" and i.net == "n1" for i in sch.insts.values())
    assert evaluate(c, sch, cfg=cfg)["verified"]


def test_explicit_singleton_label_request_is_not_duplicated():
    c = circuit()
    cfg = profile("r3").replace(bulk_rule="bulk4", containers="off")
    st = recognize(c, cfg=cfg)
    pl = place(c, st, cfg=cfg, seed=0, time_limit=0.3)
    sch = realize(c, pl, st, label_nets={"solo"}, cfg=cfg)
    assert not sch.meta.get("singleton_named_nets")
    assert len([i for i in sch.insts.values() if i.role == "netlabel" and i.label == "solo"]) == 1
    assert evaluate(c, sch, cfg=cfg)["verified"]


@pytest.mark.parametrize("port_policy", ("interface", "classify_port"))
def test_explicit_unnamed_boundary_override_still_names_only_true_internal_singletons(port_policy):
    c = parse_netlist("* anonymous OTA with an intentional internal singleton\n"
                      "M1 n1 vinp ntail 0 nmos\nM2 vout vinn ntail 0 nmos\n"
                      "M3 n1 n1 vdd vdd pmos\nM4 vout n1 vdd vdd pmos\n"
                      "M5 ntail vbias 0 0 nmos\nR1 n1 solo 1k\n.end\n", "anonymous")
    cfg = profile("r3").replace(port_policy=port_policy, containers="off")
    st = recognize(c, cfg=cfg)
    pl = place(c, st, cfg=cfg, seed=0, time_limit=0.3)
    sch = realize(c, pl, st, port_nets=set(), cfg=cfg, pitch=(240, 200))
    assert sch.meta["singleton_named_nets"] == ["solo"]
    saved = read_drawio(to_drawio(sch), c.name)
    named = {i.label for i in saved.insts.values() if i.role in ("port", "netlabel")}
    assert "solo" in named
    assert not named & {"vinp", "vinn", "vbias", "vout"}
    assert any(w.net == "solo" and len(set(w.pts)) >= 2 for w in saved.wires)
    assert not any(i.role == "port" for i in saved.insts.values())


def test_frozen_r2_does_not_add_new_singleton_labels():
    c = circuit()
    sch, _ = draw(c, profile("r2"))
    assert not sch.meta.get("singleton_named_nets")
    assert not sch.meta.get("singleton_unresolved")
    assert not any(i.role == "netlabel" and i.label == "solo" for i in sch.insts.values())
    assert not any(w.net == "solo" for w in sch.wires)


@pytest.mark.skipif(not shutil.which("xschem"), reason="native xschem unavailable")
def test_actual_native_keeps_singleton_pin_and_rejects_a_disconnected_stub(tmp_path):
    from n2s.eda.xschem import renetlist, write_bundle

    c = circuit()
    sch, _ = draw(c)
    saved = read_drawio(to_drawio(sch), c.name)
    expected = {d.name: d.pins for d in c.devices}
    for connected in (True, False):
        if not connected:
            saved.wires = [w for w in saved.wires if w.net != "solo"]
        drawn, stats = extract(saved, c.name)
        native = write_bundle(saved, drawn, tmp_path / str(connected))
        actual = renetlist(native.read_text())
        assert ({d.name: d.pins for d in actual.devices} == expected) == connected
        assert bool(stats["unattached_pins"]) == (not connected)
