# Native Virtuoso handoff

Status, 2026-10-16, round3b (current release engine `825cbc2`): **offline executable handoff, not validated inside
Virtuoso**. A fresh PATH and bounded common-directory check found no configured
`virtuoso`, `icfb`, `spectre`, `si`, PDK or license environment on Windows or
`pw-server`. This is not a full-disk installation audit. No native version can be
reported. xschem evidence is separate and is not Virtuoso acceptance.
The preferred saved packages are
[`final_mirror_source/evidence/flat`](../results/round3b_virtuoso/final_mirror_source/evidence/flat) and
[`final_mirror_source/evidence/hierarchy`](../results/round3b_virtuoso/final_mirror_source/evidence/hierarchy).
Their own runtime manifest identifies the exact renderer/adapter snapshot; the later attachment-prompt fix
does not change this offline exporter. Both packages and all 29 backend/adaptation regressions passed.
The complete release's 1004-test acceptance is documented separately in
[`round3b_acceptance`](../results/round3b_acceptance/README.md).
The completed [formal ALIGN comparison](../results/round3b_final/REVIEWED_RESULTS.md) concerns the shared drawing
framework; its passing output certificates do not change this backend's `native_execution: not_run` status.

## What is implemented

`n2s.eda.virtuoso` consumes the same electrical `Circuit` and routed `Schematic`
as the other exporters. `design.json` separates device identity/model/parameters,
typed references, ordered interfaces, child references and source context from
pin coordinates and polylines. Explicit hierarchy bundles provide one real cell
per instance scope; inferred functional blocks do not become source subcircuits.

After a measured lab mapping is supplied, `compile_skill` emits native schematic
and symbol cellview creation, device instances, parameters, pins, physical wires,
net labels, `schCheck`, `dbSave`, and a dump of the actual checked database.
Existing target cellviews are refused. Child symbols are created before parent
schematics. A canonical ordered interface supplies each generated child symbol;
repeated instances adapt independently to that same interface. Original source
hierarchy and model/parameter semantics remain in `design.json`.

Every primitive master needs an explicit library/cell/view, electrical role to
terminal map, measured terminal coordinates **and bbox**, model identity and
parameter map. The default template uses `geometry_policy: measured_local`.
`virtuoso_geometry` selects among eight orientations around the existing device
positions, expands spacing when needed, and routes again using actual measured
pin positions on the native grid. It preserves functional device order and
source pin roles. The original drawing need not have the same pin spacing as the
native master. This adapter does not modify the common placer/router or replace
the functional arrangement with a generic import layout.

The adapter rejects overlapping masters, illegal grids, missing/duplicate pin
roles, unsafe pin escapes, physical shorts and disconnected net anchors. Routing
failure rejects by default. `allow_label_fallback: true` explicitly permits
same-name wire stubs and records affected nets. The flat acceptance fixture keeps
this disabled; the hierarchy fixture explicitly enables it for retained port
arrangements that cannot be fully connected by this bounded planar router.
Adapted geometry and its independent offline contact
audit are saved as `adapted_design.json` and `geometry_audit.json`.

`geometry_policy: rigid` remains available for previously measured exact-fit
mappings. Only that explicit legacy mode requires old routed pins to fit a rigid
master transform. Generated child symbol bboxes are conservative construction
geometry, not PDK measurements: the actual native pin glyph/label extent must
pass runtime bbox checks. If the lab's symbol-pin master extends those bounds,
stop and provide compatible symbol construction/measurement; do not bypass the
check. Actual installed pin-master/CDF behavior remains unvalidated here.

W, L, nf, nfin and m remain distinct. The first compiler accepts identity string
properties so unit suffixes and expressions cannot be silently reinterpreted.
CDF callbacks are explicit lab-defined wrapper procedures, not arbitrary
callbacks guessed from parameter names. `n2sInspectMaster` prints actual master
pins and base CDF fields for preparing that mapping.

## Run the portable part

Set `PYTHONPATH=src:.` on Linux (or `src;.` on Windows), using the repository's
Python dependencies. From the repository root:

```bash
python scripts/export_virtuoso.py input.sp --output work/native_flat
python scripts/export_virtuoso.py small_hierarchy.sp --hierarchy --output work/native_hier
python scripts/virtuoso_package.py compile \
  work/native_flat/native/design.json lab_mapping.json work/native_flat_compiled
```

The exporter saves the source, generated draw.io file, file verification record,
portable design, mapping template, support SKILL and an explicit pending-native
status. It refuses to certify a failed generated drawing. Mapping templates are
intentionally unconfirmed and do not guess analogLib or a PDK master. The example
preferred packages under `results/round3b_virtuoso/final_mirror_source` are handoff inputs, not fabricated Cadence
results. The Python tests use clearly named offline fixture masters solely to
exercise compilation and corruption rejection.

## Run in the laboratory

1. Record the Virtuoso release, PDK release, simulator/netlister and license
   availability. Create a fresh writable test library with the lab's normal
   technology setup.
2. Load `n2s_native_support.il` in a Virtuoso session. Call
   `n2sInspectMaster("actualLibrary" "actualCell" "symbol")` for each required
   device. Fill the template using measured pin geometry, ordered roles and CDF
   property names/types; configure the actual schematic pin and symbol-pin
   masters too. Generate a read-only measurement script after filling library,
   cell and view (terminal roles and CDF meanings are laboratory decisions):

   ```bash
   python scripts/virtuoso_package.py measure-script lab_mapping.json \
     --support /absolute/package/n2s_native_support.il \
     --dump /absolute/new/master_measurements.tsv --output measure.il
   ```

   In the actual Virtuoso CIW run `load("/absolute/measure.il")`. Then import
   measurements on the Python side:

   ```bash
   python scripts/virtuoso_package.py apply-measurements lab_mapping.json \
     master_measurements.tsv --output measured_mapping.json
   ```

   TSV records include the actual master identity, bbox and every physical access
   point. `access_index` selects an explicitly inspected terminal access across
   all pin figures. The importer validates identity/terminal sets, records the
   measurement SHA, and does **not** turn an unconfirmed mapping into a confirmed
   one. Confirm only after checking model/CDF/terminal semantics in the lab.
