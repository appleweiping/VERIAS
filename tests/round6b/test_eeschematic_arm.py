"""Round 6b: the EEschematic baseline (arXiv 2510.17002, n2s.baselines.eeschematic) as the benchmark arm 'eeschematic'.

No model and no network: scripted clients stand in for the model.
  * client mapping: every chat call of the port becomes one ModelRequest - the same prompt text as the round-2 chat
    path, its images as PNG files on disk while the call runs, temperature / max_tokens of the step, json_output off,
    the call index as the sample index; the temp images are removed afterwards;
  * fresh samples within a run (identical prompts are not answered from the replay cache), reruns replay every call;
  * failed calls and the budget guards (calls, seconds) never raise and are recorded;
  * devices the pipeline has no model for (cannot_express) are the baseline's failure, without a model call;
  * the arm (with xschem): calls recorded in the session like every arm's calls, ports ensured, the drawing checked by
    the same xschem path (the notebook's inverter placement is exact), hierarchical decks cell by cell.

Run: source scripts/env_local.sh && python -m pytest tests/round6b/test_eeschematic_arm.py -q
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import pytest

from n2s.baselines import eeschematic as ee
from n2s.model import CachedClient, Message, ModelRequest, ModelResponse, ScriptedClient
from n2s.netlist import parse_netlist

ROOT = Path(__file__).resolve().parents[2]
BENCH = ROOT / "data/r6_bench"
HAS_XSCHEM = shutil.which("xschem") is not None

# the OTA of the official notebook (test_action_test_ota1.ipynb), as in tests/test_eeschematic_offline.py
OTA_NET = """M3 out1 out1 vdd vdd pmos W=1u L=0.09u
M4 out2 out1 vdd vdd pmos W=1u L=0.09u
M1 out1 in1 midp 0 nmos W=1u L=0.09u
M2 out2 in2 midp 0 nmos W=1u L=0.09u
M5 midp bias 0 0 nmos W=1u L=0.09u
Vin1 in1 0 DC 0.9
Vin2 in2 0 DC 0.9
Vbias bias 0 DC 0.9
vdd vdd 0 1.8"""


def comp(t, name, x, y, flip="none", value="", rot="0"):
    return {"typeName": t, "name": name, "value": value, "origin": {"x": x, "y": y}, "rotation": rot, "flip": flip}


OTA_PLACE = {"componentInstances": [comp("pFET", "M3", -15, 40), comp("pFET", "M4", 15, 40, "horizontal"),
                                    comp("nFET", "M1", -15, 15), comp("nFET", "M2", 15, 15, "horizontal"),
                                    comp("nFET", "M5", 0, -10), comp("VDD", "VDD", 0, 60), comp("GND", "GND", 0, -30)]}
INV_PLACE = {"componentInstances": [comp("pFET", "M1", 0, 20), comp("nFET", "M2", 0, 0), comp("VDD", "VDD", 0, 40),
                                    comp("GND", "GND", 0, -20)]}
# a corrected D_M3 -> D_M1 wire in their segment format (as in tests/test_eeschematic_offline.py)
SEG_FIX = json.dumps([{"startlocation": "D_M3", "start": [-13, 35], "end": [-13, 33]}, {"start": [-13, 33], "end": [-7, 33]},
                      {"start": [-7, 33], "end": [-7, 22]}, {"start": [-7, 22], "end": [-13, 22]},
                      {"endlocation": "D_M1", "start": [-13, 22], "end": [-13, 20]}], indent=2)


def script(place, modify_rounds=2, identify_rounds=1):
    """Replies by step: the placement for place / optimise / modify, 'Modify' for the first `modify_rounds`
    verifications, one wire flagged in the first `identify_rounds` identifications, then 'done'."""
    seen = {}

    def reply(step):
        seen[step] = seen.get(step, 0) + 1
        k = seen[step]
        if step in ("place", "optimise", "modify_action"):
            return "```json\n" + json.dumps(place, indent=1) + "\n```"
        if step == "verify":
            return "The ports are too close.\n'''Modify'''" if k <= modify_rounds else "Fine.\n'''Good'''"
        if step == "modify_suggest":
            return "'''\nmove GND down by 2\n'''"
        if step == "wire_identify":
            return "```python\n['Wire from D_M3 to D_M1']\n```" if k <= identify_rounds else "```python\n[]\n```"
        if step == "wire_correct":
            return "Step6\n```json\n" + SEG_FIX + "\n```"
        return "A GOOD drawing is aligned and uncluttered."
    return reply


def step_of(req) -> str:
    return req.tag.split(":", 1)[0].removeprefix("ee_")


def fake_png(sch) -> bytes:                       # deterministic "render" of the current IR
    return b"\x89PNG-fake-" + hashlib.sha256(repr(sorted((w.net, tuple(w.pts)) for w in sch.wires)).encode()).digest()


# ------------------------------------------------------------------------------------------- the model layer
def test_sample_index_separates_identical_requests_only_when_set():
    base = dict(system="s", messages=[Message("user", "describe the two images")])
    r0, r0b = ModelRequest(**base), ModelRequest(**base, sample=0)
    r1, r2 = ModelRequest(**base, sample=1), ModelRequest(**base, sample=2)
    assert r0.fingerprint() == r0b.fingerprint()            # sample 0 = the plain request (old caches keep hitting)
    assert len({r0.fingerprint(), r1.fingerprint(), r2.fingerprint()}) == 3
    assert ModelRequest(**base, sample=1, meta={"x": 1}).fingerprint() == r1.fingerprint()


def test_claude_code_turns_cover_one_read_per_image(tmp_path, monkeypatch):
    """`claude -p` opens the images one Read per turn: a request with n images gets at least n + 2 turns (EEschematic's
    wiring calls carry up to 7 renders); the profile's turns stay for requests with fewer images."""
    import subprocess
    from n2s.model import ClaudeCodeClient, providers
    seen = []

    def fake_run(cmd, input=None, cwd=None, env=None, capture_output=None, text=None, timeout=None):
        seen.append(cmd[cmd.index("--max-turns") + 1])
        out = {"type": "result", "subtype": "success", "is_error": False, "result": "ok", "usage": {}}
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(out), stderr="")
    monkeypatch.setattr(providers.subprocess, "run", fake_run)
    pngs = []
    for k in range(7):
        p = tmp_path / f"r{k}.png"
        p.write_bytes(b"\x89PNG" + bytes([k]))
        pngs.append(str(p))
    c = ClaudeCodeClient(cli="/opt/claude", max_turns=8)
    for n in (0, 2, 6, 7):
        r = c.complete(ModelRequest(system="s", messages=[Message("user", "x", pngs[:n])], json_output=False))
        assert r.ok, r.error
    assert seen == ["8", "8", "8", "9"]


