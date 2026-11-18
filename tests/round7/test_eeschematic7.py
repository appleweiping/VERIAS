"""EEschematic on the round-7 harness (n2s.baselines.eeschematic7, scripts/r7/run_eesch.py). Offline: no model call,
scripted model clients only (n2s.model ScriptedClient; the Claude Code client with its process replaced).

1. The notebook OTA replay (tests/test_eeschematic_offline.py's scripted VCoT run) through the model-layer adapter
   gives the same final schema as the round-2 chat path, and every request keeps the original call structure.
2. The Claude Code client gets the images as files for its Read tool, before the prompt, with the neutral system text.
3. A scripted model drives the full runner on two dev decks through the real xschem gate: complete records,
   deliverable drawings in EEschematic's own symbol geometry, the ledger meta; a second run replays every call.
4. An infrastructure failure stops the pipeline and marks the record infra_error; --resume re-runs only that pair;
   a model outcome (Claude Code's error_max_turns) is the model's failure, not infrastructure; a failed render stops
   the pipeline as infrastructure.
5. Devices without an EEschematic model (and I sources) fail without a model call; the --max-calls guard and the
   matched-budget arm; an explicit pair selection; flattened names and K cards of hierarchical decks (a correct flat
   drawing is deliverable, drawn flat by the gate); the generated device symbols of the xschem writer.
6. No repair of EEschematic's drawing (review regressions): a port stub never closes a net EEschematic left open,
   duplicate glyphs are reported, a wrong device type is staged and reported, pins stay at EEschematic's terminals.
7. analyze7's hierarchy, device-scope, scored-device and cost tables on the arm's records.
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
                typ = "pFET" if t[-1].lower() in ("pmos", "pfet") else "nFET"   # EEschematic's netlist: ... PMOS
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
    # a flat drawing instantiates no cell: the gate writes it flat (no engine-drawn cell schematic, no cell K card)
    assert rec["cells"] is None and rec["couplings_added"] == ["X1.K1"] and rec["couplings_gate"] == []
    job = tmp_path / "dev/eeschematic/ag-591"
    assert not list(job.glob("v0/xfmr.*"))
    sch = (job / "v0/design.sch").read_text()
    assert "name=LX1.LP" in sch and "name=X1.K1" in sch and "{n2s_dev_ee_ind.sym}" in sch
    assert rec["df_identity_devices"] == 16                                  # the top-level devices only
    assert rec["hierarchical_flat"] and rec["df_scope"] == {"n_cand": 18, "n_ref": 17, "n_common": 16,
                                                            "coverage_ref": round(16 / 17, 4),
                                                            "coverage_drawn": round(16 / 18, 4)}
    assert rec["device_scope"] == "extension" and not rec["ee"]["kind_mismatches"]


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


# ============================================================================================ 6. no repair (review)
def _split_net_drawing(end_x):
    """Deck OUT = R1.n = R2.p; EEschematic's glyphs R1 (x 0..80) and R2 (x 200..280) and one OUT wire from R2.p that
    stops at end_x (80: it reaches R1.n; 100 / 110: a corrected path that stops short), labelled as to_drawing does."""
    from n2s.drawing import DWire

    def res(name, x, pn, nn):
        return DDevice(name, "res", x=x, y=0, pins={"p": DPin("p", x, 8, pn), "n": DPin("n", x + 80, 8, nn)},
                       bbox=(x, 0, x + 80, 16), params={"value": "1k"}, symbol="n2s_dev_ee_res.sym")
    dr = Drawing(name="t", unit=10.0)
    dr.devices["R1"] = res("R1", 0, "A", "OUT")
    dr.devices["R2"] = res("R2", 200, "OUT", "B")
    dr.wires = [DWire("", [(200, 8), (end_x, 8)])]
    E7.label_wires(dr)
    return dr


SPLIT_DECK = ".subckt dut A B OUT\nR1 A OUT 1k\nR2 OUT B 1k\n.ends dut\n.end\n"


@pytest.mark.parametrize("end_x,ok", [(110, False), (100, False), (80, True)])
def test_port_stub_never_closes_a_net_eeschematic_left_open(tmp_path, end_x, ok):
    """Both pieces of a split net carry the net's label after to_drawing, so engine7's own label check would let a
    port stub run from R1.n onto the dangling OUT wire and join the pieces (a failed drawing passing the gate);
    place_ports' connectivity guard takes a stub that stays in its pin's own group, and the gate reports the split."""
    import copy

    from n2s.engine7 import ensure_ports
    from n2s.studio.session import Session

    E7.xschem_symbols()
    dr = _split_net_drawing(end_x)
    assert [w.net for w in dr.wires] == ["OUT"]
    if not ok:
        unguarded = copy.deepcopy(dr)
        ensure_ports(unguarded, ["A", "B", "OUT"])
        assert [(80, 8), (110.0, 8.0)] in [w.pts for w in unguarded.wires]      # the joining stub (the defect)
        g = E7.Groups(dr)
        assert not g.only_own(("P", "R1", "n"), (80, 8), (110.0, 8.0), "OUT")
    s = Session(SPLIT_DECK, tmp_path / "s", "t", render=False)
    assert E7.place_ports(dr, ["A", "B", "OUT"]) == ["A", "B", "OUT"]
    v = s.from_drawing(dr, tag="ee", parent=None, source="baseline")
    assert v.checks.get("error") is None and v.deliverable is ok, v.checks
    if not ok:
        assert any("source net OUT is split" in x for x in v.checks["diffs"])


def _fixed_model(place, replies=None):
    """A scripted EEschematic model with one fixed placement (kept by the optimisation, accepted by both checks);
    replies {step: reply} override steps."""
    def fn(req):
        step = req.meta["step"]
        if replies and step in replies:
            return replies[step]
        if step in ("place", "optimise"):
            return "```json\n" + json.dumps(place) + "\n```"
        if step == "optimise_query":
            return '{"sub_circuits": []}'
        return "```python\n[]\n```" if step == "wire_identify" else "Every device is aligned."
    return fn


def _ag52(mutate):
    import copy

    p = copy.deepcopy(PLACES["MXM3"])
    mutate(p["componentInstances"])
    return p


@pytest.mark.parametrize("extra", [comp("pFET", "MXM3", 30, 20), comp("pFET", "XM3", 30, 20)])
def test_duplicate_glyphs_are_reported_not_dropped(tmp_path, extra):
    """Two glyphs of one deck device (the same name twice, or 'MXM3' and 'XM3'): the drawing keeps both, the extra
    one as XM3~ee1, and the gate reports it - the delivered file never silently loses a glyph EEschematic drew."""
    place = _ag52(lambda cs: cs.insert(0, extra))
    inner = ScriptedClient(fn=_fixed_model(place))
    rec = RUN.run_pair("ag-52", "dev", tmp_path, lambda: inner, code=dict(CODE))
    assert rec["deliverable"] is False and rec["gate_error"] is None and rec["ee"]["duplicate_devices"] == {"XM3": 2}
    assert any("XM3~ee1" in x for x in rec["xs_named_diffs"]) and "more than once" in rec["failure"]
    job = tmp_path / "dev/eeschematic/ag-52"
    names = json.loads((job / "v0/drawing.json").read_text())["devices"]
    names = sorted(d["name"] for d in (names if isinstance(names, list) else names.values()))
    assert names == ["XM1", "XM2", "XM3", "XM3~ee1"] and not (job / "final").exists()


def test_a_wrong_device_type_is_staged_and_reported(tmp_path):
    """The model types the PMOS load as nFET: the device is written as EEschematic drew it (an nFET glyph, no deck
    attributes), so the gate stages the file and reports the device type instead of failing to write it."""
    place = _ag52(lambda cs: cs[0].update(typeName="nFET"))
    rec = RUN.run_pair("ag-52", "dev", tmp_path, lambda: ScriptedClient(fn=_fixed_model(place)), code=dict(CODE))
    assert rec["gate_error"] is None and rec["deliverable"] is False and rec["df_named"] is not None
    assert rec["ee"]["kind_mismatches"] == ["XM3: deck pmos, drawn nmos"]
    assert "XM3: kind pmos drawn as nmos" in rec["xs_named_diffs"] and "another device type" in rec["failure"]
    # the scripted grid model types the deck's PMOS correctly (EEschematic's netlist says PMOS, not pfet)
    rec = RUN.run_pair("ag-52", "dev", tmp_path / "g", lambda: ScriptedClient(fn=grid_model()), code=dict(CODE))
    assert rec["gate_error"] is None and rec["ee"]["kind_mismatches"] == []


def test_pins_stay_at_eeschematic_terminals(tmp_path):
    """Every pin of the delivered file (read back) is where EEschematic's own terminal table puts it (x10, y down)."""
    from n2s.bench7 import load_design

    run_main(tmp_path, ScriptedClient(fn=deck_model()))
    for pid in PAIRS:
        job = tmp_path / "dev/eeschematic" / pid
        ej = json.loads((job / "eeschematic.json").read_text())
        ctx = ee.normalize(load_design((BENCH / pid / "input.sp").read_text(), pid, flatten=True))
        nodes, _ = ee.get_device_info(ej["schema"]["componentInstances"], ctx.ext_kind)
        dr = XS.read_xschem(job / "final/design.sch", extra_dirs=[job / "final"])
        n = 0
        for key, (x, y, *_e) in nodes.items():
            dev = ctx.orig_dev(key.split("_", 1)[1])
            if dev not in dr.devices:                                     # supply / ground / port glyphs
                continue
            assert (x * 10, -y * 10) in [(q.x, q.y) for q in dr.devices[dev].pins.values()], (pid, key)
            n += 1
        assert n == sum(len(d.pins) for d in dr.devices.values()) > 0