3. Compile to a fresh package directory. Set `n2sDumpPath` to a new absolute TSV
   filename, then run the following in CIW (absolute paths, fresh target library):

   ```lisp
   n2sPackageDir="/absolute/compiled"
   n2sDumpPath="/absolute/new/native_actual.tsv"
   load("/absolute/compiled/n2s_native_support.il")
   load("/absolute/compiled/import.il")
   ```

   Retain CIW/check messages. The script remeasures actual master pins and bboxes
   before placing devices; it does not trust Python geometry as native evidence.
4. Run the DB audit:

   ```bash
   python scripts/virtuoso_package.py audit-db \
     compiled/expected_db.json native_actual.tsv --output db_check.json
   ```

   Missing ports, changed values and misconnected device terminals fail this
   audit. It also checks actual master identity and transformed physical pin
   coordinates after native checking. `db_contract_ok` is the DB gate only;
   `native_netlist_verified` remains false.
5. Supply a lab-approved `netlist_procedure(cv)` wrapper or use the normal
   Virtuoso netlisting flow. Set native hierarchy term order from the stored
   ordered port list, configure model includes/design variables, save the actual
   generated supported SPICE deck, and map emitted device names through
   `name_map.json`. `netlist_request.json` contains the native top/cell names and
   ordered source terminals. Then run:

   ```bash
   python scripts/virtuoso_package.py audit-netlist source.sp actual_native.sp \
     --reference-top source_top --actual-top native_top \
     --binding actual_to_source.json --dialect hspice --output netlist_check.json
   ```

   The binding uses `{"devices":{"native_name":"source_name"},
   "nets":{"native_net":"source_net"}}`; include hierarchical paths after
   controlled expansion where necessary. Do not guess order from lexical names.
   This gate checks strict attributes/context, parser completeness, anchored nets
   and the ordered top interface. A reordered top port list fails even if the
   internal graph is isomorphic. Unsupported dialects/cards must be rejected or
   explicitly adapted before using this gate; arbitrary Spectre syntax is not
   silently accepted. `netlist_contract_ok` compares supplied files and does not
   establish where they came from. Keep actual native logs/provenance separately;
   no Python command sets `native_execution` or simulator success to true.
6. First execute one small primitive circuit and one simple hierarchy. Only
   after the actual native netlist passes should an available model deck be used
   for the minimum DC/AC/transient comparison.

## Deliberate prototype boundaries

The portable IR retains context that the initial native compiler cannot execute.
`source_context.json` preserves parameters, models, directives, globals and
ordered interfaces. Compilation refuses deck context and declared globals other
than SPICE node 0 unless an explicit `context_procedure` is supplied. The lab hook
signature is `labApplyContext(cv cellKey n2sPackageDir)`; it must read the sidecar,
apply the lab's model/design-variable/global policy and make it available to the
approved netlister. This repository does not invent that PDK-specific hook.
Non-string composite control references, implicit electrical pins and
hierarchical overrides not materialized into verified child variants are still
refused. The hierarchy engine itself supports defaults,
overrides, nested and repeated instances; that is a separate acceptance level.
The lab adapter must implement these native context/netlisting rules before
claiming coverage. Ordinary internal names VDD/VSS are never made global merely
because of their spelling. No physical-layout output is included.

SKILL API choices follow Cadence's own examples: [physical wires and connectivity
checking](https://community.cadence.com/cadence_technology_forums/f/custom-ic-skill/57173/how-to-add-a-net-between-two-instances-in-schematic/1389503),
[schematic creation, properties and callbacks](https://community.cadence.com/cadence_technology_forums/f/custom-ic-skill/36821/schematic-creation-using-skill/1349758),
and [symbol pins use schCreateSymbolPin](https://community.cadence.com/cadence_technology_forums/f/custom-ic-design/65626/issue-skill-script-creates-schematic-and-symbol-but-ports-are-missing).
Measured pin transforms follow Cadence's [master-to-instance coordinate
example](https://community.cadence.com/cadence_technology_forums/f/custom-ic-skill/59636/connecting-wires-through-skill-ic-6-1-8/1398888);
multiple pin figures are enumerated as described in the [terminal/pin access
discussion](https://community.cadence.com/cadence_technology_forums/f/custom-ic-skill/40374/how-to-find-the-coordinates-of-an-instance-s-pin/1357443).
The installed lab release remains the authority for compatibility.

## Round3b offline evidence

Run `PYTHONPATH=src:. python scripts/run_virtuoso_offline.py --output NEW_DIR`.
This creates real verified draw.io flat/hierarchy outputs, then applies clearly
marked **synthetic** horizontal masters with 0.8 native-unit pin spacing to
source symbols with different spacing. It saves executable SKILL, expected DB
records, source semantics, adapted geometry, SVG pin/bbox previews and injected
short rejection evidence. No native DB dump is manufactured. The source-to-itself
deck check is labelled `source_selfcheck_not_native.json`. Saved evidence lives
under `results/round3b_virtuoso/final_mirror_source`; older evidence is retained separately.
Every package retains `native_execution: not_run`. For the separate xschem/Netgen/ngspice toolchain,
use the [environment recovery instructions](../results/round3b_environment/README.md); those tools do not supply
a Virtuoso installation, PDK or approved native netlisting procedure.