# ------------------------------------------------------------------------------------------- client mapping
def test_client_path_sends_the_chat_paths_prompts_with_image_files(tmp_path, monkeypatch):
    c = parse_netlist(OTA_NET, "ota")
    # the round-2 chat path: what it sends (text, number of images, temperature, max_tokens) per call
    sent_chat = []
    reply = script(OTA_PLACE)

    def fake_chat(model, messages, temperature=0.0, max_tokens=4096, sample_id=0, tag="", **kw):
        content = messages[0]["content"]
        if isinstance(content, list):
            text = next(p["text"] for p in content if p.get("type") == "text")
            n_img = sum(1 for p in content if p.get("type") == "image_url")
        else:
            text, n_img = content, 0
        sent_chat.append((tag.split(":")[-1], text, n_img, temperature, max_tokens, sample_id))
        return {"text": reply(tag.split(":")[-1]), "usage": {"in": 10, "out": 1}, "latency": 0.0, "cached": False}
    monkeypatch.setattr(ee, "chat", fake_chat)
    _, info_chat = ee.run(c, "m", render_fn=fake_png, tag="eesch:ota")

    # the client path: same script, a ScriptedClient that inspects every request while it runs
    made = []

    def mkdtemp(prefix=""):
        (tmp_path / "imgs").mkdir()
        return str(tmp_path / "imgs")
    monkeypatch.setattr(ee.tempfile, "mkdtemp", mkdtemp)
    reply2 = script(OTA_PLACE)
    assets = {ee._image(n) for n in ("place_bad.png", "place_good.png", "wiring_bad.png", "wiring_good.png")}

    def fn(req):
        assert len(req.messages) == 1 and req.messages[0].role == "user"
        imgs = [Path(p) for p in req.messages[0].images]
        assert all(p.exists() and p.read_bytes().startswith(b"\x89PNG") for p in imgs)
        assert req.json_output is False and req.system == ee.CLIENT_SYSTEM
        import zlib
        # the call index, keyed by the circuit (circuit-independent requests are fresh calls for every circuit)
        assert req.sample == (zlib.crc32(b"ota:eeschematic") % 1_000_000) * 1000 + len(made) + 1
        assert req.tag.endswith(":ota:eeschematic") and req.meta["call"] == len(made)
        made.append((step_of(req), req.messages[0].text, len(imgs), req.temperature, req.max_tokens, len(made),
                     [p.read_bytes() in assets for p in imgs]))
        return reply2(step_of(req))
    cl = ScriptedClient(fn=fn)
    sch, info = ee.run(c, None, render_fn=fake_png, tag="ota:eeschematic", client=cl)
    assert not info["errors"], info["errors"]
    assert info["llm_calls"] == len(made) == len(cl.calls) == len(sent_chat) == info_chat["llm_calls"] > 15
    # the same steps, byte-identical prompt text, image counts, temperatures, max_tokens and sample indices
    assert [m[:6] for m in made] == sent_chat
    for step, text, n, temp, mt, k, from_assets in made:
        assert (temp, mt) == ((1.0, 8000) if n else (0.5, 16000))
        if step in ("verify_examples", "wire_examples", "wire_examples_gd"):
            assert n == 2 and all(from_assets)                  # the released example images
    assert info["place_iters"] == 3 and info["place_modifications"] == 2 and info["wire_iters"] == 2
    assert sum(info["calls_by_step"].values()) == info["llm_calls"]
    assert info["model"] == "scripted" and not (tmp_path / "imgs").exists()   # temp images removed
    assert len([i for i in sch.insts.values() if i.role == "device"]) == 9


