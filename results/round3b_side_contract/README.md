# R3 horizontal attachment contract correction

This is an engineering regression using the original DEV `al_linear_equalizer` response, **not a fresh model experiment or a replacement formal result**. The superseded `formal_v3` runtime and results remain unchanged. The only production source change here is `probe/m3/agent.py`; grammar, placement objective, search budget, selection and rendering are unchanged. Source and fixture hashes are in [evidence.json](evidence.json).

Production prompts now explicitly allow `side=left/right` (aliases `L/R`) for horizontal attachments. The reference frame is the host's local coordinates before host-block and final direction mirroring. Vertical placement belongs in each arrangement's `top`/`bottom` lists. Accepted attachments take precedence over an attached block's order/band/mirror fields; the prompt asks the model to avoid those conflicts. Unknown or missing side rejects the attachment and retains valid arrangement fields. The historical nonproduction prompt/cache oracle and validator are retained for reproduction only.

The original DEV response requested `blocks[1].side="bottom"`, `attach_to="B1"`, with three distinct bottom/main/top arrangements. Previously all three became right-side satellites. They now remain three distinct arrangements with no satellite. Raw input is unchanged. This verifies deterministic handling of a formerly ambiguous response; the new production prompt requires fresh model requests.

`validation_repairs.attachment_audit[]` preserves the original block, raw target/side, accepted/rejected reason and effective target/side. Its per-proposal `arrangements[]` records requested fields, effective location, overridden fields, precedence and the side after host mirroring. Final direction mirroring is separately recorded in `planning_audit.direction_mirror_applied`. `attach_rejected` counts rejected requests, `side_invalid` counts otherwise eligible requests rejected for side, and `attachment_precedence` counts block/proposal combinations with fields overridden by an accepted attachment. `repairs` was already a mixed JSON object; the existing plan and row serialization paths retain this additional detail.

Validation: **49 passed in 17.80 s** across the new attachment tests and existing arrangement, blockwise placement, unique-budget and soft-constraint deduplication tests. The final two serialization/legacy-context tests then passed in **6.03 s** after adding persistent row evidence and an explicit missing-`cfg` assertion. Actual left/right CP-SAT leaf precedence and composed device positions are checked, including host-mirror reversal. No API was called. See [attachment.log](attachment.log), [attachment.xml](attachment.xml), [serialization.log](serialization.log), and [serialization.xml](serialization.xml).

The bounded real-search smoke uses one routed candidate only, to check the production row/audit serialization path. It does not evaluate whether the three model proposals improve geometry. The raw-response three-arrangement validation and actual left/right placement checks are separate tests. Saved output and diagnostics are under [artifacts](artifacts/), including [linear.row.json](artifacts/linear.row.json), [linear.candidates.json](artifacts/linear.candidates.json), [linear.attempts.jsonl](artifacts/linear.attempts.jsonl), and [linear.drawio](artifacts/linear.drawio). Exact electrical/visibility outcomes are recorded in the row and evidence JSON.

Run from the repository root with the locked Python environment and OR-Tools installed:

```sh
export PYTHONPATH=src:.
export N2S_REPO="$PWD" N2S_DEV="$PWD" N2S_PROFILE=r3
export PYTHONHASHSEED=0 N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python -m pytest -q tests/round3/test_M3_attachment_contract.py \
  tests/round3/test_M3_arrangement.py tests/round3/test_M3_blockwise.py \
  tests/round3/test_unique_budget.py tests/round3/test_search_constraint_dedup.py
```

Server evidence was generated with Python 3.11.17 in the isolated `codex_20261015b/side_contract/tree`; the executable was `/media/lenovo/data2/anaconda3/envs/n2s/bin/python`. The original response fixture is `tests/round3/fixtures/dev_linear_side_plan.json`; its original prompt hash and exact canonical plan hash are retained. The fixed ALIGN source is `data/raw/align_examples/linear_equalizer.sp`.
