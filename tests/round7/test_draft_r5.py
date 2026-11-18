"""LLM_SPEC R5 in the draft arms: the brief version (default 2, knob -briefv1), the pruned hints (default, knob
-hintsv1) and the exemplar presentation (default, knob -exv1). Scripted model replies only (no model calls)."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s.model import ScriptedClient  # noqa: E402
from n2s.studio import drivers as D  # noqa: E402
from n2s.studio import tools as T  # noqa: E402
from n2s.studio.session import Session  # noqa: E402

PID = "ar-4369"                                                   # dev, simple (as test_studio_draft)
BENCH = ROOT / "data/external/r7_bench"
DECK = (BENCH / PID / "input.sp").read_text()
DRAFT_PLAN = {"rows": {"RD1": 0, "RL": 0, "RD2": 0, "XM1": 1, "XM2": 1, "IQ": 2},
              "cols": {"RD1": 0, "XM1": 0, "RL": 1, "IQ": 1, "RD2": 2, "XM2": 2}}


class NoPrior:
    """No predict_pairs: the proposal has the dev statistics' decisions only (no relations)."""


@pytest.fixture(scope="module")
def good_sch(tmp_path_factory):
    from n2s.engine7 import realize_plan
    from n2s.io import xschem as XS

    d = tmp_path_factory.mktemp("r5_draft")
    s = Session(DECK, d / "gen", PID, render=False)
    r = realize_plan(s.circuit, DRAFT_PLAN, time_limit=5.0, seed=0, st=s.st)
    return Path(XS.write_xschem(r.drawing, d / "good.sch", circuit=s.circuit)).read_text()


def _reply(text):
    return json.dumps({"sch": text, "notes": "r5"})


def _run(tmp_path, arm, sch, prior=None):
    c = ScriptedClient([_reply(sch)])
    s = Session(DECK, tmp_path / re.sub(r"\W", "_", arm), PID, render=False)
    r = D.run_fixed(s, c, arm, T.Budget(), prior=prior or NoPrior())
    return r, c.calls[0].messages[0].text


def _without_brief(u: str) -> str:
    """The request without its '# Analysis brief' section (up to the next context section or the closing line)."""
    i = u.find("# Analysis brief\n")
    if i < 0:
        return u
    ends = [j for j in (u.find(m, i) for m in ("\n\n# Hints:", "\n\n# Exemplars", "\n\n# Arrangement of",
                                                "\n\nWrite the schematic.")) if j >= 0]
    return u[:i] + u[min(ends) + 2:]


def test_brief_version_knobs(tmp_path, good_sch):
    r2, u2 = _run(tmp_path, "draft_only", good_sch)
    r1, u1 = _run(tmp_path, "draft_only-briefv1", good_sch)
    r0, u0 = _run(tmp_path, "draft_only-nobrief", good_sch)
    assert "# Analysis brief" in u2 and "# Analysis brief" in u1 and "# Analysis brief" not in u0
    # version 1: the device list, stack levels and branch lines; version 2: none of them, the drawn rates instead
    assert "stack levels, top first" in u1 and "devices (name kind model" in u1
    assert "stack levels" not in u2 and "devices (name kind model" not in u2 and "\nbranch: " not in u2
    assert "Devices and pins: see the netlist." in u2 and "Devices and pins" not in u1
    assert (r2["config"]["brief_version"], r1["config"]["brief_version"], r0["config"]["brief_version"]) == (2, 1, None)
    assert r1["config"]["knobs"] == ["briefv1"] and r0["config"]["knobs"] == ["nobrief"]
    # the rest of the request is the same in all three (the brief section is the only difference)
    assert _without_brief(u2) == _without_brief(u1) == u0
    assert D.canonical_arm("draft_only-briefv1") == "draft_only-briefv1"
    with pytest.raises(ValueError, match="briefv1"):
        D._parse_arm("draft_only-nobrief-briefv1")
