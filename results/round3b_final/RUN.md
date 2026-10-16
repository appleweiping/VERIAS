# Reproduce the frozen R3b v4 run

The single-case saved-plan procedure below was executed from a newly extracted
runtime with empty API-key environment values: twelve exact responses reused,
zero new calls, 24 unique 5T outcomes, and both saved files electrically verified
and fully visible. See [the separate replay evidence](../round3b_replay_smoke/README.md).

The frozen v4 run is complete. The commands
below replay its saved plans into a separate output directory.

Use `formal_v4/frozen_runtime.tar.gz` and the accompanying manifest. The runtime
is the implementation at commit `825cbc25dd5df3b630c17757b33f57cf19bdf862`;
`manifest.json` records every runtime file hash, the twelve original input hashes,
the exact request configuration, and the budget. Do not substitute another
checkout of `main`: the driver rejects a runtime whose bytes differ from the
manifest. `REQUEST_CONTRACT_FREEZE.json` records the corrected interface and all
twelve changed request hashes. No response or layout row from an interrupted
trial is reused. The two prespecified interface-check responses have the exact
same frozen requests as the formal run and count once among its twelve calls.

The observed execution environment is recorded in `runtime_environment.json`:
Linux, Python 3.11.17, OR-Tools 9.15.6755, NetworkX 3.6.1, NumPy 2.4.6,
SciPy 1.17.1 and defusedxml 0.7.1. The archived source includes `requirements.txt`;
use the recorded actual package versions when reproducing this run, rather than
assuming that the older requirements file alone identifies the environment.

The following Linux commands create a fresh output directory containing only
the frozen inputs, manifest and model plans. Set `RESULTS` to the absolute path
of the delivered `formal_v4` directory, and use a fresh `runtime` and `replay`
directory. These commands do not call a model API.

```bash
export RESULTS=/absolute/path/to/results/round3b_final/formal_v4
mkdir runtime replay
tar -xzf "$RESULTS/frozen_runtime.tar.gz" -C runtime
cp "$RESULTS/manifest.json" "$RESULTS/requests.json" replay/
cp -R "$RESULTS/inputs" replay/
cd runtime
export PYTHONHASHSEED=0 N2S_PROFILE=r3 N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=2
export PYTHONPATH=src:.
python scripts/run_align_final.py plans --out ../replay \
  --reuse-plans "$RESULTS/plans" --no-new-calls
python scripts/run_align_final.py run --out ../replay --workers 3
python scripts/run_align_final.py latency --out ../replay --workers 3
python scripts/run_align_final.py report --out ../replay
python "$RESULTS/report_analysis.py" ../replay
```

The final read-only command rebuilds `raw_display_comparison.csv`, `paired_deltas.csv`,
`analysis_summary.json` and the detailed plan/consumption/latency tables. The normal
driver `report` command alone produces only its basic `comparison.csv` and `summary.json`.

For a single saved-plan entry-point check, replace the `run`, `latency`, `report`
and `report_analysis.py` commands with the following command in the same fresh
output directory:

```bash
python scripts/run_align_final.py job --out ../replay \
  --cid al_five_transistor_ota --method anchor_v3 --seed 0 \
  --group primary --target 24
```

The `plans` command above copies and validates all twelve archived responses by
exact request hash and records zero newly incurred calls. It fails if an exact
response is missing; `--no-new-calls` forbids contacting the provider. No API key
is required for this replay. The driver checks the input and runtime hashes before execution and prohibits
API calls inside layout workers. It refuses to overwrite a completed job;
`run` resumes already completed rows instead of silently regenerating them.
Results include attempted evaluations, distinct drawing hashes, selected
candidate lineage, raw and display drawings, and certificates obtained by
reading the saved files. Time limits can yield incomplete budgets on a different
machine, and search wall times depend on concurrent scheduling. Such a run must
retain its actual budget status instead of being labelled an equal-budget run.

Fresh model sampling is a different experiment. Configure `DEEPSEEK_API_KEY` in
the environment or the existing `~/.n2s_env` file. The frozen client uses the
official `https://api.deepseek.com/chat/completions` endpoint for DeepSeek models;
the manifest records it. With the same frozen runtime and deterministic
environment, the following commands create a separate run and issue fresh
requests:

```bash
python scripts/run_align_final.py prepare --out ../fresh --phase formal \
  --data "$RESULTS/inputs" --reference-manifest "$RESULTS/source_manifest.json" \
  --model deepseek-flash
python scripts/run_align_final.py plans --out ../fresh
python scripts/run_align_final.py run --out ../fresh --workers 3
python scripts/run_align_final.py latency --out ../fresh --workers 3
python scripts/run_align_final.py report --out ../fresh
```

The source fixes thinking enabled, high effort, temperature 0, 16384 output
tokens, timeout 180 seconds and at most two HTTP attempts. The fresh run incurs
new requests and must not be reported as a replay of the archived responses.
Any invalid or failed supplied response must retain its recorded fixed fallback
instead of being replaced; inspect the preserved plan status and API ledger.

The twelve original SPICE files are redistributed with their upstream license
and credits in `inputs/`, pinned to ALIGN-public commit
`8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18`.