# ============================================================================================ 4. model / harness
def test_max_turns_is_the_models_failure_not_infrastructure(tmp_path, monkeypatch):
    """Claude Code's error_max_turns (the model spent its turns without answering) is answered, not retried: the
    step fails, the pipeline goes on, the record carries no infra_error (a CLI timeout stays infrastructure)."""
    monkeypatch.setattr(D, "_sleep", lambda s: None)
    inner = ScriptedClient(fn=_fixed_model(PLACES["MXM3"], {"verify": {"error": "claude CLI: error_max_turns rc=1 "}}))
    rec = RUN.run_pair("ag-52", "dev", tmp_path, lambda: inner, code=dict(CODE))
    asked = [r.meta["step"] for r in inner.calls]
    assert asked.count("verify") == 1 and rec["infra_error"] is None and rec["calls_infra_failed"] == 0
    assert rec["calls"] == rec["calls_answered"] == len(asked) == 7 and "wire_identify" in rec["steps"]
    assert rec["ee"]["llm_failed"] == 1 and any("ModelFailure" in e for e in rec["ee"]["errors"])
    assert rec["deliverable"]
    led = json.loads((tmp_path / "dev/eeschematic/ag-52/record.json").read_text())
    assert led["ee"]["calls_by_step"]["verify"] == 1