def test_repeated_prompts_are_fresh_samples_and_a_rerun_replays(tmp_path):
    c = parse_netlist(OTA_NET, "ota")
    r = script(OTA_PLACE, modify_rounds=3)
    inner = ScriptedClient(fn=lambda req: r(step_of(req)))
    cached = CachedClient(inner, tmp_path / "cache")
    _, info1 = ee.run(c, None, render_fn=fake_png, client=cached)
    n1 = len(inner.calls)
    texts = [r.messages[0].text for r in inner.calls]
    assert any(texts.count(t) > 1 for t in texts)          # the same prompt was asked more than once ...
    assert n1 == info1["llm_calls"] and info1["llm_cached"] == 0   # ... and each time answered by a fresh call
    _, info2 = ee.run(c, None, render_fn=fake_png, client=cached)
    assert len(inner.calls) == n1                           # the rerun is a replay: no new call
    assert info2["llm_calls"] == info1["llm_calls"] == info2["llm_cached"]


class _Failing:
    provider, model = "test", "failing"

    def __init__(self, ok_steps=()):
        self.ok_steps, self.calls = ok_steps, 0

    def complete(self, req):
        self.calls += 1
        if step_of(req) in self.ok_steps:
            return ModelResponse(script(OTA_PLACE)(step_of(req)), self.provider, self.model)
        return ModelResponse("", self.provider, self.model, error="rate limited")


