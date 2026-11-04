# Unavailable original include — bounded disposition

2026-11-04. Same-family Astra design review, provisional. No source/framework edits.

Follow-up after the original freeze: a bounded public release/history search is now complete. The original contributor's initial public history already contains r1p7, and no authenticated r1p3 candidate was recovered. The native-context and simulator blockers remain unchanged. See [the new recovery audit](ASAP7_R1P3_PUBLIC_RECOVERY.md). The no-recovery instruction below records the historical freeze, not a current permission requirement.

Keep `cdb_lfa_five_transistor_ota_v2` **blocked at the complete native-context obligation**. Do not weaken the finite native physical guard, remove the directive to manufacture a passing artifact, or start an include/model recovery campaign during this freeze.

Evidence: line 13 of `data/align_pairs/cdb_lfa_five_transistor_ota_v2/2019_10_01_5t_OTA.sp` is:

```
.INCLUDE /project/design-kits/OpenSource_PDKs/ASAP_7nm/asap7PDK_r1p3/models/hspice/7nm_TT_160803.pm
```

The saved native schematic preserves the same directive in `n2s_testbench`; the exact included bytes are unavailable. The original source is a whole deck, and `.INCLUDE` does not assert that its contents are exclusively model declarations. Its path/version/basename cannot establish contents, provenance identity, or absence of further topology-changing statements. A publicly available same-name file would not establish identity with this missing original.

Report the axes separately:

- Input preparation: admitted under the recorded explicit-device structural interpretation; retain the unresolved dependency.
- Actual drawing and actual native explicit-device comparison: retain the evidenced **11 named devices / 34 roles / complete attributes passed** result.
- Complete native artifact/context: **unsupported/blocked: original external include unavailable and not audited**. The strict overall gate remains non-passing.
- Numerical simulation/original-PDK equivalence: **not simulatable/unproven**, not a pass.

This is not evidence that the eleven drawn devices have wrong connectivity. It is also not evidence that the original complete deck is fully verified. Keep the original eight source-preparation blockers and this admitted-case native-context blocker in separate accounting categories; do not claim that all admitted/delivered cases pass the complete current profile.

Retain the original and current saved files, their hashes, the include spelling/source location, the previous narrower passing report and the new unsupported-context receipt. A report may classify this reason as unsupported rather than an electrical mismatch, but must not change the acceptance Boolean or discard it from the denominator.

A future resolution requires authoritative recovered include contents and an explicitly audited model/context mechanism with provenance and actual tool checks. That work is outside this bounded freeze. No derivative model-stripped circuit or generic/open-PDK replacement is necessary to finish the present review honestly.