def test_a_failed_render_stops_the_pipeline_as_infrastructure(tmp_path):
    assert E7.render_check() is None
    inner = ScriptedClient(fn=deck_model())
    deck = (BENCH / "ag-52" / "input.sp").read_text()

    def boom(_sch):
        raise OSError("renderer gone")
    res = E7.run(deck, tmp_path / "r", inner, "ag-52", render=False, render_fn=boom)
    assert res["infra_error"].startswith("render: OSError: renderer gone")
    assert [r.meta["step"] for r in inner.calls] == ["place", "optimise_query", "optimise"]   # nothing sent after
    assert res["ee"]["render_errors"] >= 1


def test_a_pair_selection_is_required(tmp_path):
    with pytest.raises(ValueError, match="no pairs selected"):
        RUN.select_ids("dev")
    assert RUN.main(["--split", "dev", "--out-root", str(tmp_path)], client_factory=lambda: None,
                    code=dict(CODE)) == 2


def test_matched_budget_arm_replays_the_full_run(tmp_path):
    """--max-calls 5 is its own arm (eeschematic+calls5); after the full run it replays its calls from the cache."""
    inner = ScriptedClient(fn=deck_model())
    run_main(tmp_path, inner)
    assert RUN.arm_label(150) == "eeschematic" and RUN.arm_label(5) == "eeschematic+calls5"
    rc = RUN.main(["--split", "dev", "--ids", ",".join(PAIRS), "--jobs", "1", "--out-root", str(tmp_path),
                   "--max-calls", "5"], client_factory=lambda: LedgerClient(
                       CachedClient(inner, tmp_path / "cache"), tmp_path / "dev" / "x_ledger.jsonl", "scripted"),
                   code=dict(CODE))
    assert rc == 0 and len(inner.calls) == 14                                # nothing new was asked
    recs = [json.loads(x) for x in (tmp_path / "dev" / "eeschematic+calls5.jsonl").read_text().splitlines()]
    assert [r["arm"] for r in recs] == ["eeschematic+calls5"] * 2
    for r in recs:
        assert r["calls"] == r["calls_cached"] == 5 and r["budget_hit"] == "max_llm_calls"
        assert r["config"]["max_calls"] == 5 and (tmp_path / "dev/eeschematic+calls5" / r["pair"]).is_dir()


