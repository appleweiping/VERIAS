# Reproducing the frozen ALIGN / DeepSeek pilot

The authoritative generator is `frozen_runtime.tar.gz`, with every included source
hash in `engine_sources.json`. Its runner, launcher, `src/n2s` and `probe/m3` files
were frozen before the final run. Independent hierarchy/editor prototypes are
excluded because this benchmark does not import them. The subsequent reader-only
fix in the release is tested separately in `postfreeze_reader_replay.json`; it is
not silently substituted into this run.

`inputs/` contains the twelve original example decks, byte-identical to the pinned
ALIGN revision and hashes in `manifest.json`, plus the upstream license. Four
preselected dev cases ran first; the remaining eight are an acceptance subset of
the development-exposed ALIGN source, not an unseen dataset. Only the four dev
cases repeat at seed block 100. No outcome-dependent case selection or tuning was
performed after freeze.

Use the Python and package versions in `runtime_environment.json`. The repository
requirements are also copied as `requirements_source.txt`; they are source
requirements, not a claim about the actual installed package versions. Extract the
archive into a new working directory rather than running the current GitHub main:

```bash
mkdir frozen_engine replay_output
tar -xzf frozen_runtime.tar.gz -C frozen_engine
cp manifest.json requests.json replay_output/
cp -a plans replay_output/
cd frozen_engine
python scripts/run_align_deepseek.py preflight --out ../replay_output --data ../inputs
python scripts/run_align_deepseek.py run --out ../replay_output --data ../inputs --workers 6 --seeds 0
python scripts/run_align_deepseek.py run --out ../replay_output --data ../inputs --workers 6 --seeds 100 --ids five_transistor_ota,linear_equalizer,ring_oscillator,telescopic_ota_with_bias
python scripts/run_align_deepseek.py diagnostics --out ../replay_output --data ../inputs
python scripts/run_align_deepseek.py latency --out ../replay_output --data ../inputs
python scripts/run_align_deepseek.py report --out ../replay_output
```

Do not run `prepare` against only the twelve packaged inputs: the frozen manifest
also records the original strict audit of all 39 available ALIGN examples. Copy
that manifest and run `preflight` to validate the twelve actual inputs instead.
Local absolute input paths can change in metadata; compare circuit checks,
candidate decisions and metrics rather than asserting every serialized pathname
is identical. CP-SAT execution timing can also vary by environment.

This replay makes no API calls because it consumes the saved, validated plans.
Their usage and `live_calls` fields describe the original acquisition, not new
billed usage during replay. `llm_ledger.jsonl` is the original run's ledger. Ten
plans reuse exact prompt/model/parameter hashes from real earlier calls in the same
session; their provider model version was not saved by the old client. Two new
responses explicitly report `deepseek-flash`, while all requests use the alias
`deepseek-chat`. Do not describe all twelve as one confirmed provider version.

For a fresh API experiment, use a separate output directory and cache, copy the
manifest but not plans, and run `preflight` then `plans`. The existing private
credential environment is required; no credentials are included here. Fresh
responses may differ, so record them as a new experiment rather than overwriting
this evidence. The same response is reused across paired search seeds; those
repeats test search stability rather than model sampling variability.

`REPORT.md`, `ANALYSIS.json` and per-candidate artifacts retain failures, model
validation/repair counts, sources, deduplication, selected ancestry, constraints,
geometry metrics and runtimes. `verified` and `visible_full` are separate. The
default rule-only output is a diagnostic outside the equal-budget search arms.
Strong controls share the representation, caps and eligibility but use different
proposal generators; they do not exhaustively search an identical decision space.
The small latency-derived control is separate and does not guarantee identical
wall-clock time. Historical configured API cost estimates are not invoices; the
post-run analysis gives current documented Flash pricing bounds for the two
version-confirmed new responses.

The earlier `align_deepseek_pilot` run was invalidated because a parser defect
collapsed a declared two-transistor subcircuit. Its graphs/results are excluded
entirely; only exact unchanged prompt responses were reused. Changed prompts were
called again. The old run had twelve real API calls; this corrected run adds two.
