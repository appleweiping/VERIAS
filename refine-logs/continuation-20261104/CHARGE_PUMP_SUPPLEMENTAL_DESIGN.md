# Charge-pump finite structural supplement

2026-11-04, Astra design, same-family/provisional. Actual original source and
official image reread; existing annotation used as a locator, not sole authority.
This is an explicitly adopted structural interpretation, not recovered technology
or numerical model evidence. Implementation waits for root's regression06 freeze
release. No production edits or new generation were made by this design review.

## Decision

**Proceed with a separately named, exact-source-bound supplement.** All five named
two-terminal capacitor glyphs and both named HVT MOS are visible in the actual
official image, with source-compatible incident connections. Unlike the RF
three/four-terminal passives, there is no unshown third terminal to invent here.
The existing official MockPDK chain supports the two exact HVT types. Neither the
picture nor that library supplies capacitance from geometry or the original
process binding. Those numerical obligations remain unavailable.

Profile: `align_charge_pump_official_schema_v1`, strict source still blocked.
Its only additional signatures are:

| Literal master | Kind | Ordered structural roles | Arity |
| --- | --- | --- | --- |
| `pch_hvt` | pmos | d,g,s,b | 4 |
| `nch_hvt` | nmos | d,g,s,b | 4 |
| `mimcap` | cap | p,n | 2 |

For MIM, p/n are **internal names for source positions 0/1**. They do not assert
polarization, dielectric stack, physical upper/lower electrode, substrate
parasitics, or numerical model behavior. Preserve the source's ordered terminals
even though an ideal two-terminal capacitance would be electrically symmetric.
Do not extend this rule to any three-terminal `mimcap` or another source file.

## Immutable authority and seven-instance trace

Upstream `ALIGN-analoglayout/ALIGN-public@8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18`.
Original source path:
`CircuitsDatabase/Sized_Netlists/Power_management/Charge_pump/Netlist`, git blob
`779ca049d53b257257a00fdd7df3d2a2ddd09933`, actual local SHA256
`8320abfea2feb2574c29c19a07ddbf72083c73025f79c512ad67f5670bad0dc7`.
Same-directory `Schematic.PNG`, git blob
`aff9c6574fed029174b39798b8d22f2fa400fc7f`, SHA256
`b0f0abbfc19e65e0c20e51d62ce5aa04199f2b710513aff2a1866fbd8d00e132`.
The unchanged image is 831×420. Approximate locators below are review-only.

| Original instance / line | Ordered source nodes | Actual image trace |
| --- | --- | --- |
| C3 / 59 | VDD, VSTEPD | Named C3 near (593.5,94.5); upper plate joins the top VDD rail, lower plate joins the labelled VSTEPD branch between M15/M14. Source index0 is the upper visible connection. |
| C1 / 60 | GND, VSTEPU | Named C1 near (254.5,333); lower plate joins bottom GND rail, upper plate drops from the labelled VSTEPU node shared by M1/M0. Index0 is the lower visible connection. |
| C4 / 61 | GND, net058 | Named C4 near (339,333); lower plate joins GND, upper reaches the M6/M7 common-drain component and NAND I0 input. The internal net058 name comes from source connectivity, not image text. |
| C5 / 62 | VDD, net027 | Named C5 near (487.5,94.5); upper plate joins VDD, lower reaches M18/M17 common drains and NOR I10 input. Internal net027 is source-named. |
| C0 / 63 | GND, VCTL | Named C0 near (402.5,322.5); lower plate joins GND, upper joins the explicit VCTL column/output. |
| M4 / 67 | VCTL, VPULSEU, net27, VDD | Named PMOS near (390.3,129.2): lower D reaches VCTL; left G is the labelled NAND output VPULSEU; upper S joins M3 drain (net27); separate B joins VDD. |
| M9 / 68 | VCTL, VPULSED, net026, GND | Named NMOS near (457.3,298.8): upper D joins VCTL; right G is labelled NOR output VPULSED; lower S joins M12 drain (net026); B returns to GND. |

The actual visible capacitor pairs and labels support a two-terminal capacitor
representation. No physical plate designation, capacitance or model string is
readable from those glyphs. No transistor dimensions or HVT model strings are
shown either. All these literals come exclusively from the original source.
Existing `annotations/cdb_pm_charge_pump.json` corroborates these named
connections; its historical five-port wrapper is **not** source-interface
authority and must not be reused.

The HVT chain is exactly the gate-driver supplement's pinned official bytes:
`pdks/Bulk65nm_Mock_PDK/models.sp:25–26` derives PCH_HVT/NCH_HVT from PMOS/NMOS;
`align/schema/library.py:32,47` defines D/G/S/B; `model.py:55–65` inherits that
order. Reuse the existing hash-bound files and BSD license provenance, including
`read_library.py`'s explicit pdk_dir requirement. Do not import any mock defaults
or claim that the source selected that library. No `mimcap` original declaration
was found in the audited source set; its two-role supplement is image-adjudicated.

## Source and native contract

The immutable descriptor binds this case/source/image and the exact three
signatures; typed instance sets are {M4}, {M9}, and {C0,C1,C3,C4,C5}. Finite dispatch
may reuse prior supplemental mechanics, but must not broaden their profile hashes
or the default registry. Raw and normalized source, descriptor, upstream files and
source-parse-policy hashes bind every actual-artifact report.

