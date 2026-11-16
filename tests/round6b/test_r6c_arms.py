"""Round 6c: the v5 arms - house-score pick among the plan samples (consensus removed after it failed the component
test), compaction on, every ablation changes exactly one component; derived arms read from the recorded versions."""
from __future__ import annotations

import sys
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_v5_arms_change_one_component_each():
    from n2s.engineer.loop import ARMS
    v5 = asdict(ARMS["v5"])
    assert v5["samples"] == 4 and v5["selection"] == "best" and v5["finish"] == 3 and v5["compact"]
    changed = {"v5_noex": {"exemplars"}, "v5_nobrief": {"brief"}, "v5_norules": {"rules"}, "v5_noimg": {"image"},
               "v5_nocompact": {"compact"}}
    for arm, keys in changed.items():
        d = asdict(ARMS[arm])
        diff = {k for k in v5 if k != "name" and d[k] != v5[k]}
        assert diff == keys, (arm, diff)


def test_v5_derived_arms_have_policies():
    sys.path.insert(0, str(ROOT / "scripts"))
    import r6_reselect as RS
    assert RS.POLICY["v5_noloop"] == "house_sample" and RS.POLICY["v5_first"] == "plan"
    assert RS.POLICY["v5_nofinish"] == "nofinish"
