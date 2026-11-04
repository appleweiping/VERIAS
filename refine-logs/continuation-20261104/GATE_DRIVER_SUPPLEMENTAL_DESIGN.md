# Gate-driver bounded structural supplement

2026-11-04. Astra design, same-family / provisional. Read-only source, actual
official-image and pinned declaration review; no production edits or new campaign.
This amends only the earlier decision to defer this particular supplemental case.

## Decision and scientific authority

**Proceed with one explicitly named, source-hash-bound structural supplement.**
The exact `pch_hvt` declaration has an authoritative PMOS D/G/S/B signature in
the pinned official ALIGN MockPDK; the actual circuit image independently
corroborates its unique shared-input PMOS branch and source/body tie. This is a
sound, explicitly adopted interpretation context for a review drawing. It is
**not evidence that the original design selected that PDK**, and is weaker than
the named-node image trace used for the comparator supplement.

Use wording **“official-MockPDK-schema-supported, image-corroborated structural
supplement.”** Do not call it recovered original PDK, exact named-image pin
equivalence, a 65 nm technology validation, or an HVT numerical validation.
Keep strict preparation at **47 admitted / 8 blocked**. Keep this case's strict
row blocked alongside the new supplemental result. No other case inherits it.

## Exact evidence

All upstream paths below refer to ALIGN-public commit
`8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18`.

| Evidence | Identity / observed content |
| --- | --- |
| `CircuitsDatabase/Sized_Netlists/Power_management/Gate_driver_DLDO/Netlist.txt` | Git blob `b82fb66761361150331235d8d799929e635ed2b0`; local original SHA256 `4622b6bbbb02d259ac2cead20bf5b6b6bdc5ad7eeec62a37206d1ef47c27e07d` |
| Same directory `Schematic.PNG` | Git blob `df5729c1544dd0d271ebd8d52776fbc39ac37d92`; SHA256 `4a3d0d63d550387e26272c5b6dee24f26fc97a9439726e7f7885513d7725fd47`; 893×958 actual transistor image |
| `pdks/Bulk65nm_Mock_PDK/models.sp:25` | `.model PCH_HVT pmos l=1 w=1 nf=1 m=1 stack=1 parallel=1`; SHA256 `605331a582edb3473921580fef162b381c56d6ba20a6ceddd2664ad8ebf0f748` |
| `align/schema/library.py:47` | PMOS `pins=['D','G','S','B']`; SHA256 `cd786ffd553595385a2817da170496aece1f1c883dadabf717012a95d5c02635` |
| `align/schema/model.py:55–65` | Derived model inherits the base pin list; SHA256 `8406c91b4f6e52d0f366ae3fc8fb362be0d9cf9bf820117d5f5d095f4b8e3511` |
| `align/schema/library.py:21`, `model.py:44` | Official library lookup/model naming uppercases names; this supports the exact `pch_hvt`/`PCH_HVT` name correspondence, not a prefix guess |
| `align/compiler/read_library.py:15–29` | Caller selects `pdk_dir`; models are not implicitly bound from all repository names. SHA256 `3b531885cba26309c68aa371ea16b21ea0d22811206cb4d4d33d4718f046a13c` |

These retained upstream bytes and manifest are in
`/workspace/n2s-cloud/remaining-primitives-sources/`; the independent fresh audit
is `/workspace/n2s-cloud/continuation/post-reconnect-blockers/REVIEW.{md,json}`.
Original source has no include/model binding to this MockPDK. Its unique unresolved
master occurs at physical line 20:

```spectre
M5 (Dout Din Vdd Vdd) pch_hvt l=60n w=120.0n m=5 nf=1
```

Actual image trace, approximate pixels in the unchanged image (review evidence
only, never generator inputs):

