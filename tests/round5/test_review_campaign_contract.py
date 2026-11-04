"""An absent real native tool cannot turn a generated drawing into a batch pass."""
import json
import os
from pathlib import Path
import subprocess
import sys

from n2s.align_inputs import prepare_pair


ROOT = Path(__file__).resolve().parents[2]


def test_missing_native_executable_fails_batch_even_when_generation_succeeds(tmp_path):
    src = tmp_path / "source"
    src.mkdir()
    (src / "fixture.sp").write_text(
        ".subckt CELL vin vout\nR1 vin vout 1k\nR2 vout 0 2k\n.ends CELL\n")
    meta = prepare_pair(src, {"id": "fixture", "primary_netlist": "fixture.sp", "images": []},
                        tmp_path / "prepared", decision={"source_file": "fixture.sp", "top": "CELL",
                        "scope": "declared_dut", "official_match_status": "unreviewed",
                        "official_match_notes": []})
    assert meta["input_status"] == "parsed"
    manifest = tmp_path / "inputs.json"
    manifest.write_text(json.dumps({"pairs": [meta]}))
    proc_env = dict(os.environ, N2S_XSCHEM=str(tmp_path / "missing-xschem"))
    result = subprocess.run([sys.executable, str(ROOT / "scripts/run_align_review.py"),
                             "--inputs", str(manifest), "--out", str(tmp_path / "run"),
                             "--target", "1", "--max-seconds", "30", "--workers", "1"],
                            cwd=ROOT, env=proc_env, text=True, capture_output=True, timeout=90)
    record = json.loads((tmp_path / "run/RUN_MANIFEST.json").read_text())
    pair = record["pairs"][0]
    assert pair["generation"]["status"] == "passed", (pair, result.stdout, result.stderr)
    assert pair["native_extraction"]["native"]["status"] in ("failed", "unavailable")
    assert pair["pipeline_status"] == "failed"
    assert record["summary"] == {"passed": 0, "failed": 1, "blocked": 0}
    assert result.returncode == 1

    # Continuing an already saved selection must retain the separate axes too:
    # missing xschem fails the pipeline, while the real presentation still passes.
    resumed = subprocess.run([sys.executable, str(ROOT / "scripts/resume_align_review_artifact.py"),
                              "--record", str(tmp_path / "run/fixture/record.json"),
                              "--inputs", str(manifest), "--out", str(tmp_path / "continued")],
                             cwd=ROOT, env=proc_env, text=True, capture_output=True, timeout=90)
    continued = json.loads((tmp_path / "continued/fixture/record.json").read_text())
    assert resumed.returncode == 1, (resumed.stdout, resumed.stderr)
    assert continued["pipeline_status"] == "failed"
    assert continued["generation"]["status"] == "passed"
    assert continued["presentation"]["status"] == "passed"
    assert continued["native_extraction"]["native"]["status"] in ("failed", "unavailable")
    assert continued["continuation"]["original_generation"] == pair["generation"]
    assert continued["continuation"]["search_repeated"] is False
    assert Path(continued["artifacts"]["selected_drawio"]).read_bytes() == Path(
        pair["artifacts"]["selected_drawio"]).read_bytes()
