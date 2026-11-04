"""Drawn candidates must be compared with their actual locked native receipts."""
import importlib.util
from pathlib import Path
import sys

import pytest


def load_helper():
    folder = Path(__file__).resolve().parents[2] / "scripts/r7_nsx"
    sys.path.insert(0, str(folder))
    spec = importlib.util.spec_from_file_location("nsx_stage2_comparison_test", folder / "netlist_cells.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.locked_records


def test_drawn_candidate_hash_is_not_discarded_by_dev_only_filter():
    candidate = {"id": "drawn", "pool": "candidate", "modes": {"sim": {"sha256": "locked-candidate"}}}
    dev = {"id": "dev", "pool": "dev", "modes": {"sim": {"sha256": "locked-dev"}}}
    assert load_helper()([dev, candidate], ["drawn"]) == {"drawn": candidate}
    assert load_helper()([dev, candidate], ["dev"]) == {"dev": dev}


def test_missing_or_conflicting_receipt_is_not_replaced_by_another_cell():
    one = {"id": "drawn", "pool": "candidate", "modes": {"sim": {"sha256": "one"}}}
    two = {"id": "drawn", "pool": "candidate", "modes": {"sim": {"sha256": "two"}}}
    assert load_helper()([one], ["missing"]) == {}
    with pytest.raises(ValueError, match="conflicting"):
        load_helper()([one, two], ["drawn"])
