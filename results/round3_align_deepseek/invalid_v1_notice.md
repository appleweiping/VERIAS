# Initial ALIGN pilot invalidated before completion

The run `r3/codex_20261015/align_deepseek_pilot` is invalid and must not be used as an accepted benchmark.

During independent input auditing, the parser was found to classify an explicitly defined `nfet2x` subcircuit as a primitive through a PDK-name regular expression. In `linear_equalizer`, two series MOS devices were replaced by one; the flat device count was 13 instead of 18. This is an input-semantics failure, even if a downstream drawing matches the incorrectly parsed IR.

The dedicated runner process group 88208 was terminated after checking the launcher, runner PID 88639 and its four child workers. Other server jobs were untouched. The original input manifest, all 12 real DeepSeek responses, prompts, ledger, code hashes and log are retained. No completed comparison result is accepted from this run.

After the parser fix and complete source audit, the pilot must use a fresh output directory and freeze a new manifest. A previous API response may be reused only if its model, parameters and complete prompt hash are unchanged. Changed prompts require a new real API call. No result-driven changes to the method, sample or prompt wording are authorized by this correction.
