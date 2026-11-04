"""Offline rescoring must neither call HTTP nor poison subsequent client tests."""
import importlib
import inspect
import io
import json
from pathlib import Path

import pytest

from n2s import llm
from n2s.netlist import parse_netlist


def _rescore_module():
    return importlib.import_module("rescore_readback")


def _cached_run(tmp_path, *, hit):
    module = _rescore_module()
    source = parse_netlist("R1 a 0 1k\n", "c", profile="r3")
    run = tmp_path / "run"
    (run / "artifacts").mkdir(parents=True)
    png = b"cached image bytes; never sent to a service"
    (run / "artifacts/c__rules__rules.png").write_bytes(png)
    (run / "evals.jsonl").write_text(json.dumps({"key": ["vrt", "c", "rules", "reader"]}) + "\n")
    cache = tmp_path / "cache"
    if hit:
        messages = [{"role": "user", "content": [{"type": "text", "text": module.READ_PROMPT}, llm.image_part(png)]}]
        key = llm._key("reader", messages, module.READ_PARAMS, 0)
        entry = cache / key[:2] / f"{key}.json"
        entry.parent.mkdir(parents=True)
        entry.write_text(json.dumps({"text": "```spice\nR1 a 0 1k\n```", "usage": {"in": 1, "out": 2}}))
    return module, run, cache, source


def test_import_then_mocked_http_call_retains_the_real_client(monkeypatch, tmp_path):
    original = llm._call
    importlib.reload(_rescore_module())
    assert llm._call is original
    calls = []
    payload = {"model": "deepseek-flash", "choices": [{"message": {"content": "{}"}}],
               "usage": {"prompt_tokens": 1, "completion_tokens": 2}}
    monkeypatch.setattr(llm, "_endpoint", lambda model: ("https://example.invalid/chat", "test-key"))
    monkeypatch.setattr(llm, "LEDGER", tmp_path / "ledger.jsonl")
    monkeypatch.setattr(llm, "CACHE_DIR", tmp_path / "cache")

    def mocked_http(*args, **kwargs):
        calls.append(1)
        return io.BytesIO(json.dumps(payload).encode())

    monkeypatch.setattr(llm.urllib.request, "urlopen", mocked_http)
    result = llm.chat("deepseek-flash", [], use_cache=False, retries=1)
    assert calls == [1]
    assert result["usage"] == {"in": 1, "out": 2}


def test_cache_miss_yield_and_close_restore_client_immediately(tmp_path):
    module, run, cache, source = _cached_run(tmp_path, hit=False)
    original = llm._call
    records = module.rescore(run, {"c": source}, "unused", cache_dir=cache)
    assert llm._call is original
    assert next(records)["cache_miss"] is True
    assert llm._call is original  # the paused generator owns no global patch
    records.close()
    assert llm._call is original


def test_actual_rescore_blocks_unexpected_client_call_and_restores_on_error(monkeypatch, tmp_path):
    module, run, cache, source = _cached_run(tmp_path, hit=True)
    original = llm._call
    http = []
    monkeypatch.setattr(llm, "CACHE_DIR", tmp_path / "client-cache")
    monkeypatch.setattr(llm.urllib.request, "urlopen", lambda *a, **k: http.append(1))

    def unexpected_api(*args, **kwargs):
        return llm.chat("reader", [], use_cache=False)

    monkeypatch.setattr(module, "score_reading", unexpected_api)
    with pytest.raises(RuntimeError, match="offline: rescore_readback"):
        list(module.rescore(run, {"c": source}, "unused", cache_dir=cache))
    assert llm._call is original
    assert http == []


def test_cli_replays_cached_record_offline_and_restores_client(monkeypatch, tmp_path):
    module, run, cache, source = _cached_run(tmp_path, hit=True)
    import run_bench
    monkeypatch.setattr(run_bench, "load_set", lambda *args: [{"id": "c", "circuit": source}])
    http = []
    monkeypatch.setattr(llm.urllib.request, "urlopen", lambda *a, **k: http.append(1))
    original = llm._call
    output = tmp_path / "rescored.jsonl"
    assert module.main(["--run", str(run), "--cache", str(cache), "--out", str(output)]) == 0
    record = json.loads(output.read_text())
    assert record["vrt_exact"] is True and record["multiplicity"] == 1
    assert llm._call is original and http == []


def test_cli_blocks_unexpected_client_call_during_input_loading(monkeypatch, tmp_path):
    module = _rescore_module()
    import run_bench
    original = llm._call
    http = []
    monkeypatch.setattr(llm, "CACHE_DIR", tmp_path / "client-cache")
    monkeypatch.setattr(llm.urllib.request, "urlopen", lambda *a, **k: http.append(1))
    monkeypatch.setattr(run_bench, "load_set", lambda *args: llm.chat("reader", [], use_cache=False))
    with pytest.raises(RuntimeError, match="offline: rescore_readback"):
        module.main(["--run", str(tmp_path), "--out", str(tmp_path / "never.jsonl")])
    assert llm._call is original and http == []


def test_oracle_fixture_restores_client_even_when_setup_raises(monkeypatch):
    from tests.round3 import test_EVALA_oracles as oracle
    from n2s import agent
    original = llm._call

    def interrupted(*args, **kwargs):
        with pytest.raises(RuntimeError, match="offline"):
            llm._call()
        raise RuntimeError("fixture setup interrupted")

    monkeypatch.setattr(agent, "realize_intent", interrupted)
    with pytest.raises(RuntimeError, match="fixture setup interrupted"):
        inspect.unwrap(oracle.amp_drawing)()
    assert llm._call is original
