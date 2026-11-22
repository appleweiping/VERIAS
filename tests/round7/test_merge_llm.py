"""The merge of r7-llm into the dev branch (r7-kblocks, r7-eesch): the semantic carry-overs, checked offline.

- brief v2 (n2s.studio.brief2, the default brief) states every coupling fact the version-1 brief states since
  r7-kblocks: coupled windings, transformer structures, a cell's coefficient resolved per instance ("not magnetically
  coupled" for ct_inductor, whose K12 k={k} is 0 in the definition and in every instance);
- the brief and the whole default draft request do not depend on PYTHONHASHSEED;
- the default draft request carries the r7-kblocks drafting mechanics (role blocks, the coupling symbol) exactly as
  the LLM-direct request does;
- analyze7's house-rule check (r7-llm) leaves out the EEschematic arm (r7-eesch), whose prompts carry no house rules;
- the brief tool's description is brief v2's (no device list).
Scripted model replies only (no model calls)."""
from __future__ import annotations

import importlib.util
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s.model import ScriptedClient  # noqa: E402
from n2s.studio import drivers as D  # noqa: E402
from n2s.studio import tools as T  # noqa: E402
from n2s.studio.session import Session  # noqa: E402

BENCH = ROOT / "data/external/r7_bench"
PRIOR_DEV = ROOT / "models/r7/layout_prior_devholdout.pkl"
# dev pairs with K cards: ag-1103 (K at the top and in cells, ct_inductor, three role blocks), ag-1114 (ct_inductor
# only), ag-1122 (two transformers at the top), ag-1163 (four K cards), i2n-1197 (three), ag-1157 (seed-dependent
# cmfb order before r7-kblocks), ag-591 (K inside a cell xfmr, coefficient {k})
K_PAIRS = ["ag-1103", "ag-1114", "ag-1122", "ag-1163", "i2n-1197", "ag-591"]


class NoPrior:
    """No predict_pairs: the proposal has the dev statistics' decisions only."""


def _session(pid, tmp_path, tag="s"):
    return Session((BENCH / pid / "input.sp").read_text(), tmp_path / f"{pid}_{tag}", pid, render=False)


def _coupling_lines(text: str) -> list[str]:
    return [ln for ln in text.splitlines() if "coupled windings" in ln or "magnetically" in ln
            or re.match(r"S\d+ transformer ", ln)]


@pytest.mark.parametrize("pid", K_PAIRS)
def test_brief2_states_every_coupling_fact_of_the_version1_brief(tmp_path, pid):
    from n2s.studio.brief import brief as brief1
    from n2s.studio.brief2 import brief as brief2

    s = _session(pid, tmp_path)
    b1, b2 = brief1(s), brief2(s)
    lines = _coupling_lines(b1)
    assert lines, pid                                       # every K pair has at least one coupling fact
    for ln in lines:
        assert ln in b2, (pid, ln)
    assert len(_coupling_lines(b2)) == len(lines)
    if pid in ("ag-1103", "ag-1114"):
        assert ("coupled windings in cell ct_inductor: L1 and L2 not magnetically coupled: K12 k={k} = 0 in the "
                "definition and in every instance") in b2
    if pid == "ag-1103":
        assert ("coupled windings (mutual inductance, K cards; not wires): transformer: Lp1a, Lp1b, Lp2 share winding "
                "Ls (KTF3, KTF4, KTF5; k=1)") in b2
        assert "S1 transformer Lp1a,Lp1b,Lp2,Ls [high]: mutual inductance from the K cards" in b2


@pytest.mark.parametrize("pid,windings", [("i2n-1012", ["L0", "L1"]), ("i2n-1197", ["LP1", "LS1", "LS2"])])
def test_brief2_names_no_coupled_winding_a_power_train_inductor(tmp_path, pid, windings):
    """Merge review finding 2: brief v2's R8 converter hypothesis (r7-llm) named a K-card winding (r7-kblocks) as
    the power-train inductor, drawn horizontal; on both dev pairs the official windings are vertical."""
    from n2s.studio.brief2 import brief as brief2

    b2 = brief2(_session(pid, tmp_path))
    assert re.search(r"^S\d+ transformer " + ",".join(windings) + " ", b2, re.M), b2
    assert "switching converter" not in b2


