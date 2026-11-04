# Native physical-format contract — bounded P1 repair, 2026-11-04

Goal: prove that every actual emitted device's node fields come from that saved symbol's physical pins. A format substring or inventory count cannot prove this. Keep existing saved-source/native named-pin and full-attribute checks; this guard is an additional necessary condition. Same-family design review is provisional.

## Audited local evidence

Inspected `src/n2s/eda/native_artifact_guard.py`, the stock/generated/PDK writer in `xschem.py`, and actual installed symbols under `/workspace/n2s-cloud/eda/share/xschem/xschem_library/devices`, `/workspace/n2s-cloud/nsx-toolchain/pdk/sky130A/libs.tech/xschem/sky130_fd_pr`, and the corresponding `ihp-sg13g2/sg13g2_pr` directory.

Actual supported-format examples:

- Stock res/capa/ind: `@name @pinlist @value m=@m`.
- Stock MOS: `@spiceprefix@name @pinlist @model w=@w l=@l @extra m=@m`.
- Stock source: `@name @pinlist @value@savecurrent`; F/H sources add `@vnam` after their two physical nodes.
- Generated devices: `@name @pinlist @model` or `... @value`, with keyed attributes added by the writer. Real hierarchy child symbols use `@name @pinlist @symname`.
- SKY130 nfet/pfet stock simulation format has multiple `+` continuation lines; its LVS format is one line. The project's writer overrides both formats where needed.
- IHP MOS/BJT libraries include literal `M@name` / `Q@name` LVS heads, while simulation uses `@spiceprefix@name` with X.
- Stock `cccs.sym` and `ccvs.sym` both declare `type=vcvs` despite F/H names and two pins. Do not introduce a false rejection by treating that metadata as an exact primitive-prefix schema.
- Raw IHP `rsil.sym` has two physical P/M pins but simulation `@spiceprefix@name @pinlist @body @model ...`. The extra body node has no physical pin. This is **unsupported under this strict physical profile**, even though it contains `@pinlist`; do not invent a body terminal. Generated complete multi-pin wrappers remain supported.
- IHP five-terminal BJT's raw Q LVS format is not valid Q5 evidence. Existing producer rejects unsupported five-role BJT; this guard must not quietly legalize it. X5 is a different, explicitly defined interface and requires all five physical pins and the usual source/native checks.

## 1. Select the actual effective format

Give the guard an explicit `lvs`/`simulation` mode from the tool invocation. Resolve instance overrides before symbol metadata. Simulation checks its effective `format`. LVS checks nonempty effective `lvs_format`, falling back to effective `format` only under the tool's actual fallback rule. Do not select LVS format during a simulation check, or pass simulation because an unused LVS format is safe.

Audit each mode actually used; retain its effective key/string and symbol path/hash in the receipt. Preserve actual embedded-symbol precedence. Unsupported ambiguous precedence or dynamic format selection fails closed.

## 2. Lex a small SPICE-card language, do not evaluate Tcl

Use a scanner for quotes, braces, escaping, whitespace, line boundaries and comments. Remove full-line `*`/`;` comments and tool-recognized inline comments outside quoted/braced content; quoted content remains data, never a pin reference. Resolve legal leading `+` continuations into the prior device card. Require **one** device card, not an additional device/directive card. Reject unterminated quotes/braces and unsupported escapes rather than guessing.

For the pin-bearing head and terminal segment, tokens must be plain, unquoted and unbraced. Reject Tcl evaluation, conditionals, alternate formats, dynamic node expansion, concatenated node placeholders, or macros requiring an interpreter. Do not try to implement all Xschem formatting in this repair.

An inline comment containing `@pinlist` is ignored by the scanner and cannot authorize literal node fields. A quoted string or `foo=@pinlist` token cannot authorize them either. Support real SKY `+` parameter continuations; do not confuse those with a second element card.

## 3. Finite device-card grammar

After lexing, admit only:

`HEAD TERMINALS TAIL`

