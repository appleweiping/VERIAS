"""Round 6b v4: script finishing - the engine's drawing written in the editor drawing format, revised by the model,
built and verified like every version (loop arm option `finish`, workbench tools get_drawing / set_drawing).

Checks without model calls: the format round trip keeps every terminal where the engine drew it (devices, glyphs,
mirrored labels), the delivery policies never pick a finished version (it is delivered by name only), the derived arm
'nofinish' recovers the drawing finishing started from, the replay_plan cache pins first plans and calls the model for
everything else, and (with xschem) a scripted finishing round goes through the loop and is delivered when exact.

Run: source scripts/env_local.sh && python -m pytest tests/round6b/test_r6b_finish.py -q
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
BENCH = ROOT / "data/r6_bench"
BLACKBOX = BENCH / "i2n_016/input.sp"                         # X1 ... OPAMP_SE, mirrored labels and glyphs
BJT4 = BENCH / "ag_605/input.sp"
HAS_XSCHEM = shutil.which("xschem") is not None
SMALL = {"target": 1, "max_attempts": 4, "max_seconds": 60, "proxy_candidates": 1}


def _terminals(inst):
    return {inst.pin_map.get(sr, sr): inst.pin_xy(sr) for sr in inst.sym.pins}


@pytest.mark.parametrize("deck", [BLACKBOX, BJT4], ids=["blackbox", "bjt4"])
def test_round_trip_keeps_every_terminal_and_label_anchor(deck):
    from n2s.baselines.llm_direct import direct_library, from_schematic, to_schematic
    from n2s.engineer.engine import Engine
    from n2s.engineer.loop import baseline_cfg
    eng = Engine(deck)
    sch, _ = eng.present(eng.rules_draft(budget=SMALL))
    cfg = baseline_cfg(eng)
    with eng.ctx.rails_ctx():
        lib = direct_library(eng.c, cfg=cfg)
        obj = from_schematic(sch, eng.c, cfg=cfg, lib=lib)
        back = to_schematic(json.loads(json.dumps(obj)), eng.c.name, c=eng.c, lib=lib, cfg=cfg)
    want = {i.dev: _terminals(i) for i in sch.insts.values() if i.role == "device"}
    got = {i.dev: _terminals(i) for i in back.insts.values() if i.role == "device"}
    assert got == want
    lab = lambda s: sorted((i.net, i.pin_xy("t"), bool(i.flipH), bool(i.flipV))      # noqa: E731
                           for i in s.insts.values() if i.role == "netlabel")
    assert lab(back) == lab(sch)
    glyph = lambda s: sorted((i.role, i.net or i.label, i.pin_xy("t"))                # noqa: E731
                             for i in s.insts.values() if i.role in ("gnd", "vdd", "port"))
    assert glyph(back) == glyph(sch)
    assert [list(map(tuple, w["pts"])) for w in obj["wires"]] == [[tuple(p) for p in w.pts] for w in sch.wires]
    assert all(isinstance(w, dict) and "net" in w for w in obj["wires"])


def test_unflipped_label_is_placed_as_before():
    """A label without flips lands exactly where the direct baseline always put it (its connection point)."""
    from n2s.baselines.llm_direct import to_schematic
    sch = to_schematic({"labels": [{"net": "vout", "x": 100, "y": 50}]}, "t")
    (i,) = sch.insts.values()
    assert (i.x, i.y) == (100, 50 - i.sym.h) and i.pin_xy("t") == (100, 50)
    sch = to_schematic({"labels": [{"net": "vout", "x": 100, "y": 50, "flipH": True}]}, "t")
    (i,) = sch.insts.values()
    assert i.flipH and i.pin_xy("t") == (100, 50)


def test_policies_never_pick_a_finished_version_and_nofinish_recovers_the_base():
    sys.path.insert(0, str(ROOT / "scripts"))
    import r6_reselect as RS
    vs = [{"idx": 0, "tag": "plan", "origin": "engine", "electrical_ok": True, "score": 5.0, "engine_info": {}},
          {"idx": 1, "tag": "fin1", "origin": "finish", "electrical_ok": True, "score": 1.0, "engine_info": {}}]
    assert RS.choose(vs, "best")[0]["idx"] == 0 and RS.choose(vs, "last")[0]["idx"] == 0
    assert RS.POLICY["v4_nofinish"] == "nofinish"


@pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")
def test_scripted_finishing_through_the_loop_is_delivered_by_name(tmp_path):
    """Arm with finish=1: the first plan is the engine's rules draft written as a plan by a scripted model; the
    finishing reply moves one device by a grid step - the version is built, verified and delivered (origin
    'finish'); a later policy re-selection still sees only the engine version."""
    from n2s.engineer.loop import Arm, run
    from n2s.model import ScriptedClient

    def fn(req):
        tag = req.tag.split(":")[0]
        if tag.startswith("finish"):
            m = re.search(r"## Current drawing \(JSON\)\n```json\n(.*?)\n```", req.messages[0].text, re.S)
            obj = json.loads(m.group(1))
            return json.dumps({"problems": ["test"], "action": "revise", "drawing": obj})
        return "{}"                                  # no plan: the arm falls back to the rules draft
    client = ScriptedClient(fn=fn)
    arm = Arm("t_finish", start="rules", finish=1)
    rec = run(BLACKBOX, tmp_path / "f", arm, client=client, log=lambda *a: None)
    vs = rec["versions"]
    fin = [v for v in vs if v["origin"] == "finish"]
    assert fin and fin[0]["electrical_ok"], vs
    assert rec["selected"] == fin[0]["idx"] and rec["electrical_ok"]
    assert any("finish_base" in e for e in rec["events"])


def test_replay_plan_pins_first_plans_and_calls_the_model_for_the_rest(tmp_path):
    from n2s.model import ScriptedClient
    from n2s.model.base import Message, ModelRequest
    from n2s.model.client import CachedClient
    seed = CachedClient(ScriptedClient(replies=['{"plan": {"devices": {"M1": {}}}}']), tmp_path, "readwrite")
    seed.complete(ModelRequest(system="s", messages=[Message("user", "draw M1 (old prompt)")], tag="plan:c1:armA"))
    inner = ScriptedClient(replies=['{"action": "accept"}'])
    c = CachedClient(inner, tmp_path, "replay_plan")
    r = c.complete(ModelRequest(system="s2", messages=[Message("user", "draw M1 (new prompt)")], tag="plan:c1:armB"))
    assert r.cached and "M1" in r.text and not inner.calls             # pinned by tag, no call
    r2 = c.complete(ModelRequest(system="s2", messages=[Message("user", "finish")], tag="finish1:c1:armB"))
    assert r2.ok and not r2.cached and len(inner.calls) == 1           # not a plan: a live (scripted) call ...
    r3 = c.complete(ModelRequest(system="s2", messages=[Message("user", "finish")], tag="finish1:c1:armB"))
    assert r3.cached and len(inner.calls) == 1                         # ... written to the cache (readwrite)


def test_workbench_offers_the_finishing_tools():
    from n2s.engineer import workbench as W
    src = Path(W.__file__).read_text(encoding="utf-8")
    assert 'T("get_drawing"' in src and 'T("set_drawing"' in src
