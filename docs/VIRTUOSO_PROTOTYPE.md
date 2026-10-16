# Native Virtuoso handoff

Status, 2026-10-15: **offline prototype, not validated inside Virtuoso**. Neither
the Windows workspace nor `pw-server` exposes `virtuoso`/`icfb`; no laboratory
version, license, PDK, device library or approved CDF mapping was supplied. The
user confirmed those resources are not currently available. xschem evidence is
reported separately and is not Virtuoso acceptance.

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
schematics. Their pin geometry is derived from the generated parent drawing.
Repeated references must fit the same geometry. No automatic placement replaces
the ANCHOR arrangement.

Every primitive master needs an explicit library/cell/view, electrical role to
terminal map, measured terminal coordinates, model identity and parameter map.
Eight rigid transforms and a configured coordinate scale translate the geometry
into Virtuoso's upward Y axis. Incorrect pin sets, off-grid coordinates and a
master that cannot exactly fit routed pins are rejected. This prototype does not
yet reroute around arbitrary PDK symbol dimensions.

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
packages under `results/round3_virtuoso` are handoff inputs, not fabricated Cadence
results. The Python tests use clearly named offline fixture masters solely to
exercise compilation and corruption rejection.

## Run in the laboratory

1. Record the Virtuoso release, PDK release, simulator/netlister and license
   availability. Create a fresh writable test library with the lab's normal
   technology setup.
2. Load `n2s_native_support.il` in a Virtuoso session. Call
   `n2sInspectMaster("actualLibrary" "actualCell" "symbol")` for each required
   device. Fill the template using measured pin geometry, ordered roles and CDF
   property names/types; confirm it only after inspection. Configure the actual
   schematic pin and symbol-pin masters too.
3. Compile to a fresh package directory. Set `n2sDumpPath` to a new absolute TSV
   filename, then load support SKILL and `import.il`. Retain CIW/check messages.
   The script measures the actual master pins again before placing each device.
4. Run the DB audit:

   ```bash
   python scripts/virtuoso_package.py audit-db \
     compiled/expected_db.json native_actual.tsv --output db_check.json
   ```

   Missing ports, changed values and misconnected device terminals fail this
   audit. Its `db_contract_ok` means incidence/property agreement after native
   checking; `native_netlist_verified` remains false.
5. Supply a lab-approved `netlist_procedure(cv)` wrapper or use the normal
   Virtuoso netlisting flow. Set native hierarchy term order from the stored
   ordered port list, configure model includes/design variables, save the actual
   generated SPICE/Spectre deck, and map emitted device names through the saved
   name map. Reparse that deck with the strict frontend and compare it against
   the source with name-bound `n2s.graph.verify`. Check/save alone cannot validate
   CDF netlisting, simulator model identity, terminal order or model includes.
6. First execute one small primitive circuit and one simple hierarchy. Only
   after the actual native netlist passes should an available model deck be used
   for the minimum DC/AC/transient comparison.

## Deliberate prototype boundaries

The portable IR retains context that the initial native compiler cannot execute.
It explicitly refuses deck parameters/models/directives, declared globals other
than SPICE node 0, non-string composite control references, implicit electrical
pins, unadapted PDK pin geometry and hierarchical overrides not materialized into
verified child variants. The hierarchy engine itself supports defaults,
overrides, nested and repeated instances; that is a separate acceptance level.
The lab adapter must implement these native context/netlisting rules before
claiming coverage. Ordinary internal names VDD/VSS are never made global merely
because of their spelling. No physical-layout output is included.

SKILL API choices follow Cadence's own examples: [physical wires and connectivity
checking](https://community.cadence.com/cadence_technology_forums/f/custom-ic-skill/57173/how-to-add-a-net-between-two-instances-in-schematic/1389503),
[schematic creation, properties and callbacks](https://community.cadence.com/cadence_technology_forums/f/custom-ic-skill/36821/schematic-creation-using-skill/1349758),
and [symbol pins use schCreateSymbolPin](https://community.cadence.com/cadence_technology_forums/f/custom-ic-design/65626/issue-skill-script-creates-schematic-and-symbol-but-ports-are-missing).
The installed lab release remains the authority for compatibility.
