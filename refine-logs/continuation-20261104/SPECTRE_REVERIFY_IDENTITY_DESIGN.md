# A104: preserve explicit Spectre context in public draw.io reverify

2026-11-04. Astra read-only design; same-family/provisional. This repairs an actual
supported input, rather than relabeling a checker failure as unsupported source.

## Evidence and scope decision

`continuation/hierarchy-annotation-contract-01/spectre-case-device-identities/`
contains the actual source, correct and identity-swapped drawings, and reports.
The source explicitly parsed as Spectre has distinct R1/r1/R2/r2 instances and
Alpha/Beta branch nodes. Correct saved extraction preserves all four names and
the pinned mapping is identity. The swapped actual file maps Alpha/Beta across
branches. Correct public hierarchy verification nevertheless fails through
DuplicateInstance, VisibleTextMismatch and subsequently annotation correspondence.

The parser and actual R3 extraction already represent this circuit correctly.
There is no missing model, terminal-role authority or unknown source construct.
This is a reverify context-propagation defect and should be fixed as A104. Preserve
the A103 checkpoint and negative evidence; do not turn failures into passes by
ignoring any public reverify error.

## Actual causes

In `src/n2s/reverify.py`:

- `_reverify_drawio` constructs `src_names` and duplicate-instance keys with the
  default-SPICE `_fold`; `_identity` does the same. Case-distinct names collapse
  before the display plan, so the visible text can be compared against a different
  source identity.
- `DrawioDoc.normalized()` deliberately unwraps object cells for the bare geometry
  reader and does not retain their provenance header. The later `extract(sch)`
  therefore loses the original Spectre interpretation and may also inherit the
  environment's extraction mode. Fixing duplicate detection alone is insufficient.
- Reference lookups and the fallback visible-text parser also use defaults.
  `_strip_inst` creates a fresh Device without its original dialect, which can
  make the typed diff compare a Spectre model token under SPICE case semantics.

## Bounded implementation

Own the `reverify.py` draw.io path and, only as needed, the optional dialect
forwarding argument in `extract.py`; add focused tests. Do not change parser,
source adapter, global `_fold` defaults, generation, source schema or native
translation. The new behavior activates from an explicitly parsed source Circuit
whose dialect is in the existing CASE_SENSITIVE set. Current normalized-SPICE
sources, ordinary default callers and frozen R2 behavior remain unchanged.

1. Establish the explicit source interpretation once for this call. Use its
   dialect for source identity lookup, `_identity`, duplicate visible-name keys
   and actual instance-reference lookups. Add an optional dialect argument to
   private `_identity`, preserving its default. Do not infer aliases or normalize
   identifiers by spelling. Source instance identity only identifies the device;
   its terminals, model and parameters must still come from the actual file.
2. The bare actual-geometry extraction must retain that interpretation. Prefer a
   keyword-only `dialect=None` forwarding argument on `extract`, passed to the
   existing `extract_drawn(..., dialect=...)`. Keep every default call unchanged.
   The explicit Spectre reverify call selects R3 naming/canonical extraction and
   the known source dialect, independent of N2S_PROFILE. This is interpretation
   context, not copying source pins or creating a provenance/header record in the
   drawing. Never write source expected values into actual cells or the netlist.
3. Stored actual-cell Devices and temporary diff copies must retain their known
   interpretation dialect. The display plan already supports a Circuit dialect;
   do not replace its comparison with permissive string matching. The fallback
   actual visible-text parser and actual numeric/cached-value consistency checks
   must use the same known dialect where they currently hardcode SPICE, so a
   locally fixed identity path does not immediately reinterpret its actual token
   values inconsistently. This adopts no new numerical semantics: use the existing
   Spectre parser/canonicalization rules on actual tokens only.
4. Preserve the A103 source-dialect annotation comparator, pinned graph identities,
   raw typed count, full-public-result AND and missing-correspondence failure.
   A wrong-case name, exchanged identity or changed model/value is not excused
   merely because the topology is isomorphic.
5. Keep changes limited to the active draw.io/hierarchy path and necessary helper
   copy semantics. Do not mechanically replace every `_fold` in the module or
   claim new native-xschem Spectre translation/model support. The default/no-source
   behavior and other repair APIs remain unchanged unless a separate actual
   counterexample establishes a necessary extension.

If an implementation uses another equally narrow way to carry the explicit
dialect into the bare actual extraction, it must preserve the same authority and
default behavior. Copying expected source device data or manufacturing a source
header is not such a method.

## Acceptance

Use the existing actual source and drawings, not merely synthetic graph objects:

- Correct R1/r1/R2/r2 Spectre drawing: full standalone reverify and shared hierarchy
  verifier both pass, with all case-distinct instances and source-pinned annotation
  mapping preserved. Independent saved pin/attribute checks still pass.
- Identity-swapped saved drawing: public verification remains false with actual
  mismatch evidence. Wrong-case annotation remains false. A real duplicate exact
  instance spelling remains false; fixing case distinction must not disable
  duplicate detection.
- A small case-distinct custom-model fixture establishes correct visible model
  tokens pass and a wrong-case model change is rejected. Verify model-related
  typed diff output is not corrupted by a temporary Device losing its dialect.
  Reuse the existing source-schema authority; do not invent a numerical model.
- Standard SPICE single-instance case-equivalent renaming remains equivalent;
  case-only duplicate SPICE instances remain duplicates. Existing normalized-SPICE
  and R2/default tests retain their prior results and saved bytes.
- Run the actual Spectre positive/negative under both environment profiles. The
  supplied source context, not the ambient profile, determines this public R3
  interpretation. Source/actual files remain unchanged during verification.
- Re-run A103's actual controls and the four current source-hierarchy positives,
  then the already planned final regression. No layout search, rerouting or new
  numerical campaign is necessary.

Do not claim complete support for every Spectre construct from this bounded
identity fix. Conversely, this concrete valid case must not remain hidden behind
an unsupported-source label merely to finish packaging.
