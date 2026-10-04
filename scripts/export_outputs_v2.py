"""Export every round-2 experiment output (code tags freeze-v2/v2.1; the runs behind the final paper numbers) plus all
input netlists into examples/all_outputs_round2. Run on the server from the dev dir:

  python scripts/export_outputs_v2.py --out ../examples_all_v2/all_outputs_round2
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_bench import load_set  # noqa: E402

RUNS = Path("../runs")
RUN_DOC = {
    "A3_dev": "AG-dev tiers S-L (90 circuits): all configurations (selection set), controls and baselines",
    "A3_devxl": "AG-dev tier XL (17 circuits): controls and baselines",
    "A3_devxl_final": "AG-dev tier XL: ANCHOR (agent_labels) and the roles variant",
    "A3_test": "AG-test, held out (90 circuits, S-L): ANCHOR, variants, controls, baselines; evals.jsonl = VLM round trip + preference",
    "A3_align": "ALIGN (33 designs; 21 core): all configurations, controls, baselines; evals.jsonl = VLM evaluations on the core",
    "D3_lt": "Circuits-LTSpice (52): human drawings, ANCHOR, controls, baselines; evals.jsonl = judge validation (human vs tools)",
    "E3_anon": "anonymized AG-dev (45): rules, Rules-BoN, ANCHOR (default label rule)",
    "E3_anon_test": "anonymized AG-test (45): rules, Rules-BoN, ANCHOR (default label rule)",
    "E3_anon_decl": "anonymized AG-dev: ANCHOR with the declared-port label rule",
    "E3_anon_test_decl": "anonymized AG-test: ANCHOR with the declared-port label rule",
    "C3_abl_nosym": "ablation: no symmetry constraints (Rules, ANCHOR; 45 circuits)",
    "C3_abl_norrr": "ablation: no rip-up & reroute",
    "C3_abl_noflip": "ablation: no gate-side search",
    "C3_abl_noislands": "ablation: no island decomposition",
    "C3_abl_nocap": "ablation: no textual description in the LLM prompt",
    "C3_abl_nohint": "ablation: no structure hints in the LLM prompt",
    "B3_backbones": "backbone GPT-6-astra (ANCHOR + LLM-direct)",
    "B3_backbones_haiku": "backbone Claude Haiku 4.5",
    "B3_backbones_ds": "backbone DeepSeek-Chat",
    "R3_align_s1": "independent repeat, seed/sample block 1, ALIGN", "R3_align_s2": "independent repeat, block 2, ALIGN",
    "R3_abl_s1": "independent repeat, block 1, 45 circuits", "R3_abl_s2": "independent repeat, block 2, 45 circuits",
    "T3_time": "isolated runtime (one job at a time, no PNG; 30 AG-dev circuits)",
}
SETS = {"ag_main": "AnalogGenie development set", "ag_test": "AnalogGenie held-out set", "align_main": "ALIGN designs",
        "ltspice": "Circuits-LTSpice (netlists extracted from the human drawings)", "anon": "anonymized AG-dev",
        "anon_test": "anonymized AG-test"}
METHODS = {"agent_labels": "ANCHOR (final): the LLM decides the label nets; rules-based placement/routing; 4 verified candidates",
           "agent_roles": "variant: roles + labels + symmetry from the LLM", "agent_seeds": "variant: full LLM intent",
           "agent_vis": "variant (round-1 method): plan + default + 2 VLM critique revisions",
           "agent_plan": "variant: plan + default (2 candidates)", "rules": "engine only, 1 candidate",
           "rules_bon": "engine only, 4 seeds (same budget)", "rules_bonl": "engine + name-based label heuristic, 4 seeds",
           "weave": "Weave (LTspice .asc; drawio with LTspice junction dots and port-name labels)", "elk": "ELK layered layout",
           "direct": "LLM draws end to end", "human": "human LTspice drawing"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="../examples_all_v2/all_outputs_round2")
    out = Path(ap.parse_args().out)
    out.mkdir(parents=True, exist_ok=True)
    counts = {}
    for run in RUN_DOC:
        src = RUNS / run
        if src.exists():
            shutil.copytree(src, out / run, dirs_exist_ok=True)
            counts[run] = sum(1 for _ in (out / run / "artifacts").glob("*")) if (out / run / "artifacts").exists() else 0
    nl = {}
    for s in SETS:
        d = out / "netlists" / s
        d.mkdir(parents=True, exist_ok=True)
        items = load_set(s, 15, 1 if s.endswith("test") else 0)
        for it in items:
            (d / f"{it['id']}.sp").write_text(it["circuit"].to_spice() + "\n", encoding="utf-8")
        nl[s] = len(items)
    for f in ("align_core.json", "RESULTS_v2.md"):
        p = Path("../results_v2") / f
        if p.exists():
            shutil.copy(p, out / f)
    L = ["# All round-2 experiment outputs (final paper)", "",
         "Code: tags `freeze-v2` / `freeze-v2.1`. Configuration choice: `refine-logs/SELECTION.md` (pre-registered).",
         "Each run folder holds `artifacts/` (`<circuit>__<method>__<model>[__s<k>].{drawio,png,intent.json,cands.json}`;",
         "`.asc` = Weave's native output), `results.jsonl` (one row per circuit x method) and, where VLM evaluations ran,",
         "`evals.jsonl`. Aggregates: `RESULTS_v2.md` (copied here). ALIGN core list: `align_core.json`.", "",
         "Open any `.drawio` at https://app.diagrams.net (File -> Open from -> Device). Every ANCHOR drawing was re-read from",
         "the file and checked for graph isomorphism with its netlist.", "",
         "## Runs", "", "| folder | content | artifact files |", "|---|---|---|"]
    L += [f"| [`{r}`]({r}/) | {RUN_DOC[r]} | {counts[r]} |" for r in RUN_DOC if r in counts]
    L += ["", "## Input netlists", "", "| folder | set | circuits |", "|---|---|---|"]
    L += [f"| [`netlists/{s}`](netlists/{s}/) | {SETS[s]} | {nl[s]} |" for s in SETS]
    L += ["", "## Method tags", "", "| tag | meaning |", "|---|---|"]
    L += [f"| `{m}` | {v} |" for m, v in METHODS.items()]
    (out / "README.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(json.dumps({"artifacts": counts, "netlists": nl}))


if __name__ == "__main__":
    main()
