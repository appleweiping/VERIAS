# R3b v4: completed fair-budget ALIGN comparison

The fixed final run is complete: **48 primary jobs, 12 rule diagnostics and six
latency-budget jobs**, all under implementation
`825cbc25dd5df3b630c17757b33f57cf19bdf862`. The two primary arms each reached
24 genuinely unique routed outcomes in all 24 case/seed pairs.

DeepSeek produced **4 wins, 19 ties and 1 loss** in raw `J = X + Lw`.
Mean J was 4.833 versus 4.958 for the independent strong no-model control.
This is a small, mixed benefit: mean bends increased, and the linear-equalizer
seed-100 result regressed from J=0 to J=2. It is not evidence of universal
LLM superiority or improved human comprehension.

* Primary: 48/48 jobs verified and fully visible; all 96 raw/display files have
  zero severe defects or warnings.
* Single-candidate rule diagnostics: 12/12 verified, 11/12 fully visible.
  The filter retains three severe text-ownership failures in both file forms.
* Latency supplement: 6/6 verified and fully visible; four reached 48 unique
  outcomes, while the two 5T jobs stopped at 44/48 under the attempt cap.
* Final model sampling: 12 fresh `deepseek-flash` responses with thinking enabled
  and high effort; ten valid and two output-length failures retained under the
  fixed fallback. Both layout seeds reuse the same response once per case.

[Reviewed results and tradeoffs](REVIEWED_RESULTS.md) contain the full case table,
raw/display metrics, largest regressions, label burden, field consumption,
latency supplement and API accounting. The filter's selected diagram uses 20
wire-replacement label symbols; full visibility alone is not a readability claim.

The definitive machine-readable outputs are:

* [Aggregate results](formal_v4/analysis_summary.json),
  [case/seed/arm CSV](formal_v4/raw_display_comparison.csv), and
  [all paired deltas](formal_v4/paired_deltas.csv).
* [Latency comparison](formal_v4/latency_comparison.csv),
  [model identities and plan statuses](formal_v4/plan_summary.json), and
  [all HTTP attempts and costs](formal_v4/api_cost_audit.json).
* [Independent 120-file audit](file_audit/README.md) and
  [independent final model-consumption audit](CONSUMPTION_AUDIT_v4.json).
* [Frozen manifest](formal_v4/manifest.json),
  [complete delivery archive](formal_v4_delivery.tar.gz), and
  [774-file integrity check](FORMAL_V4_INTEGRITY.json).

The original [preregistration](PREREGISTRATION.md) and
[recorded engineering repairs](PROTOCOL_REPAIRS.md) remain separate. Interrupted
v2/v3 rows and development rows never enter the final primary table. V4 uses
all twelve corrected fresh requests; no previous response is relabelled as a
new request. All original ALIGN inputs, their upstream license and credits are
included, pinned to `8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18`.

## Offline replay without API calls

Use a fresh working directory and the actual package versions recorded in
`formal_v4/runtime_environment.json`. Set `RESULTS` to the delivered directory;
these commands preserve the original files and rerun the frozen responses:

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

The driver checks input/runtime/request hashes. `--no-new-calls` rejects a
missing exact response instead of contacting a provider. [RUN.md](RUN.md) gives
a single-case entry-point check and separate fresh-API commands; fresh sampling
is a different experiment and must have a separate result directory.

This fixed, familiar-source study does not establish unseen-source
generalization, a professional-reader advantage or a universal model advantage.
Other framework evidence remains separate: [hierarchy](../round3b_hierarchy/README.md),
[native xschem](../round3b_native/README.md), and
[Virtuoso adaptation with native execution not run](../round3b_virtuoso/README.md).