| Source index / role under the adopted schema | Source node | Image corroboration |
| --- | --- | --- |
| 0 / D | `Dout` | Lower PMOS lead `(356.5,331.5)` reaches the junction `(357.5,382.5)`, shared with M14's upper lead and the other pull-up branches. |
| 1 / G | `Din` | Left gate `(315,302)` has PMOS bubble and joins the same x≈244.5 gate riser as the adjacent NMOS M14. |
| 2 / S | `Vdd` | Upper lead `(356.5,271)` rises to the open end `(357.5,138)`; inward source arrow is visible. |
| 3 / B | `Vdd` | Separate body endpoint near `(356.5,302)` is physically tied back to the source column over y≈277–296. |

I viewed both original images. The transistor image has **no instance names, net
labels, model names or sizes**. The shared-gate PMOS/NMOS pair uniquely identifies
the source's M5/M14 pattern, while literal `pch_hvt` and dimensions come only from
the source. Open-end net names are a connectivity correspondence, not text read
from pixels. The two lower two-device NMOS stacks remain interchangeable in the
unlabelled image; the existing annotation documents its assumed assignment.
`Circuit_diagram_gate_driver.PNG` is an auxiliary resistor/switch abstraction and
cannot replace the ten-transistor reference. Retain this ambiguity on image/DF
reports; it does not make source-to-actual-artifact connectivity ambiguous.

## Finite implementation contract

1. Add an opt-in profile such as `align_gate_driver_official_schema_v1` with an
   immutable descriptor. Allow only the exact case/source SHA above, unchanged
   whole-deck scope, exact image SHA and pinned declaration-file hashes. Descriptor
   admits only `pch_hvt → pmos, [d,g,s,b], arity=4`. Its source-instance witness is
   exactly M5. Do not authorize `nch_hvt`, `pch_*`, another source, or another
   arity. No mutable arbitrary registry dictionary or generic guessed fallback.
2. Reuse `src/n2s/align_inputs.py`'s validated context pattern. A finite profile
   dispatch may share mechanics with the comparator, but the existing comparator
   descriptor/hash/profile semantics stay unchanged. `prepare_pair`,
   `registry_for`, `load_prepared` must validate and propagate the new profile
   consistently. Do not change `align_registry` or strict-source defaults.
3. Supply only kind and ordered roles. Preserve the original ten devices (four
   PMOS, six NMOS), all **40 ordered roles**, literal master and all parameters.
   In particular M5 retains `l=60n,w=120.0n,m=5,nf=1`; M4/M6 retain their actual
   `lr/wr/nr`, with no conversion to ordinary W/L or numerical resistor values.
   Import none of the MockPDK's `l=1,w=1,...` defaults, model values or prefix.
4. Use the public `source_parse_context`/policy binding: original Spectre
   `global 0` is retained, and the separate literal node `gnd` is **not** aliased
   to `0`. Preserve `Vdd`, all named nets, source scope and context. Whole deck has
   no declared interface: source-port axis remains `not_declared`, with the
   existing exact actual typed-terminal versus native-header boundary check.
   Do not copy the annotation's visible input list into a source formal header.
5. Reuse `scripts/verify_align_supplement.py` and existing native gates. Parameterize
   its currently comparator-specific profile/hash and physical-B expected set
   using the validated finite descriptor. Root-approved stronger driver policy:
   require physical B for **all ten source MOS**, since each original line
   explicitly supplies four nodes; only M5 needs the new primitive schema.
   Keep the comparator's existing physical-B acceptance unchanged. Do not simply
   remove cardinality checks. Force existing `bulk4` for this run. Every B must
   have an actual conductor/named-terminal contact to its source-authorized net;
   M5's is `Vdd`. Hidden/implied-bulk text alone is insufficient. Bare nmos/pmos
   continue their existing canonical model handling (which may be model=None),
   checked by full source fidelity; do not apply an invented literal-master name
   to them merely to reuse the custom-master helper.
