"""LLM_SPEC R6: the house-rule batch (every rate bound to a learned key of learned_conventions.json, the spec's texts
where the dev rates support them) and the rules sha in the draft records (the text the request carried, as
scripts/r7/run_direct.py records it for LLM-direct). No model calls (scripted replies only)."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s.studio import brief as B  # noqa: E402

KNOW = ROOT / "src/n2s/studio/knowledge"
PH = re.compile(r"\{\{(pct|n|num|num1):([A-Za-z0-9_.|+@\-]+)\}\}")


def _rules_by_id(text: str) -> dict:
    """{rule id: its text (continuation lines joined)} of the raw house_rules.md."""
    out, cur = {}, None
    for line in text.splitlines():
        m = re.match(r"- (H\d+\.\d+) ", line)
        if m:
            cur = m.group(1)
            out[cur] = line
        elif cur and line.startswith("  "):
            out[cur] += " " + line.strip()
        else:
            cur = None
    return out


# ============================================================================ R6: the house rules
def test_every_placeholder_is_bound_to_a_learned_key():
    conv = json.loads((KNOW / "learned_conventions.json").read_text())
    raw = (KNOW / "house_rules.md").read_text()
    found = PH.findall(raw)
    assert len(found) > 60
    for kind, path in found:
        v = B._lookup(conv, path)
        assert v is not None, path
        assert B._fmt(kind, v) != "n/a", path
    txt = B.house_rules(conv)
    assert "{{" not in txt and "n/a" not in txt


def test_every_convention_rule_states_its_rate():
    """H1-H7 rules each carry at least one measured rate; H8.4 (a checker defect definition) and the H9 review
    procedure are the only rules without one (LLM_DESIGN R6)."""
    rules = _rules_by_id((KNOW / "house_rules.md").read_text())
    without = sorted(r for r, t in rules.items() if not PH.search(t))
    assert without == ["H8.4", "H9.1", "H9.2", "H9.3", "H9.4"]


def test_the_r6_texts_and_their_rates():
    conv = B.conventions()
    txt = B.house_rules(conv)
    pct = lambda k: B._fmt("pct", conv["rates"][k])
    # H2.1 exception: clocked pass switches lie horizontally
    assert "Exception: a clocked pass switch" in txt and f"({pct('clocked_pass_horizontal')} of " in txt
    # H3.6 split by the cascode node; H3.7 mirror rule with the R2 rates
    assert f"in its column ({pct('cascode_same_col@series')})" in txt
    assert f"less often ({pct('cascode_same_col@shared')})" in txt
    assert "H3.7 Mirror symmetric neighbours" in txt and f"face outward ({pct('sym_outward@shared_channel')})" in txt
    # H4.1 bias distribution as a measured rate, not as "not drawn as one row"
    assert f"different blocks {pct('mirror_level@distribution')}" in txt and "not drawn as one row" not in txt
    # H6.5: ground local, supply one wired rail with the size dependence; rails keep their declared port pin
    supply = conv["labels"]["by_class_size"]
    assert B._fmt("pct", supply["rail_supply|complex"]) in txt and "keeps its port pin" in txt
    assert "never an iopin" not in txt.lower()
    # H7.1: gate-only ports have no strong side ("never inside" is contradicted by the dev rate)
    assert f"edge nearest the gates it drives ({pct('gate_port_nearest_edge')})" in txt and "never inside" not in txt
    # H1.3 / H4.2: no "bias left" default; both sides with their rates
    assert "usually to its left" not in txt and "most often to their left" not in txt
    # the spec's do-not items are absent: no bridging-caps-horizontal default, no stack-level rule
    assert "lies horizontally between them" not in txt and "stack level" not in txt.lower()


def test_the_rules_measured_rates_support_the_texts():
    """The rates the R6 texts rest on (dev-wide, hold-out families excluded): the H2.1 exception holds for most
    clocked pass switches and for almost no other MOS, a series cascode node stacks more often than a shared one,
    supply nets come in pieces more often in large drawings, named nets are labelled far more often when far apart."""
    conv = json.loads((KNOW / "learned_conventions.json").read_text())
    r, lab = conv["rates"], conv["labels"]
    assert r["clocked_pass_horizontal"]["rate"] > 0.7 and r["pass_mos_horizontal@not_clocked"]["rate"] < 0.2
    assert r["cascode_same_col@series"]["rate"] > r["cascode_same_col@shared"]["rate"]
    s = lab["by_class_size"]
    assert s["rail_supply|simple"]["rate"] < s["rail_supply|medium"]["rate"] < s["rail_supply|complex"]["rate"]
    sp = lab["by_class_span"]
    assert sp["bias|far"]["rate"] > 0.7 > 0.3 > sp["bias|near"]["rate"]
    assert r["vertical_twoterm@shunt"]["rate"] > 0.9 and 0.3 < r["horizontal_twoterm@series"]["rate"] < 0.7


# ============================================================================ the rules sha in the records
def test_draft_records_carry_the_rules_sha_of_the_text_sent(tmp_path):
    import hashlib

    from n2s.engine7 import realize_plan
    from n2s.io import xschem as XS
    from n2s.model import ScriptedClient
    from n2s.studio import drivers as D
    from n2s.studio import tools as T
    from n2s.studio.session import Session

    pid = "ar-4369"
    deck = (ROOT / "data/external/r7_bench" / pid / "input.sp").read_text()
    plan = {"rows": {"RD1": 0, "RL": 0, "RD2": 0, "XM1": 1, "XM2": 1, "IQ": 2},
            "cols": {"RD1": 0, "XM1": 0, "RL": 1, "IQ": 1, "RD2": 2, "XM2": 2}}
    s0 = Session(deck, tmp_path / "gen", pid, render=False)
    r = realize_plan(s0.circuit, plan, time_limit=5.0, seed=0, st=s0.st)
    sch = Path(XS.write_xschem(r.drawing, tmp_path / "good.sch", circuit=s0.circuit)).read_text()

    class NoPrior:
        pass

    out = {}
    for arm in ("draft_only", "draft_only-norules"):
        c = ScriptedClient([json.dumps({"sch": sch, "notes": "r6"})])
        rec = D.run_fixed(Session(deck, tmp_path / arm, pid, render=False), c, arm, T.Budget(), prior=NoPrior())
        out[arm] = (rec["config"], c.calls[0].messages[0].text)
    rules = B.house_rules()
    cfg, user = out["draft_only"]
    assert rules.strip() in user
    assert cfg["rules_sha"] == hashlib.sha256(rules.encode()).hexdigest()[:16] and cfg["rules_chars"] == len(rules)
    cfg0, user0 = out["draft_only-norules"]
    assert cfg0["rules_sha"] is None and cfg0["rules_chars"] == 0 and "House rules:" not in user0
