"""EEschematic on the round-7 harness (n2s.baselines.eeschematic7, scripts/r7/run_eesch.py). Offline: no model call,
scripted model clients only (n2s.model ScriptedClient; the Claude Code client with its process replaced).

1. The notebook OTA replay (tests/test_eeschematic_offline.py's scripted VCoT run) through the model-layer adapter
   gives the same final schema as the round-2 chat path, and every request keeps the original call structure.
2. The Claude Code client gets the images as files for its Read tool, before the prompt, with the neutral system text.
3. A scripted model drives the full runner on two dev decks through the real xschem gate: complete records,
   deliverable drawings in EEschematic's own symbol geometry, the ledger meta; a second run replays every call.
4. An infrastructure failure stops the pipeline and marks the record infra_error; --resume re-runs only that pair.
5. Devices without an EEschematic model fail without a model call; the --max-calls guard; flattened names and K cards
   of hierarchical decks; the generated device symbols of the xschem writer.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s.baselines import eeschematic as ee  # noqa: E402
from n2s.baselines import eeschematic7 as E7  # noqa: E402
from n2s.drawing import DDevice, DPin, Drawing  # noqa: E402
from n2s.io import xschem as XS  # noqa: E402
from n2s.model import CachedClient, LedgerClient, ScriptedClient, read_ledger  # noqa: E402
from n2s.netlist import parse_netlist  # noqa: E402
from n2s.studio import drivers as D  # noqa: E402

BENCH = ROOT / "data/external/r7_bench"
FAKE_PNG = b"\x89PNG\r\n\x1a\n-fake-render"
CODE = {"code_version": "test0000", "git_commit": None, "dirty": False, "claude_version": None}
REQUIRED = ("pair", "arm", "split", "harness", "code_version", "deliverable", "xs_named_ok", "xs_iso", "stable",
            "xs_named_diffs", "gate_error", "df_named", "df_best", "compact", "calls", "calls_cached", "out_tokens",
            "in_tokens", "model_latency_s", "time", "cost_usd_notional", "infra_error", "steps")


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


OFF = _load(ROOT / "tests/test_eeschematic_offline.py", "ee_offline_for_r7")
RUN = _load(ROOT / "scripts/r7/run_eesch.py", "r7_run_eesch")


# ============================================================================================ scripted models
def script_fn(script):
    """ScriptedClient fn from a {step: reply | f(k)} script (k = how often the step was asked, 1-based)."""
    seen = Counter()

    def fn(req):
        step = req.meta["step"]
        seen[step] += 1
        r = script[step]
        return r(seen[step]) if callable(r) else r
    return fn


def comp(t, name, x, y, rot="0", flip="none", value=""):
    return {"typeName": t, "name": name, "value": value, "origin": {"x": x, "y": y}, "rotation": rot, "flip": flip}


# EEschematic placements of two dev decks (the netlists it is shown: normalised names, MXM3 = card XM3):
# ag-52, a cascode stage (XM3 pFET load on XM2 / XM1), and ag-217, a source-degenerated stage (RD, XM1, RS)
PLACES = {
    "MXM3": {"componentInstances": [comp("pFET", "MXM3", 0, 20), comp("nFET", "MXM2", 0, 5),
                                    comp("nFET", "MXM1", 0, -10), comp("VDD", "VDD", 2, 30),
                                    comp("GND", "GND", 2, -25)]},
    "RD": {"componentInstances": [comp("resistor", "RD", 2, 12, rot="90"), comp("nFET", "MXM1", 0, 0),
                                  comp("resistor", "RS", 2, -12, rot="90"), comp("VDD", "VDD", 2, 20),
                                  comp("GND", "GND", 2, -20)]},
}
PAIRS = ("ag-52", "ag-217")


def deck_model(fail=None):
    """A scripted EEschematic model for the two dev decks: their placement, kept by the optimisation, accepted by the
    placement check and the wiring check. `fail` = (netlist marker, step): that step answers an infrastructure error
    for that deck (every attempt)."""
    def fn(req):
        step, text = req.meta["step"], req.messages[0].text
        key = "MXM3" if "MXM3" in text else "RD" if "RD" in text else None
        if step == "place":
            fn.last = key
        if fail and step == fail[1] and fn.last == fail[0]:
            return {"error": "timeout after 900s (process group terminated)"}
        if step in ("place", "optimise"):
            return "Step 4\n```json\n" + json.dumps(PLACES[fn.last], indent=2) + "\n```"
        if step == "optimise_query":
            return '{"sub_circuits": []}'
        if step == "verify":
            return "Every device is aligned; nothing to change."
        if step == "wire_identify":
            return "```python\n[]\n```"
        return "A GOOD drawing keeps the devices aligned."
    fn.last = None
    return fn


def run_main(tmp_path, inner, *extra):
    def factory():
        return LedgerClient(CachedClient(inner, tmp_path / "cache"), tmp_path / "dev" / "eeschematic_ledger.jsonl",
                            "scripted")
    rc = RUN.main(["--split", "dev", "--ids", ",".join(PAIRS), "--jobs", "1", "--out-root", str(tmp_path), *extra],
                  client_factory=factory, code=dict(CODE))
    assert rc == 0
    return [json.loads(x) for x in (tmp_path / "dev" / "eeschematic.jsonl").read_text().splitlines()]


# ============================================================================================ 1. the adapter
def test_ota_replay_through_the_model_layer_gives_the_same_schema(monkeypatch):
    c = parse_netlist(OFF.OTA_NET, "ota")
    fake, chat_calls = OFF.make_fake(OFF.default_script())
    monkeypatch.setattr(ee, "chat", fake)                              # the round-2 path (llm.chat)
    sch0, info0 = ee.run(c, "fake-model", render_fn=lambda s: FAKE_PNG)
    monkeypatch.undo()
    client = ScriptedClient(fn=script_fn(OFF.default_script()))
    adapter = E7.ModelChat(client, key="ota")
    sch1, info1 = ee.run(parse_netlist(OFF.OTA_NET, "ota"), client.model, tag="ota", chat_fn=adapter,
                         render_fn=lambda s: FAKE_PNG)
    assert not info1["errors"] and info1["schema"] == info0["schema"]
    assert [(w.net, w.pts) for w in sch1.wires] == [(w.net, w.pts) for w in sch0.wires]
    assert info1["llm_calls"] == info0["llm_calls"] == len(client.calls) == len(chat_calls)
    assert info1["calls_by_step"] == dict(Counter(w for w, _n, _s in chat_calls))
    assert info1["place_iters"] == 2 and info1["wire_iters"] == 2 and info1["check_passed"]
    # the call structure: one user message, images (bytes) first then the prompt, the step's temperature / max_tokens
    base = E7.sample_base("ota")
    for k, (req, (what, n_img, sid)) in enumerate(zip(client.calls, chat_calls)):
        (m,) = req.messages
        assert m.role == "user" and req.system == E7.CLIENT_SYSTEM and req.json_output is False
        assert req.meta == {"baseline": "eeschematic", "step": what, "call": k} and sid == k
        assert req.sample == base + k + 1 and req.tag == f"ee_{what}:ota"
        if n_img:
            assert [p[0] for p in m.parts] == ["image"] * n_img + ["text"]
            assert all(isinstance(p[1], bytes) for p in m.parts[:-1])
            assert (req.temperature, req.max_tokens) == (1.0, 8000)
        else:
            assert m.parts == [] and m.images == [] and (req.temperature, req.max_tokens) == (0.5, 16000)
        assert str(ROOT) not in m.text and "/tmp" not in m.text            # no path, no clock in a request
    assert [r.meta["step"] for r in client.calls[:3]] == ["place", "optimise_query", "optimise"]
    assert ee._image("place_bad.png") in client.calls[3].messages[0].images  # the released example images
    # identical prompts inside a run are distinct samples; another pair never shares a sample number
    fps = [r.fingerprint() for r in client.calls]
    assert len(set(fps)) == len(fps)
    assert not {r.sample for r in client.calls} & set(range(E7.sample_base("ota2"), E7.sample_base("ota2") + 1000))


def test_claude_code_client_reads_the_images_as_files(monkeypatch):
    from n2s.model import ClaudeCodeClient, providers

    seen = {}

    def fake_run(cmd, prompt, cwd=None, env=None, timeout=None, kill_grace=10.0):
        seen.update(cmd=list(cmd), prompt=prompt, files=sorted(p.name for p in Path(cwd).iterdir()))
        out = {"type": "result", "subtype": "success", "is_error": False, "result": "'''Modify'''", "num_turns": 4,
               "usage": {"input_tokens": 3, "output_tokens": 2, "cache_read_input_tokens": 5,
                         "cache_creation_input_tokens": 7}}
        return 0, json.dumps(out), "", False
    monkeypatch.setattr(providers, "run_process", fake_run)
    chat = E7.ModelChat(ClaudeCodeClient(cli="/opt/claude", max_turns=8), key="p1")
    msg = [{"role": "user", "content": [ee.image_part(FAKE_PNG), ee.image_part(ee._image("place_good.png")),
                                        {"type": "text", "text": "Describe the placement."}]}]
    r = chat("model", msg, temperature=1.0, max_tokens=8000, sample_id=3, tag="p1:verify")
    assert r["text"] == "'''Modify'''" and r["usage"] == {"in": 3, "out": 2}
    cmd, prompt = seen["cmd"], seen["prompt"]
    assert seen["files"] == ["img_01.png", "img_02.png"]
    assert cmd[cmd.index("--system-prompt") + 1] == E7.CLIENT_SYSTEM and cmd[cmd.index("--tools") + 1] == "Read"
    assert int(cmd[cmd.index("--max-turns") + 1]) >= 4                   # every Read, the answer, a spare
    marks = [prompt.index(t) for t in ("img_01.png", "img_02.png", "Describe the placement.")]
    assert marks == sorted(marks) and "open it with the Read tool" in prompt
    assert "ONE JSON object" not in prompt                                # json_output off: their parsers read it
    (rec,) = chat.calls
    assert rec["step"] == "verify" and rec["call"] == 3 and rec["usage"]["cache_read"] == 5 and rec["n_images"] == 2


# ============================================================================================ 3. the runner
def test_runner_two_dev_decks_through_the_gate_and_replay(tmp_path):
    inner = ScriptedClient(fn=deck_model())
    recs = run_main(tmp_path, inner)
    assert [r["pair"] for r in recs] == list(PAIRS) and len(inner.calls) == 14
    for r in recs:
        assert set(REQUIRED) <= set(r), set(REQUIRED) - set(r)
        assert r["arm"] == "eeschematic" and r["harness"] == "run_eesch" and r["code_version"] == "test0000"
        assert r["deliverable"] and r["xs_named_ok"] and r["xs_iso"] and r["stable"] and r["failure"] is None
        assert r["infra_error"] is None and not r.get("error") and r["final_sha_ok"]
        assert r["readback"] == "saved file" and r["df_named"]["DF_X"] is not None and r["df_best"]["matched"]
        assert r["calls"] == r["calls_answered"] == 7 and r["calls_cached"] == 0 and r["calls_infra_failed"] == 0
        assert set(r["steps"]) == {"place", "optimise_query", "optimise", "verify_examples", "verify",
                                   "wire_examples", "wire_identify"}
        assert r["ee"]["check_passed"] and r["ee"]["budget_hit"] is None and r["config"]["max_calls"] == 150
        assert r["config"]["max_place_iters"] == 10 and r["config"]["max_wire_iters"] == 20
        assert r["hierarchy"]["cells_kept"] == 0 and r["unsupported"] == []
        job = tmp_path / "dev" / "eeschematic" / r["pair"]
        assert json.loads((job / "record.json").read_text())["pair"] == r["pair"]
        assert (job / "eeschematic.json").exists() and (job / "final" / "design.sch").exists()
        syms = {p.name for p in (job / "final").glob("n2s_dev_ee_*.sym")}
        assert "n2s_dev_ee_nfet.sym" in syms                               # EEschematic's own symbol geometry
        sch = (job / "final" / "design.sch").read_text()
        assert "{n2s_dev_ee_nfet.sym}" in sch and "n2s_nmos4.sym" not in sch
    assert {p.name for p in (tmp_path / "dev/eeschematic/ag-217/final").glob("*.sym")} == \
        {"n2s_dev_ee_nfet.sym", "n2s_dev_ee_res.sym"}
    led = read_ledger(tmp_path / "dev" / "eeschematic_ledger.jsonl")
    assert len(led) == 14 and all(x["meta"]["baseline"] == "eeschematic" for x in led)
    assert [x["meta"]["call"] for x in led[:7]] == list(range(7)) and led[0]["meta"]["step"] == "place"
    # a second run replays every request from the cache: no new model call
    recs = run_main(tmp_path, inner)
    assert len(inner.calls) == 14 and len(recs) == 4
    for r in recs[2:]:
        assert r["calls"] == r["calls_cached"] == 7 and r["deliverable"]
    assert [r["df_named"]["DF_X"] for r in recs[2:]] == [r["df_named"]["DF_X"] for r in recs[:2]]


def test_infra_error_marks_the_record_and_resume_reruns_it(tmp_path, monkeypatch):
    monkeypatch.setattr(D, "_sleep", lambda s: None)
    inner = ScriptedClient(fn=deck_model(fail=("RD", "verify")))
    recs = run_main(tmp_path, inner)
    bad, good = {r["pair"]: r for r in recs}["ag-217"], {r["pair"]: r for r in recs}["ag-52"]
    assert good["infra_error"] is None and good["deliverable"]
    assert bad["infra_error"].startswith("verify: timeout after 900s")
    assert bad["calls_infra_failed"] == D.INFRA_RETRIES + 1 and bad["calls_answered"] == 4
    assert "wire_identify" not in bad["steps"] and bad["ee"]["llm_failed"] >= 1   # the pipeline stopped there
    asked = [r.meta["step"] for r in inner.calls]
    assert asked.count("verify") == 1 + D.INFRA_RETRIES + 1                 # ag-52 once, ag-217 every attempt
    # --resume: only the pair whose last record is an infrastructure failure is run again
    healthy = ScriptedClient(fn=deck_model())
    recs = run_main(tmp_path, healthy, "--resume")
    assert [r["pair"] for r in recs] == ["ag-52", "ag-217", "ag-217"]
    last = recs[-1]
    assert last["infra_error"] is None and last["deliverable"] and last["calls"] == 7
    assert last["calls_cached"] == 4 and len(healthy.calls) == 3             # answered steps replay from the cache
    assert RUN.resume_done(tmp_path / "dev" / "eeschematic.jsonl", "test0000") == set(PAIRS)


# ============================================================================================ 5. coverage and guards
def test_unsupported_devices_fail_without_a_model_call(tmp_path):
    inner = ScriptedClient(fn=deck_model())
    rec = RUN.run_pair("ar-10", "dev", tmp_path, lambda: inner, code=dict(CODE))
    assert inner.calls == [] and rec["calls"] == 0 and rec["deliverable"] is False and rec["infra_error"] is None
    assert rec["unsupported"] == ["G1 (vccs: no EEschematic device model)"]
    assert rec["failure"].startswith("unsupported devices") and rec["df_named"] is None
    assert ee.cannot_express(parse_netlist("M1 d g s b nmos\nR1 d g 1k\nQ1 c b e npn\n", "t")) == []
    assert ee.cannot_express(parse_netlist("R1 d g 1k\n", "t"), extend_devices=False) == \
        ["R1 (res: not modelled by the release; extension off)"]


def test_max_calls_guard_is_recorded(tmp_path):
    inner = ScriptedClient(fn=deck_model())
    rec = RUN.run_pair("ag-52", "dev", tmp_path, lambda: inner, code=dict(CODE), max_calls=3)
    assert len(inner.calls) == 3 and rec["calls"] == 3 and rec["budget_hit"] == "max_llm_calls"
    assert rec["config"]["max_calls"] == 3 and rec["infra_error"] is None
    assert any("max_llm_calls" in e for e in rec["ee"]["errors"]) and rec["xs_named_ok"] is not None


def test_flattened_names_and_scoped_couplings():
    from n2s.bench7 import load_design

    assert E7.flat_card_name("X1.LP", "ind") == "LX1.LP" and E7.flat_card_name("X1.XM10", "nmos") == "X1.XM10"
    assert E7.flat_card_name("XM3", "nmos") == "XM3" and E7.flat_card_name("X1.X2.R1", "res") == "RX1.X2.R1"
    assert E7.flat_card_name("R1", "res") == "R1"
    deck = (BENCH / "ag-591" / "input.sp").read_text()                     # an inductor pair coupled inside X1
    top, flat = load_design(deck, "ag-591", flatten=False), load_design(deck, "ag-591", flatten=True)
    dr = Drawing(name="t")
    dr.devices["M1"] = DDevice("M1", "nmos", x=0, y=0, pins={"d": DPin("d", 0, 0, "a")}, bbox=(0, 0, 40, 60))
    names = E7.scoped_couplings(top, flat, dr, {"X1.LP": "LX1.LP", "X1.LS": "LX1.LS"})
    assert names == ["X1.K1"] and dr.couplings[0].inductors == ["LX1.LP", "LX1.LS"]
    assert dr.couplings[0].y > 60                                           # below the drawing
    assert E7.scoped_couplings(top, flat, dr, {}) == []                     # already there


def grid_model():
    """A scripted EEschematic model that places any netlist it is shown in one column (no correction asked)."""
    def place(net):
        comps, y = [], 40
        for line in net.splitlines():
            t = line.split()
            if not t or t[0][0] in "*." or t[0][0] in "Vv":
                continue
            if t[0][0] in "Mm":
                typ = "pFET" if "pfet" in line.lower() else "nFET"
                comps.append(comp(typ, t[0], 0, y))
            else:
                typ = {"R": "resistor", "C": "capacitor", "L": "inductor"}.get(t[0][0].upper(), "resistor")
                comps.append(comp(typ, t[0], 2, y, rot="90"))
            y -= 25
        return {"componentInstances": comps + [comp("VDD", "VDD", 0, 70), comp("GND", "GND", 0, y - 10)]}

    def fn(req):
        step, text = req.meta["step"], req.messages[0].text
        if step == "place":
            fn.p = place(text.split("\nuser: ", 1)[1])
        if step in ("place", "optimise"):
            return "```json\n" + json.dumps(fn.p) + "\n```"
        return "```python\n[]\n```" if step == "wire_identify" else "Fine."
    return fn


def test_hierarchical_deck_is_drawn_flat_through_the_gate(tmp_path):
    """ag-591: X1 (a transformer sub-circuit with a K card) is flattened; its inductors get their element letter, its
    K card is completed below the drawing, the gate runs without an error and the record says what was flattened."""
    inner = ScriptedClient(fn=grid_model())
    rec = RUN.run_pair("ag-591", "dev", tmp_path, lambda: inner, code=dict(CODE))
    assert not rec.get("error") and rec["gate_error"] is None and rec["calls"] == len(inner.calls) > 0
    assert rec["hierarchy"]["hierarchical"] and rec["hierarchy"]["flattened"] == ["X1"]
    assert rec["hierarchy"]["cells_kept"] == 0 and rec["hierarchy"]["n_devices_flat"] == 18
    assert rec["renamed"] == {"X1.LP": "LX1.LP", "X1.LS": "LX1.LS"} and rec["couplings_flattened"] == ["X1.K1"]
    assert rec["cells"]["xfmr"]["unused"] is True                            # the gate's own cell, not drawn by EE
    sch = (tmp_path / "dev/eeschematic/ag-591/v0/design.sch").read_text()
    assert "name=LX1.LP" in sch and "name=X1.K1" in sch and "{n2s_dev_ee_ind.sym}" in sch
    assert rec["df_identity_devices"] == 16                                  # the top-level devices only


def test_generated_device_symbols_in_the_writer():
    syms = E7.xschem_symbols()
    assert set(syms) == set(E7.CLASSES) and syms["nfet"].file == "n2s_dev_ee_nfet.sym"
    assert dict((r, (x, y)) for r, x, y in syms["nfet"].pins) == {"d": (50, 0), "g": (0, 50), "s": (50, 100),
                                                                  "b": (50, 50)}
    assert XS.house_symbol("n2s_dev_ee_nfet.sym") is syms["nfet"]
    assert XS.register_device_symbol(syms["nfet"]) is syms["nfet"]        # idempotent
    with pytest.raises(ValueError):
        XS.register_device_symbol(XS.device_symbol("n2s_dev_ee_nfet.sym", "nmos", syms["pfet"].pins, 1, 1))
    with pytest.raises(ValueError):
        XS.device_symbol("ee_nfet.sym", "nmos", syms["nfet"].pins, 1, 1)
    # offered only to a device that names it: an engine nmos keeps the house symbol
    pins = {r: DPin(r, 100 + x, 200 + y, "") for r, x, y in syms["nfet"].pins}
    d = DDevice("M1", "nmos", x=100, y=200, pins=pins, symbol="n2s_dev_ee_nfet.sym")
    assert XS.solve_placement(d).sym == "n2s_dev_ee_nfet.sym"
    house = XS.HOUSE["n2s_nmos4.sym"]
    d2 = DDevice("M2", "nmos", x=0, y=0, pins={r: DPin(r, x, y, "") for r, x, y in house.pins}, symbol="nmos4")
    assert XS.solve_placement(d2).sym == "n2s_nmos4.sym"
    assert "n2s_kind=nmos" in XS.house_symbol_text("n2s_dev_ee_nfet.sym")