def pair_model():
    """deck_model without shared state (the pair comes from the request tag): safe with --jobs 2."""
    def fn(req):
        step = req.meta["step"]
        key = "MXM3" if req.tag.endswith(":ag-52") else "RD"
        if step in ("place", "optimise"):
            return "```json\n" + json.dumps(PLACES[key]) + "\n```"
        if step == "optimise_query":
            return '{"sub_circuits": []}'
        return "```python\n[]\n```" if step == "wire_identify" else "Every device is aligned."
    return fn


def test_two_jobs_give_the_same_records(tmp_path):
    one = run_main(tmp_path / "j1", ScriptedClient(fn=pair_model()), "--jobs", "1")
    two = run_main(tmp_path / "j2", ScriptedClient(fn=pair_model()), "--jobs", "2")
    key = lambda r: (r["pair"], r["deliverable"], r["calls"], r["df_named"]["DF_X"], r["sha"])  # noqa: E731
    assert sorted(map(key, one)) == sorted(map(key, two)) and all(r["deliverable"] for r in two)


def test_correct_flat_drawing_of_a_hierarchical_deck_is_deliverable(tmp_path):
    """The engine's flat drawing of ag-591 through the arm's tail (flattened names, sub-circuit K cards, ports, the
    gate) is deliverable: name-bound with the flattened, renamed inductors and the X1.K1 annotation, isomorphic."""
    from n2s.bench7 import load_design
    from n2s.engine7 import realize_plan
    from n2s.studio.session import Session

    deck = (BENCH / "ag-591" / "input.sp").read_text()
    flat = load_design(deck, "ag-591", flatten=True)
    dr = realize_plan(flat, {}, time_limit=5.0).drawing
    dr.couplings = []                                   # EEschematic draws no coupling
    devs, renamed = {}, {}
    for n, d in dr.devices.items():
        d.name = E7.flat_card_name(n, d.kind)
        if d.name != n:
            renamed[n] = d.name
        devs[d.name] = d
    dr.devices = devs
    s = Session(deck, tmp_path / "s", "ag-591", render=False)
    E7.place_ports(dr, list(s.circuit.ports or []))
    assert E7.scoped_couplings(s.circuit, flat, dr, renamed) == ["X1.K1"]
    v = s.from_drawing(dr, tag="flat", parent=None, source="baseline")
    assert v.deliverable and v.checks["named_ok"] and v.checks["iso"] and v.checks["stable"], v.checks
    assert "cells" not in v.metrics and not list(Path(v.dir).glob("xfmr.*"))
    assert "name=X1.K1" in Path(v.sch).read_text() and renamed == {"X1.LP": "LX1.LP", "X1.LS": "LX1.LS"}


