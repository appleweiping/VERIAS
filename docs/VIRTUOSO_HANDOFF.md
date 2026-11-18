# Virtuoso handoff (round 7)

We draw and verify in xschem. For Cadence Virtuoso, the import and its verification go through
[virtuoso-bridge-lite](https://github.com/Arcadia-1/virtuoso-bridge-lite) (MIT). Its exact-coordinate manifest import
keeps every horizontal and vertical relation of our drawing. Analog Canvas uses the same route for its Virtuoso
export (`eda/virtuoso.py` → virtuoso-bridge).

## What runs here (offline, no Virtuoso)

```bash
python scripts/r7/virtuoso_handoff.py export --session runs/r7/dev/<arm>/<pair> --out handoff/<pair>
```

Outputs:

| File | Contents |
|---|---|
| `manifest.json` | `virtuoso-bridge-exact-schematic-v1`: instances with their nodes, model and parameters; ports; nets; routes from pin, port and junction endpoints with bends; junctions. Coordinates follow the source editor convention (x right, y down). |
| `process-map.template.json` | `virtuoso-bridge-process-map-v1`, one entry per device key. Pin offsets are those of our drawing; every PDK library and cell is a `REPLACE_WITH_*` placeholder. Nothing is guessed. |
| `preflight.json` | The structural rules of the manifest contract (`src/n2s/io/vb_manifest.py`, re-stated from virtuoso-bridge). |
| `input.sp`, `design.sch`, `design.png` | The source deck and the verified xschem drawing. |

## What runs in a Virtuoso environment

1. Install virtuoso-bridge-lite and connect it to an idle CIW. Follow its README:
   `virtuoso-bridge init user@host`, `virtuoso-bridge start`, then load the printed file in the CIW.
2. Fill the process map.
   - For each device key, enter the PDK library, cell and view, and the pin map.
   - The offsets in the template are only a starting point. `import_manifest(validate_masters=True)` probes the
     live symbol pin centres and stops before any edit if they differ.
   - Choose a writable `outputLibrary`.
3. Run:

   ```bash
   python scripts/r7/virtuoso_handoff.py lab-import --handoff handoff/<pair> \
       --process-map filled.json --process <name>
   ```

   - virtuoso-bridge stages the cell, runs `schCheck` and saves it, then reads it back and verifies it. It does this
     twice and requires identical results before installing with a backup and rollback.
   - The script captures the installed cell.
   - It exports the netlist with Virtuoso's own netlister (Spectre).
   - It compares that netlist with `input.sp` using our name-bound comparison and isomorphism. The result goes to
     `lab-result.json`.
4. Report three things separately, as both reference tools insist:
   - the offline preflight;
   - virtuoso-bridge's native readback;
   - our netlist equivalence.

   Electrical equivalence of the netlist is not simulation equivalence.

## Status

- **Offline export and preflight:** done; tested on dev drawings, including a hierarchical cell.
- **Real-environment import:** pending until a Virtuoso licence and PDK are available. Nothing in this repository
  claims it has been done.
