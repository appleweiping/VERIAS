"""Export every final experiment output (the runs behind the paper numbers) plus all input netlists into
examples/all_outputs, so the repository holds the complete evidence. Run on the server from the dev dir:

  python scripts/export_outputs.py --out ../examples_all/all_outputs

Superseded runs (earlier code versions: A_*, B_backbones, C_abl_*, D_lt_stale_*, E_anon) and smoke/pilot runs are
not exported: their numbers are invalid and appear nowhere in the paper.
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
FINAL = {
    "A2_ag_main": "Main benchmark: 107 AnalogGenie circuits (30 S, 30 M, 30 L, 17 XL); all methods",
    "A2_align": "33 real ALIGN designs (flattened, up to 156 devices); all methods",
    "D_lt": "52 Circuits-LTSpice circuits with the human drawing as reference",
    "E2_anon": "45 AnalogGenie circuits with anonymized net names (n1, n2, ...)",
    "B2_backbones": "LLM backbones (GPT-6-astra, Claude Haiku 4.5, DeepSeek) on the 45-circuit ablation subset",
    "C2_abl_sonnet": "Ablations: no structure hints / text-only critic (Claude Sonnet 5)",
    "C2_abl_norails": "Ablation: no LLM rail roles",
    "C2_abl_noblocks": "Ablation: no LLM block constraints",
    "C2_abl_nosym": "Ablation (rules): no symmetry constraints",
    "C2_abl_norrr": "Ablation (rules): no rip-up & reroute",
    "C2_abl_noflip": "Ablation (rules): no gate-side search",
    "C2_abl_noislands": "Ablation (rules): no island decomposition",
    "F_eesch": "EEschematic baseline (re-implementation) on 15 S + 15 M circuits",
}
SETS = {"ag_main": "AnalogGenie main benchmark", "align_main": "ALIGN real designs", "align_xxl": "ALIGN 978-device stress case",
        "ltspice": "Circuits-LTSpice (netlists extracted from the human drawings)", "anon": "anonymized AnalogGenie circuits"}
METHODS = {"agent_vis": "ANCHOR (ours, full: LLM intent + VLM critique)", "agent_plan": "ANCHOR without critique (plan only)",
           "agent_novis": "ANCHOR with text-only critic", "agent_nohint": "ANCHOR without structure hints",
           "rules": "deterministic flow, no LLM", "rules_bon": "deterministic flow, best of N candidates (same budget as ANCHOR)",
           "weave": "Weave baseline (LTspice .asc, converted to .drawio for rendering)", "elk": "ELK layered-layout baseline",
           "direct": "LLM draws the schematic end to end", "eeschematic": "EEschematic baseline", "human": "human drawing (LTspice)"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="../examples_all/all_outputs")
    out = Path(ap.parse_args().out)
    out.mkdir(parents=True, exist_ok=True)
    counts = {}
    for run in FINAL:
        src = RUNS / run
        if not src.exists():
            continue
        dst = out / run
        shutil.copytree(src, dst, dirs_exist_ok=True)
        counts[run] = sum(1 for _ in (dst / "artifacts").glob("*")) if (dst / "artifacts").exists() else 0
    nl = {}
    for s in SETS:
        items = load_set(s, 15, 0)
        d = out / "netlists" / s
        d.mkdir(parents=True, exist_ok=True)
        for it in items:
            (d / f"{it['id']}.sp").write_text(it["circuit"].to_spice() + "\n", encoding="utf-8")
        nl[s] = len(items)
    L = ["# All final experiment outputs", "",
         "Everything the paper's numbers are computed from. Input netlists are in `netlists/<set>/<id>.sp`;",
         "each run folder holds `artifacts/` (one file per circuit × method), `results.jsonl` (metrics as logged),",
         "`results_rescored.jsonl` (metrics recomputed with the final extractor; used for all tables) and, for the",
         "main run, `evals.jsonl` (visual round-trip and blind pairwise preference by VLM judges).", "",
         "Artifact names: `<circuit id>__<method>__<model>.<ext>`.",
         "- `.drawio` — the schematic (editable; open at https://app.diagrams.net → File → Open from → Device)",
         "- `.png` — rendering of the same file",
         "- `.json` — the LLM's validated Schematic Intent (ANCHOR) or raw LLM output",
         "- `.asc` — Weave's native LTspice output", "",
         "Exactness of every drawing was checked by re-reading the file and testing graph isomorphism with the netlist.",
         "Aggregate tables: [`results/RESULTS.md`](../../results/RESULTS.md).", "",
         "## Runs", "", "| folder | content | artifact files |", "|---|---|---|"]
    L += [f"| [`{r}`]({r}/) | {FINAL[r]} | {counts.get(r, 0)} |" for r in FINAL if r in counts]
    L += ["", "## Input netlists", "", "| folder | set | circuits |", "|---|---|---|"]
    L += [f"| [`netlists/{s}`](netlists/{s}/) | {SETS[s]} | {nl[s]} |" for s in SETS]
    L += ["", "## Methods", "", "| method tag | meaning |", "|---|---|"]
    L += [f"| `{m}` | {v} |" for m, v in METHODS.items()]
    L += ["", "Superseded runs (made with earlier code versions before bug fixes) and smoke/pilot runs are not included;",
          "their numbers are not valid and are not used anywhere."]
    (out / "README.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(json.dumps({"artifacts": counts, "netlists": nl}))


if __name__ == "__main__":
    main()
