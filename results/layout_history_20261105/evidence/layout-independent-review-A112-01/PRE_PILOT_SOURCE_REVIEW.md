# A112 pre-pilot source review

**PASS for the frozen source only; same-family/provisional. Root must issue the sole-pilot GO. No A112 drawing is accepted yet.**

Reviewed freeze: `layout-executor-A112-preflight-02/PREFLIGHT.json`; protocol: `layout-executor-A112-pilot-02/PROTOCOL.json`. All 441 current Python files match the frozen manifest. Final `place.py` SHA256 is `b1a0756d807469553d889ab59b37142c2c8dab721e6888de041beaf8bea1bee6`. The independently frozen expectations remain unchanged.

Independent review found a real bounded reporting discrepancy in freeze01: bulk4 plus body_source/body_final reported LT3 although the renderer forces 4T. The preserved initial matrix demonstrates it; the minimal freeze02 correction mirrors that rule. Only place.py and its dedicated test changed. The repeated independent matrix now has zero glyph-report mismatches and zero clearance failures across 64 polarity/reflection/configuration cases and 23,040 source-only inequalities. No routing or candidate search ran. Independent A109/A112 tests: 58 passed, zero skipped.

The helper uses actual source-role D/G/S positions and R3 reflection semantics, declines unsupported glyphs, and restricts the bridge to strict integer interior rows. The minimum pitch and nonnegative affine/monotone expansion argument is valid for these standard shapes. Fresh proof/context comparison, conservative declines, shared pre-hash application and original median ordering are intact. Typed optional group metadata preserves key types and membership while stabilizing order. The exact captured A109 selected legacy hash and complete placement/report fields still match original source.

The actual drain-side fields in the runner are diagnostic: they do not control pipeline_status. Therefore final acceptance must independently require the actual saved/native/pixel predicates, including X0, rather than treating pipeline passed as sufficient. The unchanged one-pilot budget is seed 0, 4 unique, max 64 attempts/180 seconds. All final-device, ordered-role, formal, attribute, visible-ink and mutation checks remain outstanding until the new artifact exists. A109 stays FAIL/no adoption.

Requested reviewer: gpt-6.1-sol. Actual reported model/effort: null. This is not original-foundry numerical validation or an unseen generality result.
