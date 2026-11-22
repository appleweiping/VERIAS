"""Benchmark B3 (ALIGN, round 8): pairs without an official drawing are scored reference-free. The AMSchem block keeps
the absolute counts (validity, overlaps, crossings, bends) and no S_* score; the harness writes no DF-X; the oracle
arms are refused on such a split."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts" / "r7"))

from n2s import amschem_metrics as AM  # noqa: E402
from n2s import benches  # noqa: E402
from n2s.drawing import Drawing  # noqa: E402


def _a_dev_pair():
    man = json.loads((ROOT / "data/r7_bench/manifest.json").read_text())["pairs"]
    return min((r for r in man if r["split"] == "dev" and r["reference"].startswith("exact")),
               key=lambda r: (r["n_dev"], r["id"]))["id"]


def test_reference_free_scores_keep_counts_only():
    pid = _a_dev_pair()
    ref = benches.reference(pid)
    assert isinstance(ref, Drawing)
    with_ref, free = AM.scores(ref, ref), AM.scores(ref, None)
    for k in ("crossings", "bends", "R_overlap", "valid_amschem", "deliverable"):
        assert free[k] == with_ref[k]
    assert all(free[k] is None for k in AM.S_KEYS) and free["crossings_ref"] is None


def test_the_align_split_is_registered_locked_and_reference_free():
    man = json.loads((ROOT / "data/r8_align/manifest.json").read_text())["pairs"]
    assert {r["split"] for r in man} == {"align"} and "align" in benches.LOCKED
    assert all(benches.reference(r["id"]) is None for r in man)
    assert max(r["n_dev"] for r in man) == 978


def test_run7_scores_a_pair_without_reference(tmp_path, monkeypatch):
    import run7
    monkeypatch.setenv("N2S_RUN7_ROOT", str(tmp_path))
    monkeypatch.setattr(run7, "reference", lambda pid: None)
    rec = run7.run_one((_a_dev_pair(), "rules", "dev", 5.0, False, str(ROOT / "models/r7/layout_prior.pkl"), 0.7))
    assert rec.get("error") is None, rec.get("trace")
    assert rec["deliverable"] and rec["amschem"]["S_cross"] is None and "crossings" in rec["amschem"]
    assert "df_named" not in rec and "compact" in rec and "compact_ref" not in rec


def test_run7_refuses_oracle_arms_on_a_reference_free_split(capsys):
    import run7
    assert run7.main(["--split", "align", "--arm", "oracle", "--i-am-frozen"]) == 2
    assert "has none" in capsys.readouterr().out
