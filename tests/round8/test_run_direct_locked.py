"""run_direct on the locked splits (round 8, before the freeze tag): refused without --i-am-frozen; with it, the pairs
are selected as run_eesch.select_ids selects them (test: only test_llm pairs; unknown pairs are an error)."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "r7"))
import run_direct  # noqa: E402
import run_eesch  # noqa: E402


def test_locked_splits_are_refused_without_the_freeze_flag(capsys):
    for split in ("test", "core40"):
        assert run_direct.main(["--split", split, "--ids", "x"]) == 2
        assert "locked until the freeze" in capsys.readouterr().out


def test_frozen_runs_select_like_the_other_harnesses():
    subs = json.loads((ROOT / "data/r7_bench/TEST_SUBSETS.json").read_text())
    assert run_eesch.select_ids("test", subset="test_llm", frozen=True) == subs["test_llm"]
    man = json.loads((ROOT / "data/r7_bench/manifest.json").read_text())["pairs"]
    outside = next(r["id"] for r in man if r["split"] == "test" and r["id"] not in set(subs["test_llm"]))
    with pytest.raises(ValueError):
        run_direct.main(["--split", "test", "--i-am-frozen", "--allow-dirty", "--ids", outside])
    with pytest.raises(ValueError):
        run_direct.main(["--split", "test", "--i-am-frozen", "--allow-dirty"])   # never a whole split by default
