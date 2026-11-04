# A043: explicit net-alias interpretation context for R3 extraction

Astra design-only approval, same-family / provisional. This is a bounded continuation of A042's strict ground semantics. No additional routing experiments are needed for this design.

## Contract

Add an optional net-alias mapping to `extract_drawn` and `extract`. The only production authority is the source parser's already established `Interface.aliases`, passed explicitly by the R3 pipeline and by source-backed reverify. A drawing opened without that context uses the existing behavior. Do not obtain the map from arbitrary hidden net hints, guessed ground-like names, reference pin incidence, model names, or the official reference image.

The map interprets visible net names under the source dialect; it does not create a missing wire, recover a deleted pin, infer a device, or supply an absent formal terminal. Thus `gnd -> 0` can make an actual visible `gnd` label and actual textless node-0 ground glyph denote the same net, when the parser has explicitly established that alias. The same strings remain separate without the map. `vss` and `agnd` stay distinct unless the authoritative map explicitly aliases them.

Default and empty-map execution must retain the old path, output, and statistics. R2 is unchanged. Do not add a generic hard-coded `gnd` heuristic. Do not replace the general `_fold` function globally: instance names, model identifiers, parameter names/expressions, subcircuit masters, device duplicate checks, and line grammar keep their existing dialect semantics. In particular, instance-name `_fold` sites around current extract.py lines 641 and 930 are not net-name operations.

## Scoped mechanics

Use a separate validated net-key resolver. Apply it only to actual visible label/port names, rail names and resolved glyph names, net-identity selection and reservation, net-valued hidden wire/dot/hport consistency checks, and `n2s_bulk` consistency. If hidden names canonicalize to the same value on two disconnected physical components, continue reporting `NetNameSplit`; canonicalized hidden metadata must never become a union operation.

A genuinely aliased resulting net must use the resolved canonical target as its extracted identity. Preserve the original drawn strings in `DrawnNet.display` and the alias/context trace, so a reviewer can see that the actual file displayed `gnd`, not a newly written `0`. Preserve nonaliased net spelling where the current naming rules already do so. Do not mutate the saved drawing, source IR, source netlist, or caller's alias dictionary.

Use the source dialect explicitly wherever context is provided. SPICE case folding may make `GND` match a declared `gnd` alias; Spectre must retain case sensitivity unless the authoritative map separately declares the other spelling. Parser aliases concern net identity only, not the formal interface's ordered declarations or device/model identity.

Validate a nonempty map before extraction. Resolve chains deterministically to a terminal name. Reject malformed/empty names, canonicalized-key conflicts with different resolutions, and nontrivial cycles. A trivial self-map may be accepted as a no-op. Do not break cycles by insertion order, ignore malformed entries, or silently replace invalid context with an empty map. A clear exception or existing fail-closed interpretation issue is preferable to a partly applied map. If the parser supplies canonically duplicate aliases that resolve identically, they may be coalesced deterministically; conflicting resolutions must fail.

An alias map does not replace the existing visible alias-cell requirement for textless nonzero global rails, nor suppress `AliasConflict`, `UnknownName`, or unresolved supply-glyph errors. An ordinary net label remains an ordinary label, even when it canonicalizes to `0`; typed-terminal and native ordered-boundary checks remain independent.

## Consumer scope and evidence

Keep implementation to extraction plus its two existing source-aware consumers. The pipeline passes `ref.interface.aliases` on its R3 canonical extraction call; reverify does so only when it has the source. Standalone helper callers remain context-free by default. Record the optional interpretation context only for nonempty maps so empty-map artifacts do not acquire gratuitous metadata changes.

Focused acceptance covers:

- a small valid parser-established ngspice `gnd -> 0` case through saved extraction, full pipeline/reverify, actual native export, and an explicit numerical bench;
- the same visible file without the alias context, demonstrating that no global name heuristic was added;
- a changed label to another real net, a real disconnection, and distinct `0`/`vss`/`agnd` cases remaining rejected or distinct as appropriate;
- Spectre case sensitivity, alias chains, self-map, conflicting aliases, and cycle refusal;
- an instance or model literally named `gnd` retaining its identity, and unrelated parameter identifiers remaining unchanged;
- empty-map/default regression output equality and frozen R2 behavior.

Do not expand this amendment into new parser alias inference, arbitrary global-rail recovery, source pin reconstruction, or a redesign of simulation applicability. Native structural and explicit-bench numeric checks continue to have their existing separate limits.

## Approved continuity follow-up

The net-only context may use a distinct optional `net_alias_dialect` rather than changing extraction's general dialect. This keeps the source dialect authoritative for alias keys while preserving existing device/model/parameter parsing. Pass it only with nonempty context and record it with that context.

A read-only check confirmed that `_declared_interface` recreates `Interface` without carrying the already parsed aliases. `parse_top` and one `_flatten_r3` branch call it after source net pins have already been canonicalized. `_Deck._fill_interface` independently restores its own authoritative aliases afterward. Approve a single-field constructor change in `_declared_interface`: `aliases=dict(getattr(c.interface, 'aliases', {}) or {})`. This copies only the same circuit's existing parser-produced map, prevents loss of interpretation context, and does not infer any new aliases or copy other interface fields. The deck parser's subsequent explicit assignment remains unchanged.

Test the selected-subcircuit path using `gnd` internally, rather than introducing a formal-port alias experiment: canonical device pins and the alias context must survive `parse_top`, extraction, native validation, and the explicit numerical wrapper. Cover the flatten-with-output-ports branch and independent dictionary ownership. Empty maps and R2 retain their behavior. Formal `GND`/`0` positional interface rules are outside this follow-up; preserve their current declarations and checks.