def test_i_sources_are_not_expressible():
    c = parse_netlist("M1 d g 0 0 nmos\nI1 vdd d 1u\n", "t")
    assert ee.cannot_express(c) == [f"I1 (isrc: {ee.ISRC_REASON})"] and ee.cannot_express(c, isrc=True) == []


# ============================================================================================ 7. analyze7
def test_analyze7_tables_for_the_arm(tmp_path, monkeypatch, capsys):
    an = _load(ROOT / "scripts/r7/analyze7.py", "r7_analyze7_ee")
    inner = ScriptedClient(fn=deck_model())
    run_main(tmp_path, inner)
    run_main(tmp_path, inner)                                                # a re-run of both pairs
    out = tmp_path / "t.md"
    monkeypatch.setattr(sys, "argv", ["analyze7", "--split", "dev", "--arms", "eeschematic", "--root", str(tmp_path),
                                      "--out", str(out)])
    assert an.main() == 0
    txt = out.read_text()
    assert "## By hierarchy" in txt and "| flat | eeschematic | 2 |" in txt
    assert "## By EEschematic device scope" in txt and "| extension | eeschematic | 1 |" in txt
    assert "| release | eeschematic | 1 |" in txt
    assert "| all | eeschematic | 2 | 1.000 | 1.000 |" in txt                  # every drawn device scored
    assert "| eeschematic | 2 | 7.0 | 7.0 | 0.0 | 0.0 | 0.0 | 0 | 0 | 2 |" in txt              # 2 re-runs


# ============================================================================================ merge review (r7-llm)
_SEED_PROBE = r"""
import json, sys
sys.path.insert(0, sys.argv[1] + "/src")
sys.path.insert(0, sys.argv[1] + "/tests/round7")
import test_eeschematic7 as T
from n2s.baselines import eeschematic as ee
from n2s.baselines import eeschematic7 as E7
from n2s.model import ScriptedClient
from n2s.netlist import parse_netlist
k = lambda inst: {"prop": {"terminalName": "D", "instanceName": inst}}
wires = [{"startLocation": k("MA"), "endLocation": k("MB"), "relativePaths": [{"direction": "h", "length": 100}]}]
devs = [{"device": n, "min_x": x, "max_x": x + 10, "min_y": 0, "max_y": 10}
        for n, x in [("MXMc2", 20), ("MXMc1", 40), ("R3", 60), ("C10", 75)]]
ov = ee.check_segment_device_overlap(wires, [[ee._key(k("MA")), 0, 5]], [], devs)
client = ScriptedClient(fn=T.script_fn(T.OFF.default_script()))
ee.run(parse_netlist(T.OFF.OTA_NET, "ota"), client.model, tag="ota", chat_fn=E7.ModelChat(client, key="ota"),
       render_fn=lambda s: T.FAKE_PNG)
print(json.dumps({"overlap": ov, "fingerprints": [r.fingerprint() for r in client.calls]}))
"""


def test_eeschematic_prompts_do_not_depend_on_the_hash_seed():
    """Merge review finding 3: the wire_correct prompt formatted a Python set ("overlap device {'MXMc1', 'MXMc2'}"),
    whose order follows PYTHONHASHSEED, so a re-run (--resume) under another seed missed the replay cache from the
    first such call on. The set is written sorted; every request of the scripted notebook OTA run is the same under
    three seeds."""
    import os
    import subprocess

    outs = []
    for seed in ("0", "1", "4"):
        env = {**os.environ, "PYTHONHASHSEED": seed}
        p = subprocess.run([sys.executable, "-c", _SEED_PROBE, str(ROOT)], env=env, capture_output=True, text=True,
                           timeout=300)
        assert p.returncode == 0, p.stderr[-2000:]
        outs.append(json.loads(p.stdout.strip().splitlines()[-1]))
    assert outs[0]["overlap"] == ["Wire start from terminal D_MA, end at terminal D_MB overlap device "
                                  "{'C10', 'MXMc1', 'MXMc2', 'R3'}"]
    assert len(outs[0]["fingerprints"]) > 10
    assert all(o == outs[0] for o in outs[1:])
