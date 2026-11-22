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
    # the context note names the sections present (round 8): drop the brief's name from it too
    u = u.replace("an analysis of the circuit; ", "")
    i = u.find("# Analysis brief\n")
    if i < 0:
        return u
    ends = [j for j in (u.find(m, i) for m in ("\n\n# Hints:", "\n\n# Exemplars", "\n\n# Arrangement of",
                                                "\n\nWrite the schematic.")) if j >= 0]
    return u[:i] + u[min(ends) + 2:]


def test_brief_version_knobs(tmp_path, good_sch):
    """Round 8 (results/r7/brief_verdict/): the default draft request carries no brief; -brief2 / -briefv1 show
    version 2 / 1 (exploration arms); -nobrief is the default and stays accepted."""
    rd, ud = _run(tmp_path, "draft_only", good_sch)
    r2, u2 = _run(tmp_path, "draft_only-brief2", good_sch)
    r1, u1 = _run(tmp_path, "draft_only-briefv1", good_sch)
    r0, u0 = _run(tmp_path, "draft_only-nobrief", good_sch)
    assert ud == u0 and "# Analysis brief" not in ud and "an analysis of the circuit" not in ud
    assert rd["config"]["brief"] is False and rd["config"]["brief_version"] is None
    assert "# Analysis brief" in u2 and "# Analysis brief" in u1 and "# Analysis brief" not in u0
    assert "an analysis of the circuit" in u2
    # version 1: the device list, stack levels and branch lines; version 2: none of them, the drawn rates instead
    assert "stack levels, top first" in u1 and "devices (name kind model" in u1
    assert "stack levels" not in u2 and "devices (name kind model" not in u2 and "\nbranch: " not in u2
    assert "Devices and pins: see the netlist." in u2 and "Devices and pins" not in u1
    assert (r2["config"]["brief_version"], r1["config"]["brief_version"], r0["config"]["brief_version"]) == (2, 1, None)
    assert r1["config"]["knobs"] == ["briefv1"] and r0["config"]["knobs"] == ["nobrief"]
    assert r2["config"]["knobs"] == ["brief2"]
    # the rest of the request is the same in all three (the brief section is the only difference)
    assert _without_brief(u2) == _without_brief(u1) == u0
    assert D.canonical_arm("draft_only-briefv1") == "draft_only-briefv1"
    with pytest.raises(ValueError, match="briefv1"):
        D._parse_arm("draft_only-nobrief-briefv1")
    with pytest.raises(ValueError, match="brief2"):
        D._parse_arm("draft_only-briefv1-brief2")


# ============================================================================ hints (LLM_SPEC R5 (a))
class SurePrior:
    """Predicts the draft arrangement for every device pair, the first pairs with p 0.9, the rest with p 0.8."""

    def predict_pairs(self, c, st=None):
        names = sorted(d.name for d in c.devices if d.name in DRAFT_PLAN["rows"])
        out = []
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                p = 0.9 if i == 0 else 0.8
                cls = []
                for key in ("cols", "rows"):
                    va, vb = DRAFT_PLAN[key][a], DRAFT_PLAN[key][b]
                    k = 0 if va < vb else (1 if va == vb else 2)
                    cls.append([p if j == k else (1 - p) / 2 for j in range(3)])
                out.append((a, b, cls[0], cls[1]))
        return out


def test_confident_hints_keep_only_confident_relations():
    dec = [{"id": f"P{i}", "kind": "relation", "args": [f"A{i}", "left_of", f"B{i}"], "confidence": 0.95 - i / 100,
            "rationale": "prior"} for i in range(20)]
    dec += [{"id": "O1", "kind": "orient", "args": ["M1", "L"], "confidence": 0.99},
            {"id": "L1", "kind": "label", "args": ["vb"], "confidence": 0.9},
            {"id": "S1", "kind": "port_side", "args": ["vout", "R"], "confidence": 0.9}]
    counts: dict = {}
    txt = D.confident_hints({"decisions": dec}, counts=counts).splitlines()
    assert len(txt) == 11 and txt[0].startswith("- A0 left_of B0 (confidence 0.95)")       # 0.95 .. 0.85
    assert not any("gate on" in x or "labels" in x or "port " in x for x in txt)
    assert counts["relation"] == {"shown": 11, "total": 20} and counts["orient"] == {"shown": 0, "total": 1}
    assert D.confident_hints({"decisions": dec[15:]}) == ""                                 # nothing >= 0.85
    capped = D.confident_hints({"decisions": dec}, max_lines=4).splitlines()
    assert len(capped) == 5 and capped[-1].startswith("- ... not listed: 7 more relations")