def test_failed_calls_and_budget_guards_never_raise():
    c = parse_netlist(OTA_NET, "ota")
    sch, info = ee.run(c, None, render_fn=fake_png, client=_Failing())
    assert info["llm_failed"] == 1 and info["llm_calls"] == 0 and not sch.insts
    assert any("model call failed (place): rate limited" in e for e in info["errors"])
    sch, info = ee.run(c, None, render_fn=fake_png, client=_Failing(ok_steps=("place",)))
    assert info["llm_calls"] == 1 and info["llm_failed"] >= 1 and sch.wires      # still ported, wired, finished
    r = script(OTA_PLACE)
    sch, info = ee.run(c, None, render_fn=fake_png, client=ScriptedClient(fn=lambda q: r(step_of(q))), max_llm_calls=3)
    assert info["llm_calls"] == 3 and info["budget_hit"] == "max_llm_calls"
    sch, info = ee.run(c, None, render_fn=fake_png, client=ScriptedClient(fn=lambda r: "x"), max_seconds=0)
    assert info["llm_calls"] == 0 and info["budget_hit"] == "max_seconds"


def test_cannot_express_lists_devices_without_a_model():
    c = parse_netlist("""M1 d g 0 0 nmos
R1 d vdd 1k
Q1 c b e 0 npn
Q2 c b e sub npn
E1 o 0 d 0 2
X1 a b opamp
.end""", "t")
    out = ee.cannot_express(c)
    names = {x.split(" ")[0] for x in out}
    assert "Q2" in names and "E1" in names and not {"M1", "R1", "Q1"} & names, out
    assert any(x.startswith("X1 ") for x in out) or not any(d.name == "X1" for d in c.devices)
    strict = {x.split(" ")[0] for x in ee.cannot_express(c, extend_devices=False)}
    assert {"R1", "Q1", "Q2"} <= strict and "M1" not in strict


# ------------------------------------------------------------------------------------------- the arm
def test_arm_is_registered_and_needs_a_client(monkeypatch, tmp_path):
    from n2s.engineer import loop
    a = loop.ARMS["eeschematic"]
    assert a.needs_model and a.start == "eeschematic"
    for name, x in loop.ARMS.items():                       # needs_model = the old runner condition elsewhere
        if name != "eeschematic":
            assert x.needs_model == (x.start in ("model", "direct") or x.reviewer == "model"), name
    with pytest.raises(ValueError):
        loop.run(BENCH / "ag_605/input.sp", tmp_path / "x", "eeschematic", client=None)
    assert loop.EESCH_OPTS["max_place_iters"] == 10 and loop.EESCH_OPTS["max_wire_iters"] == 20
    monkeypatch.delenv("N2S_JOB_DEADLINE", raising=False)
    assert loop._ee_budget(loop.EESCH_OPTS)["max_seconds"] == loop.EESCH_OPTS["max_seconds"]
    import time
    monkeypatch.setenv("N2S_JOB_DEADLINE", str(time.time() + loop.EESCH_FINISH_S + 100))
    assert 90 <= loop._ee_budget(loop.EESCH_OPTS)["max_seconds"] <= 100
    monkeypatch.setenv("N2S_JOB_DEADLINE", str(time.time() - 5))
    assert loop._ee_budget(loop.EESCH_OPTS)["max_seconds"] == 0.0


@pytest.fixture
def _cell_registry():
    """Cell symbols are a process-wide registry (n2s.realize.CELL_SYMBOLS): restore it after the test."""
    import n2s.realize as RZ
    from n2s.xs import house
    saved = dict(RZ.CELL_SYMBOLS), set(RZ.CELL_NAMES_SIDE), dict(house.CELL_PORT_SPELLING)
    yield
    RZ.CELL_SYMBOLS.clear(), RZ.CELL_SYMBOLS.update(saved[0])
    RZ.CELL_NAMES_SIDE.clear(), RZ.CELL_NAMES_SIDE.update(saved[1])
    house.CELL_PORT_SPELLING.clear(), house.CELL_PORT_SPELLING.update(saved[2])


@pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")
def test_arm_records_every_call_and_checks_the_drawing(tmp_path):
    """The notebook's inverter placement through the arm: every call recorded in the session (model_calls, request /
    reply files), the interface ports ensured, the drawing built and checked by xschem / Netgen: exact."""
    from n2s.engineer.loop import run
    deck = tmp_path / "inv.sp"
    deck.write_text(".subckt inv in out vdd 0\nM1 out in vdd vdd pmos w=1u l=0.09u\n"
                    "M2 out in 0 0 nmos w=1u l=0.09u\n.ends inv\n.end\n", encoding="utf-8")
    r = script(INV_PLACE, modify_rounds=1, identify_rounds=0)
    cl = ScriptedClient(fn=lambda req: r(step_of(req)))
    rec = run(deck, tmp_path / "out", "eeschematic", client=cl, cid="inv", log=lambda *a: None)
    e = rec["eeschematic"]
    assert rec["electrical_ok"] is True and rec["selected"] == 0, rec.get("lvs")
    assert len(rec["model_calls"]) == e["llm_calls"] == len(cl.calls) > 0
    assert {m["kind"] for m in rec["model_calls"]} >= {"ee_place", "ee_optimise", "ee_verify", "ee_wire_identify"}
    assert all(m["ok"] for m in rec["model_calls"]) and "model_cost_usd" in rec and rec["model_failed"] is None
    files = sorted(p.name for p in (tmp_path / "out" / "model").glob("*_request.md"))
    assert len(files) == len(cl.calls) and files[0] == "01_ee_place_request.md"
    assert e["ports_added"] == ["in", "out"] and e["undrawn_devices"] == [] and e["check_passed"]
    assert e["opts"]["max_place_iters"] == 10 and e["opts"]["max_wire_iters"] == 20
    saved = json.loads((tmp_path / "out" / "eeschematic.json").read_text(encoding="utf-8"))
    assert saved["schema"]["componentInstances"] and "M1 out in vdd vdd" in saved["netlist"]
    sch = (tmp_path / "out" / "final" / "inv.sch").read_text(encoding="utf-8")
    assert "n2s_pmos_ee" in sch and "n2s_nmos_ee" in sch          # EEschematic's own FET geometry, house style


def test_arm_unexpressible_device_fails_without_a_call(tmp_path):
    from n2s.engineer.design import run_design
    cl = ScriptedClient(fn=lambda req: "unused")
    rec = run_design(BENCH / "i2n_016/input.sp", tmp_path / "out", "eeschematic", client=cl, cid="i2n_016",
                     log=lambda *a: None)
    assert not cl.calls and rec["electrical_ok"] is False and rec["model_calls"] == []
    assert "X1" in rec["baseline_failed"] and rec["eeschematic"]["cannot_express"]
    assert rec["n_versions"] == 1 and "cannot express" in rec["versions"][0]["error"]


def test_arm_draws_hierarchical_decks_cell_by_cell(tmp_path, _cell_registry):
    """run_design as for the other baselines: leaf cells go through the pipeline (here the model gives no
    placement), cells with subcircuit instances cannot be expressed and make no call."""
    from n2s.engineer.design import run_design
    cl = ScriptedClient(fn=lambda req: "I cannot draw this.")
    deck = BENCH / "cdb_wl_double_tail_sense_amplifier/input.sp"
    rec = run_design(deck, tmp_path / "out", "eeschematic", client=cl, cid="cdb_wl", log=lambda *a: None)
    assert rec["hierarchical"] and rec["electrical_ok"] is False and len(rec["cells"]) == 4
    calls = {}
    for cell in rec["cells"]:
        s = json.loads((tmp_path / "out" / "cells" / cell / "session.json").read_text(encoding="utf-8"))
        calls[cell] = len(s["model_calls"])
        if s["eeschematic"].get("cannot_express"):
            assert calls[cell] == 0 and all("subckt" in x for x in s["eeschematic"]["cannot_express"])
        else:
            assert calls[cell] == 1 and "no placement" in s["baseline_failed"]     # the place call only
    assert calls[rec["top"]] == 0 and sum(calls.values()) == len(cl.calls) == 2
