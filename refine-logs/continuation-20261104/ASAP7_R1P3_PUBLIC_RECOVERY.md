# ASAP7 r1p3 bounded public recovery

Verdict: **blocked: no authoritative r1p3 version binding recovered**. No Git, source, native artifact, model profile or numerical result was changed.

The original contributor repository `vvashish/asap7_git` has a complete initial tree at `411feb8b81b6eee7d76c2b98fb7f5ab053d4d207` (2020), already under `asap7PDK_r1p7`. Its 13 current commit entries and empty tags list provide no r1p3 release. Its installation README explicitly declares PDK version 1p7 and BSD-3-Clause terms. ALIGN-pdk-asap7 now links the official OpenROAD source; it supplies no earlier version binding.

The exact initial-public file `asap7PDK_r1p7/models/hspice/7nm_TT_160803.pm` was fetched at that fixed commit and verified against tree Git blob `07b87dbdd03179beeec569c63313c4bf8c0dfdab`. It is 41,629 bytes, SHA256 `684708eec0f7d5960be1df6a045de811c8dd2d6b0e1ed7d0f805a3f697f262fc`, identical to the previously audited OpenROAD r1p7 file. It has eight model declarations and no lexical .include/.inc/.lib directive. These properties apply to those public r1p7 bytes only. The same basename and 2016 header cannot bind them to the missing private r1p3 path. Exact URLs, commit, Git blobs, SHA256 and retained license are in EXACT_FILES.json.

ASU HTTPS root returned 403; bounded Internet Archive CDX application-file r1p3 search returned an empty list; GitHub exact repository-string search returned zero, while issue search returned 422. These are access/search observations, not proof that no public r1p3 archive exists. Prior design review metadata in the sibling `asap7-r1p3-recovery-01` records the current official OpenROAD import/history checks.

The complete native-context obligation remains unsupported; original private bytes remain unknown. No public version-matched adoption candidate was found. Existing actual ngspice41 level72 incompatibility remains a separate unchanged blocker. Retain original include spelling and historical validation scope. Further resolution needs an authoritative versioned r1p3 release/manifest or the original owner's audited bytes; a public release still would not prove private byte identity without a binding record.