6. The actual saved file is the verification input. Preserve existing strict
   drawing extraction, visible/device-attribute checks, full ordered named-pin
   fidelity, native physical grammar/inventory and independent native boundary.
   Native re-read receives only the same validated schema context. It must not
   reconstruct missing symbols, nodes, attributes or ports from the source.
   Bind reports to drawing, raw/normalized source, descriptor and source-parse
   policy hashes. Cached earlier/unbound reports cannot grant acceptance.
7. Numerical state stays `not_simulatable / original_model_unavailable`. Native
   structural type declarations, if required by existing machinery, are not a
   source numerical model. No ngspice run with mock defaults or generic surrogate
   is needed or authorized as evidence for this supplement.

## Bounded execution and required controls

One fresh ten-device production run: existing R7/review-wired path and `bulk4`,
target **4 unique**, **64 attempts**, **180 seconds** between evaluations. Record
actual wall time, effective settings, candidates and stop reason; this existing
soft budget can overrun within one evaluation. No best-of-24 assertion, no broad
55-case rerun, no reference coordinates fed to generation, and no new layout
algorithm. Inspect actual selected pixels next to the transistor reference;
an all-label inventory or severe unreadable output is not a satisfactory review
artifact merely because structural gates pass. Preserve any failure/exhaustion.
Use existing rule/R5/R7 layout choices first. Any new producer/layout change
requires review of an actual observed failure; this design authorizes no new
image-derived coordinates or per-case layout algorithm.

Required meaningful controls, using actual saved/native mutations where relevant:

- Default strict preparation still gives 47/8 and gate-driver remains blocked;
  the two comparator supplements keep their existing admission/acceptance.
- Changed source/image/declaration/descriptor SHA; different case or master;
  changed arity/order; inherited MockPDK defaults: reject context or fidelity.
- Change M5 G, D/S or B connectivity; remove/retarget its physical B conductor;
  replace its four-terminal symbol with a three-terminal/hidden-bulk form:
  reject. Also remove the physical B endpoint of one bare MOS to establish the
  all-ten policy is actually enforced. S and B share `Vdd`, so a pure S/B swap is electrically unobservable;
  use a B-to-distinct-net mutation rather than claim that such a swap was detected.
- Mutate actual M5 master, m, W or L, and mutate one M4/M6 `lr/wr/nr` attribute:
  reject; omission of uncommon attributes must not pass as a benign rename.
- Replace the actual Spectre `gnd` component with literal `0`: reject. Change,
  delete or substitute an actually typed boundary terminal with a plain label:
  reject the existing boundary gate without source backfill.
- Reuse a stale positive report with changed saved bytes/context: reject. Existing
  native code-body/hardcoded-node guards remain active; no separate permissive
  supplemental native writer.

Focused preparation/supplement/native tests and the applicable existing regression
contracts should run after the bounded implementation. This design does not ask
to repeat unrelated generation, frozen NSX work, paper work or numerical campaigns.

## Delivery and remaining scope

If all gates pass, replace only this record's no-drawing presentation slot with
the actual saved result and provenance; retain raw strict-blocked history. Add a
detail page only if actual readability requires it. Refresh affected deck/PDF
pixels, local links, hashes and manifest/summary counts from actual results.
Expected arithmetic would become **50 artifacts: 49 native structural passes,
1 external-context block, 5 no admitted drawing; 3 supplemental records**
(two comparator records and one gate-driver), while strict admission stays 47/8.
There would be two distinct supplemental profile types, covering three records.
Do not pre-claim these counts before the new artifact passes.

Recommended caption: “Strict source: blocked (original pch_hvt library binding
absent). Supplemental structure: [actual result], using explicitly adopted
official PMOS D/G/S/B schema and corroborating image. Original-model simulation:
unavailable. Unlabelled reference has ambiguous lower-stack name assignment.”

The original model/library binding and executable original numerical bench remain
the precise missing external inputs for an original-technology claim. Charge-pump,
the four RF sources and the ASAP7 include obligation are unaffected. This bounded
supplement makes one more source-faithful review artifact possible; it cannot
establish universal correctness or resolve unrelated missing primitive roles.