`HEAD` is exactly `@name`, `@spiceprefix@name`, or a supported single literal SPICE element letter followed by `@name` (observed M/Q, and the same finite device-letter set if exercised by tests). The saved effective `name` is one nonempty token. `spiceprefix` is empty or one supported literal element letter. Compute the emitted instance name by this restricted concatenation and require it to match the actual emitted local element identity. Do not let `@name` appearing later in a card stand in for a valid head.

`TERMINALS` begins **immediately after HEAD** and is exactly one of:

1. One standalone `@pinlist` token, expanded in the actual symbol's physical pin order.
2. Exactly N standalone `@@PIN` tokens, each referring to an actual physical pin, every physical pin exactly once. Their order is the emitted SPICE node order. No missing, duplicated or unknown physical pin is allowed.

Reject mixed `@pinlist`/`@@PIN`, literal nodes, quoted nodes, parameter assignments, scalar `@attribute` nodes, concatenated names, or a marker that appears only after the node segment. All physical pin names must be unique and unambiguous. Keep the actual ordered physical-to-native role mapping in the audit receipt.

`TAIL` is the model/master/value/parameter/control-branch portion of the supported primitive syntax. It does not contribute physical nodes. Existing writer forms `@model`, `sky130_fd_pr__@model`, `@symname`, `@value`, `@vnam`, scalar keyed attributes and the observed `@value@savecurrent` suffix are compatible with this boundary. A node placeholder in the tail does not count as a terminal. Unsupported tail constructs that alter the node segment or emit another card fail closed.

Prefer passing the **actual parsed local element records**, not only their names, to the guard: emitted name, actual element letter, ordered node list/count and kind/model where available. These records must come from the actual tool invocation before source/name restoration. This permits a direct check that the physical terminal block fills the actual primitive's entire node segment, including X calls. It detects an extra `@body` after `@pinlist`, not just a missing marker.

If a minimal implementation keeps a name-only API temporarily, it must validate the tail against a finite model/value grammar and reject variable-arity X formats whose complete node segment cannot be proved. Do not label a name-only substring repair complete.

## 4. Primitive arity and type checks

Use actual emitted element syntax, then actual parsed node count, rather than only the symbol `type` string:

| Element | Required physical node count |
|---|---:|
| R, C, L, D, V, I | 2 |
| E, G | 4 |
| F, H | 2, followed by the controlling branch reference |
| M | 4 |
| Q | 3 or 4; not 5 |
| X | exactly the actual parsed defined/registered call interface, all physical |

Use only the project's already-supported primitive forms. Behavioral B sources, pinless mutual K couplings, bus replication or other syntax need their own demonstrated contract; otherwise report unsupported, not physically verified. Do not silently discard them from inventory.

The same symbol category can legitimately emit X for a PDK wrapper or M/Q/R for a primitive/LVS form; actual mode, format and registered interface decide. Keep the current independent source/native ordered-pin, kind/model and complete-attribute checks as the final identity gate. This avoids an inaccurate universal type-to-letter table while still rejecting wrong prefix/arity. The F/H stock type typo above is a concrete compatibility test.

## 5. Context cells are a separate finite contract

Keep pure `.model`, `.param`, declared global/context and known supported analysis directives legal, with normal continuations. Device cards, `.subckt`/`.ends`, control-language execution and connection-changing directives such as `.connect`/`.alias` cannot substitute for drawn electrical structure. Do not keep the current rule “any dotted line except four keywords is context.” Define an explicit supported directive set from the context the writer actually emits.

An `.include`/`.lib` is not proven model-only from its first line. In this repair, default to unsupported inside a saved native context cell unless an existing explicit audited model-library mechanism supplies its resolved content/provenance and separates numerical models from drawn topology. The external, explicitly supplied numerical testbench/model bundle is a different authority; do not call it a physically drawn device. Do not add a new general include resolver or broad execution audit in this task.

Preserve the existing actual element inventory comparison, and reject duplicate/missing physical/emitted instances. Do not treat expected source devices as the inventory input.

## Bounded validation and freeze gate

Positive fixtures should cover actual stock R, E/G, F/H, M, Q3/Q4, a generated X wrapper, real SKY simulation/LVS overrides, a literal IHP LVS head, a real hierarchy child, and a supported explicit-`@@PIN` equivalent. Verify the active mode independently. Existing strict saved/native and real-PDK positive suites must still pass.

