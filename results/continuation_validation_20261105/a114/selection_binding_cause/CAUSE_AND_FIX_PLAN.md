# A114 OTA selection-binding failure: read-only cause and bounded fix plan

The exact failure is a reader/writer provenance-schema mismatch. No saved file was changed or regenerated for this analysis. No normalizer, scorer, generator, native tool or `read_selected` invocation was executed.

## Exact trigger

`scripts/r4_export_deliverables.py:54–59` accepts only the legacy selected-artifact base fields plus `normalized_file` and `normalized_sha256`. `scripts/r4_run_designer.py:405–413` additionally writes A111's `direction_frame`, `final_sha256` and `DCO_artifact_sha256` whenever the frame is resolved_actual. The real OTA record contains exactly those three extra fields. All base values match. The set-difference guard therefore raises the recorded error before the normalization/body/geometry checks run.

This is not evidence that the OTA's selected bytes were accidentally mirrored. Candidate2/proxy0 records `requested=false`, `applied=false`, `reason=not_required`, `mirrored=false`, `norm_ok=true`; row `dir_mirrored=false`, `dir_ok=true` agrees. Raw candidate, its accepted file and selected_normalized.drawio all hash to:

`2856176404eddf5739036eb3b8a995b8c2af98e26444c6bcc33753b569fb7f1d`

The final selected.drawio is a separately recorded body-final derivative, converting m0/m1 from nmos4 to nmos_lt3, and hashes to:

`741897e350712392045e0e4c5fc9744465dde842961094255401161ecd813f0e`

The recorded final hash matches. These are static byte/metadata observations, not a new validation run. Existing reports show the selected/final reference observers, presentation and native checks passed. The final X=1 remains an independent failure of the registered OTA X0 requirement; correcting this provenance reader cannot upgrade that layout result.

Candidates0/1/3 instead record a proposed mirror rejected by A114's reference postcondition and retain their raw parents with mirrored=false/norm_ok=false. They illustrate why a consumer must distinguish an unsuccessful requested transform from an accepted transform; they were not selected here.

## Smallest safe source change, after the source hold releases

Own only `read_selected` and focused selected-export tests. Keep the exact legacy path unchanged. Add a narrowly gated resolved_actual schema branch; do not delete the producer's new fields and do not relax the unknown-field check globally.

For the resolved_actual branch:

1. Require matching row/artifact frame and the supported recorded R3/object/cert execution context. Require exactly the documented legacy fields plus the three A111 fields; reject unknown or missing required fields.
2. Check real selected file SHA against both artifact.final_sha256 and row.final_artifact_sha256. Check normalized file SHA against artifact.normalized_sha256, artifact.DCO_artifact_sha256, row.DCO_artifact_sha256 and row.selection_artifact_sha256.
3. Load exactly one selected candidate record from candidates.json. Require its index, raw filename/hash and accepted filename/hash to match the selected row. Bind the raw file to row.raw_candidate_sha256 and candidate.sha256/raw_sha256; bind the accepted file byte-for-byte to selected_normalized.drawio. Keep path names fixed, with no arbitrary path traversal.
4. Require selected candidate accepted_direction mirrored/norm_ok to agree with the row flags. Never infer successful mirroring merely from requested=true. A rejected request with a verified unchanged parent remains eligible when its actual flags are false; its raw and accepted bytes must agree.
5. Keep the deterministic authorized-transform geometry check: if actual mirrored=true, the accepted normalized geometry must be the actual reflected raw geometry; otherwise it must match the raw geometry. This check is not another normalizer invocation or scoring pass. Prefer the already saved accepted artifact as the normalized view authority, then validate its raw/transform relationship.
6. Retain the existing body-final structure, ordered-pin/attribute fidelity, electrical and visibility checks. The final artifact must either match normalized geometry or satisfy the existing bounded body transform. Retain independent A114 required-layout checks in generate_pair; no native pass or producer flag bypasses them.

This adds verification for fields the producer already promises. Simply widening the whitelist without validating their values would leave the actual-frame contract incomplete.

## Future focused tests, not executed here

- Existing legacy/R2 selected-export tests unchanged.
- Saved-fixture resolved_actual positives: unchanged accepted direction; successful reflection; rejected reflection retaining a valid parent; accepted body-final derivative with distinct final hash.
- Each wrong/missing frame, raw hash, accepted hash, normalized hash and final hash fails before acceptance. Unknown metadata still fails. Candidate index/path substitution fails.
- Fabricated flags with geometry inconsistent with raw/accepted files fail even if the attacker recomputes metadata hashes.
- A rejected A114 mirror cannot be selected by claiming requested=true means applied=true. Valid parent rejection records remain distinguishable from invalid parents.
- A source-preserving body transform still passes the existing native-independent structure guard; a changed terminal/model/value or unrelated geometry does not.
- A fixture exercising the actual persist_selection→read_selected consumer seam prevents this whitelist/schema drift from recurring. The earlier A114 pure pipeline test stubbed read_selected and therefore did not cover that seam.

No new search, native rerun or rescoring is needed to test this consumer fix. Any authorized post-hold review of the already saved OTA files must remain a new diagnostic receipt and must not overwrite the original failed run or its X1 finding.

`CAUSE.json` records the exact observed values, pure guard predicate and hashes for source and evidence files. The dual window was still running at task assignment and was not inspected in this report.