Preserve each capacitor's `lt`, `wt`, `mimflag`, `mf`, `mismatchflag` as actual
attributes: C0 has lt=wt=40u; the other four have lt=wt=5u; all have mimflag=3,
mf=1,mismatchflag=0. **Capacitance/value remains absent.** Do not insert a value,
use lt*wt as C, rename mf to m, drop flags, or invent a model card. Preserve all
MOS attributes and omissions too (M6 has no nf in its original statement).

Original whole-deck scope contains 18 MOS + 5 capacitors + four explicitly defined
cell calls: I0 NAND, I1/I11 INV1x, I10 NOR. Complete composition is **35 leaves =
30 MOS + 5 capacitors, 130 ordered roles**. Keep source GND distinct from literal
0 through `source_parse_context`; source top formals remain not_declared. Actual
typed terminals versus the actual native header must pass the existing independent
boundary contract. No copying the image's five pins into a fabricated root header.

All actual MOS B endpoints should be physical under existing bulk4; require all
30 in composed pages (18 on top, 12 in children). All ten capacitor endpoints must
be physical and attached to their actual named source components. No hidden pin
metadata, code-body substitutes or source pin/value backfill. Model identity and
all original attributes must survive independently read saved and native files.

One concrete native/parser gap was found read-only by the executor and confirmed
in `spice/grammar.py:479–526`: the source Spectre form honors a supplied cap registry,
but native SPICE `_parse_rcl` rejects the identical model-only C card. The existing
xschem `_common_attrs`, `_head` and `_stock_device` already preserve its literal
model/keys without a fake numeric value. Authorize only this bounded consistency
repair after the freeze:

- For an otherwise unresolved model identifier, consult **only an explicitly
  supplied registry**, never implicit fallback. Require exact kind matching the
  actual R/C/L letter, exact ordered roles (p,n), and zero optional terminals.
- Preserve existing defined-model/parameter/bare/value precedence, actual letter,
  name, nodes, model and key/value set; no inferred value or numerical model.
- Unknown master, mismatched kind and 3/4-role signatures remain rejected. The
  native physical format/inventory guard remains unchanged. An untested parser
  positive is not native evidence: actually export and netlist the final drawing.

## Layout, acceptance and controls

Prefer **five actual instance pages**: root27 matching the official abstraction,
plus I0/I1/I10/I11 CMOS child pages. Do not deduplicate the two INV1x instances into
an unproved shared page or omit their distinct bound names. Use existing
`parse_design`, formal-role glyphs, `HierarchyBundle`, saved composition and native
hierarchy verification; first prove source flatten() equals strict supplemental
source. The current hierarchy runner only dispatches root SC/SC_CONTEXT/logic-loop
templates. A small explicit generic-root R7 path may reuse its existing child
`run_designer_method` path when none of those templates applies. This is routing
existing source-defined hierarchy, not a new charge-pump layout algorithm.

Initial budget **one unique candidate per page, 64 attempts, 180 seconds per page**,
same actual budget accounting/stop reasons and review_wired selection. Retain failed
outputs. No official coordinates or DF-directed search. If the bounded root is
unreadable, inspect the actual failure before proposing another budget or producer
fix. The old flat55 campaign and frozen NSX experiments remain untouched.

Required positive gates: exact35/130/full-attribute source versus actual saved
composition; all actual child pages and their ordered formals; native physical
inventory/format/name/pin/context/boundary; complete visibility on each page;
physical B/capacitor-terminal inventory; actual final pixels versus the official
root27 image with complete child views available. Numerical status remains
not_simulatable/original_model_unavailable, with no surrogate ngspice run.

Required negatives: mismatched source/image/schema/upstream hashes; changed master
or arity; same-name three-terminal RF MIM denied; cap model removed/replaced;
cap lt or wt or a flag altered/dropped; fake C=value inserted; cap source-order
pins swapped or actual endpoint detached; MOS G/B/role/model/attribute mutation;
physical B replaced by hidden/implied text; GND joined to0; actual typed boundary
removed/replaced; child file/page missing or child pin order changed; stale saved
artifact report reused; native model/key tamper; pasted code body/hardcoded-node
format rejected by existing guards. A mutation that did not alter its intended
actual target is an execution failure, not successful rejection evidence.

Use current public APIs; owner/source tests plus relevant parser/supplement/native/
hierarchy regressions and independent same-family review after root releases the
freeze. Any new failure outside this finite contract requires a fresh design
decision; never expand a registry or suppress a gate merely to make the row green.

## Claims and delivery

No claim is upgraded until actual gates pass. Then add one separately labelled
supplemental record while strict47/8 remains unchanged; current hypothetical totals
become51 artifacts/50 native structural passes/1 external-context block/4 no
admitted drawing. This would be four supplemental records in three profile types.
Update only affected comparison/child/detail pages, summaries, hashes, links and
rendered-page reviews; retain earlier failed/historical states. Do not claim all55
layouts or original numerical models are validated.

Remaining RF multi-terminal roles and ASAP7 original include bytes are different
external-authority obligations. The legitimate charge-pump path must not be used
as evidence for those unshown terminals or missing model versions.