def test_hint_versions_in_the_request(tmp_path, good_sch):
    from n2s.studio import prompts as P
    r2, u2 = _run(tmp_path, "draft_only", good_sch, prior=SurePrior())
    r1, u1 = _run(tmp_path, "draft_only-hintsv1", good_sch, prior=SurePrior())
    r0, u0 = _run(tmp_path, "draft_only-noprior", good_sch, prior=SurePrior())
    assert "# Hints: confident relations of the learned layout prior" in u2 and P.HINT_PRECISION in u2
    assert "# Hints: the learned layout prior's decisions" in u1 and "# Hints:" not in u0
    hint_lines = lambda u: [x for x in u.split("# Hints:", 1)[1].split("\n\n", 1)[0].splitlines() if x.startswith("- ")]
    h2, h1 = hint_lines(u2), hint_lines(u1)
    assert h2 and all("(confidence 0.9" in x for x in h2) and len(h1) > len(h2)
    assert r2["config"]["hints_version"] == 2 and r1["config"]["hints_version"] == 1
    assert "hints_version" not in r0["config"] and not r0["config"]["prior_hints"]
    with pytest.raises(ValueError, match="hintsv1"):
        D._parse_arm("draft_only-noprior-hintsv1")


# ============================================================================ exemplars (LLM_SPEC R5 (b))
def _sess(pid, tmp_path):
    return Session((BENCH / pid / "input.sp").read_text(), tmp_path / pid, pid, render=False)


def test_exemplar_section_transfers_the_top_exemplar_onto_the_query(tmp_path):
    from n2s.studio.brief import exemplars
    s = _sess(PID, tmp_path)
    ex = exemplars(s, 3, min_sim=D.EX_MIN_SIM)
    assert ex and all(e["sim"] >= D.EX_MIN_SIM for e in ex)
    txt, info = D.exemplar_section(s, ex)
    assert txt.startswith("# Arrangement of a similar official drawing, transferred onto your devices\n")
    assert f"{ex[0]['id']} (" in txt and "Rows and columns of YOUR devices in that drawing:" in txt
    assert "Use it as the starting arrangement where the circuits correspond" in txt
    grid = txt.split("Unmatched:")[0]
    matched = [d.name for d in s.circuit.devices if f" {d.name} " in grid]
    assert info["shown"] and info["matched"] == len(matched) and info["exemplar"] == ex[0]["id"]
    if len(ex) > 1:
        assert "# Other similar official drawings (their device names, not yours)" in txt
    assert D.exemplar_section(s, []) == ("", None)


def test_transferred_grid_lists_every_device(tmp_path):
    from n2s.studio.brief import exemplars
    from n2s.transfer import transferred_grid
    s = _sess("ag-2460", tmp_path)                   # 42 devices; v1 grids are cut at 30
    top = exemplars(s, 1, min_sim=D.EX_MIN_SIM)[0]
    t = transferred_grid(s, top)
    names = [d.name for d in s.circuit.devices]
    assert len(names) > 30 and t["coverage"] >= 0.5
    grid = t["text"].split("Unmatched:")[0]
    assert sum(f" {n} " in grid for n in names) == t["matched"] and "more devices" not in t["text"]


def test_exemplar_versions_and_close_exemplar_gate(tmp_path, good_sch):
    r2, u2 = _run(tmp_path, "draft_only", good_sch)
    r1, u1 = _run(tmp_path, "draft_only-exv1", good_sch)
    r0, u0 = _run(tmp_path, "draft_only-noex", good_sch)
    assert "# Arrangement of a similar official drawing" in u2 and "\n# Exemplars\n" not in u2
    assert "\n# Exemplars\n" in u1 and "# Arrangement of" not in u1
    assert "# Arrangement of" not in u0 and "\n# Exemplars\n" not in u0
    assert (r2["config"]["exemplars_version"], r2["config"]["ex_min_sim"]) == (2, D.EX_MIN_SIM)
    assert (r1["config"]["exemplars_version"], r1["config"]["ex_min_sim"]) == (1, None)
    assert r2["config"]["exemplar_transfer"]["shown"] is True
    with pytest.raises(ValueError, match="exv1"):
        D._parse_arm("draft_only-noex-exv1")
    # the exemplars tool's min_sim: nothing at a similarity no dev drawing reaches
    s = _sess(PID, tmp_path / "tool")
    wb = T.Workbench(s, T.Budget())
    o = wb.call("exemplars", {"k": 3, "min_sim": 0.999})
    assert not o.is_error and o.text.startswith("No close exemplar") and o.data == {"exemplars": []}
    assert wb.call("exemplars", {"k": 2, "min_sim": 0.6}).data["exemplars"]