def test_default_draft_request_carries_the_kblocks_mechanics_and_the_coupling_facts(tmp_path):
    """The default draft arm (brief v2, confident hints, exemplars v2) and LLM-direct send the same netlist, symbol
    table (role blocks, n2s_k.sym), attributes and file format; the brief section is brief v2 with the K facts."""
    from n2s.baselines import llm_direct7 as L7
    from n2s.studio import prompts as P
    from n2s.studio.brief import house_rules
    from n2s.studio.brief2 import brief as brief2

    pid = "ag-1103"
    deck = (BENCH / pid / "input.sp").read_text()
    direct = ScriptedClient()
    L7.run(deck, tmp_path / "direct", direct, str(house_rules()), rounds=0, name=pid, render=False)
    draft = ScriptedClient()
    s = _session(pid, tmp_path, "draft")
    r = D.run_fixed(s, draft, "draft_only", T.Budget(), prior=NoPrior(), repair=0)
    a, b = direct.calls[0].messages[0].text, draft.calls[0].messages[0].text
    # round 8: no brief by default; the K facts reach the model through the deck's K cards and the coupling notes
    assert r["config"]["brief_version"] is None and "brief" not in r["config"]["prompt_sections"]
    assert a.split("House rules:\n")[0] == b.split("House rules:\n")[0]          # deck, symbols, attributes, format
    assert L7.BLOCK_NOTE in b and L7.COUPLING_NOTE in b and L7.symbol_table(s.circuit) in b
    assert "# Analysis brief" not in b
    kcards = [ln for ln in deck.splitlines() if ln[:1].upper() == "K"]
    assert kcards and all(ln in b for ln in kcards)                               # the coupling cards, verbatim
    assert direct.calls[0].system == draft.calls[0].system == P.DRAFT_SYSTEM
    # the exploration arm -brief2 still carries brief v2 with the K facts
    d2 = ScriptedClient()
    s2 = _session(pid, tmp_path, "draft_b2")
    r2 = D.run_fixed(s2, d2, "draft_only-brief2", T.Budget(), prior=NoPrior(), repair=0)
    b2 = d2.calls[0].messages[0].text
    assert r2["config"]["brief_version"] == 2 and "brief" in r2["config"]["prompt_sections"]
    assert "# Analysis brief\nEvidence: analysis of the netlist" in b2
    assert brief2(s2) in b2 and "devices (name kind model" not in b2
    assert "L1 and L2 not magnetically coupled" in b2


_SEED_SCRIPT = r"""
import hashlib, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1] + "/src")
from n2s.model import ScriptedClient
from n2s.studio import drivers as D, tools as T
from n2s.studio.brief import brief as brief1
from n2s.studio.brief2 import brief as brief2
from n2s.studio.session import Session
root, out, prior = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
p = T.load_prior(prior) if prior else None
for pid in sys.argv[4:]:
    deck = (root / "data/external/r7_bench" / pid / "input.sp").read_text()
    s = Session(deck, out / pid / "b", pid, render=False)
    c = ScriptedClient()
    D.run_fixed(Session(deck, out / pid / "d", pid, render=False), c, "draft_only", T.Budget(), prior=p, repair=0)
    for name, t in (("brief1", brief1(s)), ("brief2", brief2(s)), ("request", c.calls[0].messages[0].text)):
        print(pid, name, hashlib.sha256(t.encode()).hexdigest())
"""


def test_brief2_and_the_default_draft_request_do_not_depend_on_the_hash_seed(tmp_path):
    """The brief (both versions) and the whole default draft request (with the dev hold-out prior's hints and the
    exemplar section when the prior file is present) are the same under PYTHONHASHSEED 0 and 1."""
    pids = ["ag-1157", "ag-1103", "ag-1163", "i2n-1694", "ag-1446"]          # ag-1446: an exemplar section too
    prior = str(PRIOR_DEV) if PRIOR_DEV.exists() else ""
    script = tmp_path / "seed.py"
    script.write_text(_SEED_SCRIPT)
    outs = []
    for seed in ("0", "1"):
        env = dict(os.environ, PYTHONHASHSEED=seed, OMP_NUM_THREADS="1")
        r = subprocess.run([sys.executable, str(script), str(ROOT), str(tmp_path / seed), prior, *pids], env=env,
                           capture_output=True, text=True, timeout=600, check=False)
        assert r.returncode == 0, r.stderr[-2000:]
        outs.append(r.stdout)
    assert outs[0] == outs[1]
    assert len(outs[0].splitlines()) == 3 * len(pids)


def _load_script(name):
    spec = importlib.util.spec_from_file_location(f"r7m_{name}", ROOT / "scripts/r7" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_analyze7_rules_check_leaves_out_the_eeschematic_arm():
    """r7-llm's cross-arm check compares the house-rule sha of model arms; an EEschematic record (r7-eesch) makes model
    calls but its prompts carry no house rules, so it is not 'unrecorded' (which would refuse every table with it)."""
    an = _load_script("analyze7")
    ee = {"pair": "p", "harness": "run_eesch", "code_version": "c1", "claude_version": "2.0", "calls": 12,
          "profile": "claude"}
    direct = {"pair": "p", "harness": "run_direct", "code_version": "c1", "rules_sha": "caf21ea26fd8da5f"}
    assert an._rules_sha(ee) is None
    assert an.cross_arm_problems({"eeschematic": {"p": ee}, "llm_direct": {"p": direct}}) == []
    old = {"pair": "p", "harness": "run_direct", "code_version": "c1", "claude_version": "2.0", "calls": 3}
    assert an._rules_sha(old) == "unrecorded"                       # a model record from before the field
    assert an.cross_arm_problems({"old": {"p": old}, "llm_direct": {"p": direct}})
    assert an.mechanics_problems({"eeschematic": {"p": ee}, "llm_direct": {"p": {**direct, "mechanics_sha": "x"}}}) \
        == []                                                       # EEschematic is shown no drafting mechanics


def test_brief_tool_description_is_brief_v2s(tmp_path):
    from n2s.studio import prompts as P

    desc = next(d for n, d, _s, _a in T.TOOL_DOCS if n == "brief")
    assert "No device list" in desc and "devices, models" not in desc and "coupled windings" in desc
    assert len(desc) <= 900
    assert f"- `brief`: {desc}" in P.skill_text()
    wb = T.Workbench(_session("ag-1114", tmp_path), T.Budget(), prior=NoPrior())
    out = wb.call("brief")
    assert wb.brief_version == 2 and not out.is_error
    assert "devices (name kind model" not in out.text and "Devices and pins: see the netlist." in out.text