Negative actual-file witnesses:

- The current detached-resistor `@name p __n2s_node_gnd @value ; @pinlist` repro: physical guard fails even though native/OP matches the source.
- Move the marker into a quoted value, parameter assignment, brace expression or full-line comment; reject literal node fields.
- Partially physical nodes, duplicated/unknown `@@PIN`, terminal placeholders only in the tail, two cards, extra X body node, Q5 and malformed continuation.
- Safe LVS/unsafe simulation and the reverse: each run judges its own effective format; instance format overrides cannot be ignored.
- Existing source-code body replacement; connection-changing context; unreviewed include; missing real child file. Mutation-target absence is an audit error, not a successful rejection.

The fixed positive physical device moved off its wires must still fail ordinary native fidelity when its genuine pin-driven format is retained. This separates the guard's format proof from the electrical gate.

Freeze when these bounded witnesses and the existing required structural/PDK positives pass, then rerun the shared guard on the actual saved delivered flat/hierarchy bundles. No new layout or model campaign is required. Store `unsupported` distinctly from a passed physical proof, and preserve historical false-positive reports as superseded evidence.

This task changed no framework source. Implementation ownership remains with the shared guard owner; actual-node records/mode plumbing should be coordinated with existing flat and hierarchy caller owners.

## Bounded extension: existing two-winding K producer

The existing producer already writes a real `devices/k.sym` C record, and `test_EDA_xschem.py::test_coupled_windings_keep_their_order_and_k` exercises it. The installed symbol has `type=coupler`, zero pins and exact format `@name @L1 @L2 @K`; the saved instance carries `name`, `L1`, `L2`, `K`. Its rejection as an unknown symbol type is a compatibility regression, not missing source authority. This extension supersedes the blanket unsupported K statement above **only for this finite two-winding reference form**.

Add a separate reference-element branch, not a waiver of the terminal grammar:

- Require an actual saved C record with `type=coupler`, zero pins and the effective single-card format exactly `@name @L1 @L2 @K`. Apply the same mode selection, lexical and ignore checks. The name must be a valid K-prefixed token. Other pinless symbol types or literal/code-based K replacements remain unsupported.
- Read the effective saved L1/L2/K properties. Compare them with the actual local raw-native K record's two ordered coil references and coefficient; extend the actual-element record adapter with those fields from the parsed tool output. Preserve reference order and use the existing coefficient canonicalization, without substituting source values or introducing a new expression evaluator. A coefficient representation the existing parser cannot compare remains unsupported.
- In a second pass, require two distinct referenced identities, each uniquely present as an actual two-pin L element with a real saved physical coil that passes the ordinary terminal guard. Resolve only within the actual local cell and actual emitted identities; do not consult expected source incidences or infer a coil from its name. Forward references are legal. More-than-two/cross-scope forms remain outside this bounded addition.
- Count K in the same physical/actual instance inventory and report it as `reference_only_coupler`, not as a terminal-bearing device. The actual independent source/native `refs` fidelity check remains required, including coefficient and winding order.

Restore the existing two-winding positive, including generated dotted coils. Add actual saved/native negatives for a deleted K replaced by code, missing/non-L/repeated referenced coil, wrong coefficient, changed active format and reordered references. A fully consistent saved+native edit is judged against the source by the independent fidelity gate; the physical guard alone does not pretend to know the original source intention.

### Existing keyed primary values

Actual producer files use `@name @pinlist r=@r` and `@name @pinlist dc=@dc`, so a tail with zero positional primary fields is not inherently unsupported. Admit it only when a supported nonempty primary-value key is present: R/C/L respectively `r`/`c`/`l` (or an already-supported `value` form), V/I `dc`/`ac`/`value`. Other scalar attributes alone cannot stand in for a primary value; notably R's `l` is not its resistance. Keep the head, complete physical terminal block, actual arity, no-extra-card checks and independent actual-native full-value/attribute fidelity. Add the actual keyed producer positives and m-only/R-l-only/empty-value negatives; do not broaden this into arbitrary zero-primary tails or a new evaluator.
