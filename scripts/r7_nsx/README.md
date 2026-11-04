# Round 7: NSX generality-test pipeline, built and tested on NSX-dev P0 cells (`scripts/r7_nsx/`)

Purpose: run the framework end to end on human-drawn open-PDK xschem cells it has never seen (the NSX-v1 frame of
round 3, `data/locked/nsx_v1/`), and compare every drawing with the designer's own drawing. This directory builds and
tests that pipeline on cells of the NSX-dev pool P0 only; the test sample itself is drawn later from the frame.

## Blinding and safety rules (enforced in code)

- **No listed cell is touched.** Every script calls `r7common.require_p0(ids)` before anything is fetched or read
  (`r7common.blinding_refusal` gives the reasons): an id must be an NSX-dev P0 cell (`nsx_dev_pool.json`); it must not
  occur ANYWHERE in `candidates.json`, `candidates_stage1.json`, `ceiling_pool.json`, `ceiling_pool_stage1.json` (any
  section: four P0 drawings are listed in `candidates.json` as partners of human-human ceiling pairs, and the task
  rule forbids every cell listed there); its drawing must not be a listed cell's drawing (path or sha256); none of its
  non-PDK closure files may sit at the path of, or have the content of, a closure file of a listed candidate. The
  lists are read only as sets of ids / keys / hashes; nothing about a listed cell is printed. `mirror_cells.py`
  refuses any list file other than `nsx_dev_pool.json`; `netlist_cells.py` hands the locked netlister a private list
  directory that holds only the requested P0 records (empty candidate and ceiling lists); `layout_fidelity.py` skips
  annotations of refused cells.
- **Deviation found in review (2026-11-01):** the first version of the guard read only the `candidates` sections, so
  `c_5b60e850a224` (IHP-AnalogAcademy gmid_example `two_stage_OTA.sch`, a P0 cell that `candidates.json` lists as the
  P0 partner of ceiling pair 4) was mirrored, netlisted, rendered, annotated and run. The ceiling candidate it is
  paired with was not touched (no non-P0 id occurs in any output, log or git store). Its derived outputs were moved
  to `/tmp/claude-0/r7/nsx/quarantine/c_5b60e850a224/` (README there; nothing deleted) and it is excluded from every
  result below; the guard now refuses it and the other three listed P0 partners (and no other P0 cell).
- **Downloads are data.** Each download has its own directory under `/tmp/claude-0/r7/nsx/` (`dl/`, `git/<repo>.git`,
  `tree/<repo>/`, `pdk/`); only listed closure files and licence files are written to `tree/`, all verified by hash;
  nothing from a design repository is executed, sourced or put on `sys.path` (no make / python / tcl). The only Tcl
  that runs is xschem itself with the pinned PDK `xschemrc` (the stage-2 toolchain).
- **Tcl hooks.** Before xschem runs on a cell, its non-PDK closure files are scanned for `tcleval`, `tclcommand`,
  `tcl(` (`r7common.tcl_scan`); a cell with a hook is recorded `tcl_hook` and never opened by xschem (netlisting and
  rendering skip it). Hooks inside PDK-library symbols (pinned toolchain) are reported, not blocking.
- Disk: the whole `/tmp/claude-0/r7/nsx` tree stays far below 4 GB (the 1.3 GB sky130 archive is deleted after
  extraction). CPU: one generator worker (`--workers 1`).
- Nothing under `src/` or `scripts/nsx_tools/` was changed; no commit, no push.

## Layout of the working directory (`/tmp/claude-0/r7/nsx`, override with `$N2S_R7_NSX` or `--nsx`)

| Path | Written by | Content |
|---|---|---|
| `pdk/sky130A/`, `pdk/ihp-sg13g2/` | `fetch_pdk.sh` | pinned PDK xschem libraries + netgen setup, open_pdks layout, `PROVENANCE.txt` |
| `git/<owner>__<repo>.git` | `mirror_cells.py` | blob-less bare repositories: the fetch asks for depth 1, but the stores hold the full commit / tree history (347 / 584 / 775 commits, no `shallow` file) and only the fetched blobs (closure + licence files; checked: no other blob) |
| `tree/<owner>__<repo>/<path>`, `tree/MIRROR.json` | `mirror_cells.py` | closure + licence files at the pinned SHA, per-file hashes, tcl scan |
| `lists/`, `netlists/{sim,lvs,logs,rc}/`, `netlists/netlist_results.json`, `netlists/COMPARE.json` | `netlist_cells.py` (runs `scripts/nsx_tools/netlist.py`) | private list, xschem netlists, rc files, stage-2 hash comparison |
| `n2s_data/{stage1,netlists}` | `make_inputs.py` | symlinks that point the framework's NSX loader at `tree/` and `netlists/` |
| `inputs/<id>.sp`, `inputs/<id>.rename.json`, `inputs/INPUTS.json` | `make_inputs.py` | C-raw generation inputs, name maps, round-trip check |
| `designer/<id>.{svg,png}`, `designer/RENDER.json` | `render_sch.py` | xschem's own picture of the designer drawing |
| `annotations/<id>.json`, `annotations/<id>.check.png` | `annotate_from_sch.py` | layout ground truth in the ALIGN-Ref schema, check overlay |
| `run_dev/`, `del_dev/`, `ng_dev/`, `df_dev.{json,md}`, `SUMMARY.json` | framework scripts, `layout_fidelity.py`, `summarize.py` | run, deliverables, ngspice check, DF, summary |
| `CRAW_CHECK.json` | `check_craw.py` | independent check: C-raw input = designer netlist; the drawing maps back to it |
| `ng_dev_patched_v2/`, `patch_v2/` | `ngspice_diag.py --code <patched copy>` | ngspice check with the full proposed r6 patch (3 rules) |
| `annotations_v1/`, `inputs_v1/`, `df_dev_v1.*`, `SUMMARY_v1.*` | first version | annotations / DF / summary before the review fixes (kept for comparison) |
| `quarantine/` | review | outputs of the listed P0 cell `c_5b60e850a224` (see "Blinding") |
| `code_5fe9100/` | `git archive` | snapshot of the framework code the dev run used (see "Code state") |

## Steps and exact commands

All commands run from the repository root with the session environment and the PDK root of this pipeline:

```bash
source /tmp/claude-0/env.sh                       # PYTHONPATH, N2S_PROFILE=r3, PYTHONHASHSEED=0, xschem/netgen/ngspice
export PDK_ROOT=/tmp/claude-0/r7/nsx/pdk          # the framework's xschem bundles source $PDK_ROOT/<pdk>/libs.tech/xschem/xschemrc
IDS=c_beca4aae33fe,c_b63e4dbee346,c_e55725e64f16,c_797634c4047f,c_5688aaf6f1ac,c_e93952bb6c34
```

(The first run also had `c_5b60e850a224` in `IDS`; it is a listed cell and the guard now refuses it, see "Blinding".)

1. **PDK symbol libraries** - `bash scripts/r7_nsx/fetch_pdk.sh` (about 6 min, most of it one bzip2 pass).
   sky130A: the litex-hub conda package `open_pdks.sky130a-1.0.471_0_g97d0844-20240223_100318.tar.bz2` named in
   `refine-logs/round3/TOOLCHAIN.md` (1,317,557,998 bytes; sha256 `37736ab5...eabdd83` and md5 `3f9dab16...` checked
   before extraction); kept `libs.tech/xschem` (without `mips_cpu/`, `xschem_verilog_import/`), `libs.tech/netgen`,
   `.config`, the conda `info/` metadata (5.3 MB, 867 files); the archive is deleted. The conda `has_prefix` list names
   no xschem file, so the tar extraction equals stage 2's. IHP-Open-PDK: sparse blob-less clone of tag v0.3.0, HEAD
   checked to be `5cccb161f7492697cfa52eb14dc03beb00bdca9e`, `ihp-sg13g2/libs.tech/{xschem,netgen}` copied (3.9 MB,
   342 files), clone deleted.
2. **Closure files** - `python -I scripts/r7_nsx/mirror_cells.py --ids $IDS,c_1d56ee3884c9` (10 s). Per repository a
   blob-less depth-1 bare repository at the pinned SHA; each closure file is located in the pinned tree, its blob
   fetched by id (`git cat-file blob <id>`, promisor fetch) and written to `tree/<owner>__<repo>/<path>`. Checked per
   file: tree blob id = list `git_blob_sha1`, blob id recomputed from the bytes, sha256 = list `sha256`. Licence files
   (repository list + the cell's `license_files`) are checked against the pinned tree's blob id and hashed. Then the
   tcl-hook scan.
3. **Netlists** - `python -I scripts/r7_nsx/netlist_cells.py --ids $IDS,c_1d56ee3884c9` (1 s). Runs the locked
   `scripts/nsx_tools/netlist.py --lists <nsx>/lists --tree <nsx>/tree --out <nsx>/netlists --pdk-root <nsx>/pdk
   --xschem /root/eda/envs/eda/bin/xschem --xschem-share /root/eda/envs/eda/share/xschem --jobs 1 --only <ids>`
   (simulation and LVS mode, unchanged logic) and compares every sha256 with `netlist_stage2.json`; on a mismatch it
   re-hashes the text with this machine's tree / PDK paths replaced by the stage-2 server paths.
4. **Generation inputs (C-raw)** - `python scripts/r7_nsx/make_inputs.py --ids $IDS --diag-passive-cards`.
   The item is built by the framework's own NSX loader (`n2s.datasets._nsx_item`, pointed at this mirror) and
   `make_condition(item, 'raw', seed=0)` is applied. Deck form (what `scripts/run_align_deepseek.py load_item` and the
   independent checkers read; `r4_run_designer.py --ids c_x` becomes job `al_c_x` and reads `<inputs>/c_x.sp`):
   `* top`, `*n2s:version 1`, `*.ipin/*.opin/*.iopin` per declared port (the strict reader keeps the directions),
   the IR's `.model` cards, `.subckt top <ports in declared order>`, device lines written by
   `n2s.eda.spice_out.device_tokens` in C-raw order, `.ends top`. No title, comment, path or PININFO text. Supplies
   and grounds are not declared, as for every other input: the framework types rails by name (node 0,
   `vdd*`/`vss*`/`gnd*` patterns, `.global`) and the `r5` arm adds `topology_supplies`. `<id>.rename.json`: C-raw
   device -> designer instance name (C-raw -> converter name -> xschem drawing name), designer net -> framework net
   (derived pin by pin; the strict front end folds case and maps `gnd` to node 0), declared ports, the rails the
   framework sees, the converter report, hashes, and a round-trip check (`load_item(<id>.sp)` against the C-raw
   circuit: devices, kinds, pins, models, parameter texts, ports with directions, rail kinds).
   `--diag-passive-cards` is a DIAGNOSTIC option, see problem P1: a cell that the frozen loader rejects is retried
   with `.model <m> r|c` cards added for converted PDK resistors / capacitors, and flagged `diagnostic_workaround`.
5. **Reference annotations** - `python scripts/r7_nsx/annotate_from_sch.py --ids $IDS --check` (see the module
   docstring for the schema). The frozen reader runs as `n2s.datasets.nsx_reference` does: `read_sch` with the item's
   symbol directories and then `default_sym_dirs(<nsx>/pdk, <xschem>/xschem_library)`, `accept_reference` against the
   cell's own xschem simulation netlist, `mirror_pairs_from_pins` for the designer's mirrored pairs (plus the same
   rule about a horizontal axis on transposed coordinates, flagged). Fields written: devices (C-raw `netlist_name`,
   kind, bbox centre, gate side, drain->source direction), ports (centre of the ipin/opin/iopin symbol; `pin_stub`
   for signal ports, `supply_pin_stub` for supply / ground ports, which DF does not score - the ALIGN annotations keep
   supply pins out of the port-side term, and our drawings show rails as rail symbols; `side` = the side DF computes),
   rails, net presentation (a net whose device/port pins sit on >= 2 wire islands joined only by equal-name labels is
   `split_wire_and_labels`, or `label_only` without any wire), symmetry pairs with axis and coordinate. Rows/columns
   are derived by the metric from the centres; groups are not used by DF. **What DF really uses** for a generated
   drawing: names + centres, pairs + axis, `pin_stub` ports, net presentation + rails. Gate side and drain->source
   direction are loaded by `load_reference` but never reach DF for a drawing with pin geometry (they only enter the
   pin-less mirror test), so `layout_fidelity.py` reports them separately (outside DF). Checked by eye on 4 cells.
5b. **Independent C-raw check** - `python scripts/r7_nsx/check_craw.py --ids $IDS --drawings .../del_dev --code $C`
   (own SPICE reader, no n2s code in the comparison): C-raw deck = the designer's xschem netlist through the rename
   map (devices, letter class, pins through one derived injective net map that must equal `rename.json`, models,
   every parameter, PDK passive body pin vs `n2s_b=`, ports and directions); and the delivered drawing maps back to
   the designer's netlist (xschem LVS + simulation netlists of the drawing, C-raw -> designer names, one injective
   net map with MOS drain/source interchangeable, models, w/l/nf/ng/m/mult, ports with directions). Writes
   `CRAW_CHECK.json`. Needed because every other check (r6 side A, Netgen, name_bound) compares with the C-raw deck,
   which the framework's own converter produced.
6. **Designer pictures** - `python -I scripts/r7_nsx/render_sch.py --ids $IDS`: xschem `-q -x -r --svg --plotfile`
   (no DISPLAY, light colour scheme, the netlisting rc file, private HOME/PWD/XSCHEM_TMP_DIR), cairosvg to PNG.
7. **Framework run, deliverables, ngspice, DF** (the run used HEAD `5fe9100` with a clean tree; the later steps run
   from a `git archive` snapshot of that commit, because the lead kept changing `src/` and `probe/` during the run;
   see "Code state"):

```bash
python scripts/r4_run_designer.py --out /tmp/claude-0/r7/nsx/run_dev --arms rules+r5 --seeds 0 --workers 1 \
       --inputs /tmp/claude-0/r7/nsx/inputs --ids $IDS          # run as a background job with a timeout > 1 h
C=/tmp/claude-0/r7/nsx/code_5fe9100                              # git archive 5fe9100 src scripts probe <formal_v4 manifest>
cd $C && export PYTHONPATH=$C/src:$C:$C/scripts
python scripts/r4_export_deliverables.py --run /tmp/claude-0/r7/nsx/run_dev --arm-suffix r5 --seed 0 \
       --out /tmp/claude-0/r7/nsx/del_dev --inputs /tmp/claude-0/r7/nsx/inputs
python scripts/r6_ngspice_check.py --deliverables /tmp/claude-0/r7/nsx/del_dev \
       --inputs /tmp/claude-0/r7/nsx/inputs --out /tmp/claude-0/r7/nsx/ng_dev --mutations 12
cd /home/user/Netlist2Schematic && source /tmp/claude-0/env.sh
python scripts/r7_nsx/layout_fidelity.py --drawings /tmp/claude-0/r7/nsx/del_dev \
       --annotations /tmp/claude-0/r7/nsx/annotations --inputs /tmp/claude-0/r7/nsx/inputs \
       --json /tmp/claude-0/r7/nsx/df_dev.json --md /tmp/claude-0/r7/nsx/df_dev.md
python scripts/r7_nsx/summarize.py --ids $IDS,c_1d56ee3884c9 --run /tmp/claude-0/r7/nsx/run_dev \
       --deliverables /tmp/claude-0/r7/nsx/del_dev --ngspice /tmp/claude-0/r7/nsx/ng_dev \
       --ngspice-diag /tmp/claude-0/r7/nsx/ng_dev_patched_v2 --df /tmp/claude-0/r7/nsx/df_dev.json --md /tmp/claude-0/r7/nsx/SUMMARY.md
```

   `r6_ngspice_check.py` must be given `--inputs` (its default is the ALIGN folder). `scripts/r5_layout_fidelity.py`
   hardcodes the ALIGN annotations, pair list and inputs, hence the wrapper `layout_fidelity.py` (same TERMS,
   drawing lookup, scoring calls and table).
8. **Diagnostics** (evidence for the problems below; nothing in the framework is changed):
   - `python scripts/r7_nsx/ngspice_diag.py --code $C --deliverables .../del_dev --inputs .../inputs --out
     .../ng_dev_diag --mutations 12 --gnd-alias --sky130-lvs-keys` - r6 with ngspice's `gnd` alias on the original deck
     and without the sky130 LVS-dropped template keys (run-time wrappers only);
   - `scripts/r7_nsx/r6_ngspice_check.proposed.patch` - the same two rules as a minimal patch of
     `scripts/r6_ngspice_check.py`, plus (review) a third: the value mutant moves a ZERO value off zero instead of
     scaling it (0 V ammeters; same RNG draws, so every other mutant is unchanged). NOT applied (the task allows r6
     changes only for PDK MOS model names); `git apply --check` passes. First two rules on a patched copy: NSX dev
     7/7 equivalent, 125/126 mutants (`ng_dev_patched/`), ALIGN 55/55 equivalent, 973/973 mutants, identical to round 6
     (`ng_align_patched/`; the third rule cannot change ALIGN: a zero-value mutant is never detected, and all 973 were).
     All three rules (`patch_v2/`, `ng_dev_patched_v2/`): the 6 dev cells 6/6 equivalent, 108/108 mutants;
   - `python scripts/r7_nsx/diag_rungs.py --inputs .../inputs --ids <id> --rungs 0,4,5` (with `$C` on PYTHONPATH) -
     rebuilds the job context of `r4_run_designer.py` (arm `rules+r5`), realizes the first candidate rung by rung as
     `probe/m3/drawing.draw` does and lists the opens / shorts of every rung that fails the strict gate.

Tests: `python -m pytest -q tests/round7/test_r7_nsx.py` (13 tests: blinding guard, listed P0 partners refused,
P0/listed disjointness, tcl scan, passive-card diagnostic, C-raw deck round trip, ngspice reader on a C-raw deck,
label-island rule, the diagnostic sky130 key filter, supply ports kept out of port_side, rail ports of a dev
annotation, orientation terms, the independent C-raw check on injected errors).

## Dev cells

Eight analog P0 cells were mirrored (IHP-AnalogAcademy 4, iic-jku/analog-circuit-design 2, StefanSchippers/xschem_sky130
2); one stops at the tcl-hook rule, so seven go through the pipeline.

| id | repository / path | what it is |
|---|---|---|
| c_5b60e850a224 | IHP-AnalogAcademy `.../part_1_OTA/gmid_example/schematic/two_stage_OTA.sch` | **quarantined**: listed in `candidates.json` as a ceiling-pair partner (blinding deviation, see above); excluded from all results |
| c_beca4aae33fe | IHP-AnalogAcademy `modules/module_1_bandgap_reference/part_1_OTA/schematic/two_stage_OTA.sch` | two-stage Miller OTA (8 MOS + MIM cap) |
| c_e55725e64f16 | IHP-AnalogAcademy `modules/module_3_8_bit_SAR_ADC/part_1_comparator/schematic/dynamic_comparator.sch` | dynamic comparator (12 MOS) |
| c_797634c4047f | IHP-AnalogAcademy `.../part_5_analog_layout/comparator/layout/schematic/DIFF_COMPARATOR.sch` | the same comparator for layout: well / substrate bulk nets, tap devices, a dummy (13 MOS + 2 taps) |
| c_b63e4dbee346 | iic-jku `xschem/ota-5t.sch` | 5T OTA with bias mirror and enable logic (13 MOS) |
| c_e93952bb6c34 | iic-jku `xschem/ota-improved.sch` | cascoded OTA with split bias devices, enable logic, MOS decoupling caps, 3 ammeters (34 MOS + 3 V) |
| c_5688aaf6f1ac | xschem_sky130 `sky130_tests/ota1tb.sch` | sky130 two-stage OTA with resistor bias divider and Miller RC (8 MOS + 5 R + 1 C) |
| c_1d56ee3884c9 | xschem_sky130 `sky130_tests/charge_pump.sch` | charge pump: **not run** (a `tclcommand` launcher in the .sch, lines 556/562) |

## Results on the dev cells

**Steps 1-3 (data).** PDKs: sha256 / md5 of the sky130 archive and the IHP commit as pinned. Mirror: 8/8 cells, every
closure file's tree blob id, recomputed blob id and sha256 equal to the list, licence files verified against the pinned
trees (4). Netlists (first run, the quarantined cell included): 7/7 netlisted (sim + LVS); **sha256 equal to the locked stage-2 hash after replacing the local
tree path by the stage-2 server path: 7/7 in simulation mode and 7/7 in LVS mode**; the only difference is line 1,
`** sch_path: <absolute path>` (28 bytes: `/media/lenovo/data2/netlist2schematic/data/nsx/stage1` vs `/tmp/claude-0/r7/nsx/tree`);
byte-identical as produced: 0/7 (expected, the path is in the header). Library directories equal the locked
`lib_dirs`; the two iic-jku cells use the recorded `sg13cmos5l_pr -> sg13g2_pr` alias as in stage 2.

**Step 4 (inputs).** Frozen NSX loader: 4/6 ingested, **2/6 rejected** (P1: c_beca4aae33fe `cap_cmim`; c_5688aaf6f1ac 5x
`res_xhigh_po_1p41` + `cap_mim_m3_1`). These two were built with the diagnostic `--diag-passive-cards` option and
are marked "diag." below (not intention-to-treat). Deck round trip (`load_item` vs C-raw circuit): exact for 3/6; for
the 3 cells with a ground port named `gnd` the port comes back as node `0` without its direction (P2).
**Independent check (`check_craw.py`, review):** C-raw deck = designer netlist for 6/6 (devices, pins through an
independently derived net map equal to `rename.json`'s, models, every parameter, PDK resistor body pins = `n2s_b=`,
ports and directions; only differences: whitespace inside sky130's quoted `ad/as/pd/ps` expressions, and the SPICE
ground alias - c_5688aaf6f1ac's designer nets `gnd` (port) and `GND` (ground symbols), distinct nets in xschem but one
node in ngspice, both become `0`); the delivered drawing maps back to the designer's netlist for 6/6 (connectivity,
models, sizes); ports map back for 5/6 (c_5688aaf6f1ac: the designer's `ipin gnd` is drawn as port `0` with direction
inout, P2).

**Step 5-6 (references, pictures).** 6/6 designer drawings rendered by xschem headless; **6/6 references accepted** by
the frozen screen (two-way validation and pin match true for all; wired_pin_share 1.00 for five, 0.87 for
ota-improved). Checked by eye against the xschem pictures: c_e55725e64f16, c_e93952bb6c34, c_5688aaf6f1ac (first
version) and, in review, c_beca4aae33fe and c_b63e4dbee346 (22 devices: centres mapped to the picture's pixels,
gate sides, drain->source directions, port anchors, mirror pairs, label nets): all agree. Review fix: supply / ground
ports were written as scored `pin_stub` ports; the ALIGN annotations keep supply pins out of the port-side term and
our drawings never draw rails as port pins, so every NSX cell lost 2 port-side points by construction (port_side
3/6 -> 3/4 on c_beca4aae33fe). They are now `supply_pin_stub` (not scored); nothing else in the annotations changed.

**Step 7 (framework).** Table written by `summarize.py` (`/tmp/claude-0/r7/nsx/SUMMARY.md`); search wall time in
seconds, "rung 5" = every candidate fell back to the all-label realization; "ngspice (diag.)" = the full proposed r6
patch (`ng_dev_patched_v2/`):

| cell | pdk, tier | dev. | ingest | ref. | search (s) | certified + re-verified | name-bound / Netgen vs deck | ngspice (r6 as is) | mutants | ngspice (diag.) | C-raw = designer / maps back | DF | gate side (not in DF) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| c_beca4aae33fe (diag.) | sg13g2 S | 9 | rejected (P1) | yes | 9 | yes | NO / MATCH | EQUIVALENT | 18/18 | EQUIVALENT 18/18 | yes / yes | 0.74 | 1.00 |
| c_b63e4dbee346 | sg13g2 M | 13 | ok | yes | 13 | yes | NO / MATCH | EQUIVALENT | 18/18 | EQUIVALENT 18/18 | yes / yes | 0.56 | 0.92 |
| c_e55725e64f16 | sg13g2 M | 12 | ok (gnd -> 0) | yes | 28 | yes | NO / PIN_MISMATCH | PORTS | - | EQUIVALENT 18/18 | yes / yes | 0.70 | 0.33 |
| c_797634c4047f | sg13g2 M | 15 | ok (gnd -> 0) | yes | 927, rung 5 | yes | NO / PIN_MISMATCH | PORTS | - | EQUIVALENT 18/18 | yes / yes | 0.52 | 0.92 |
| c_5688aaf6f1ac (diag.) | sky130 M | 14 | rejected (P1) | yes | 30 | yes | yes / PIN_MISMATCH | PORTS | - | EQUIVALENT 18/18 | yes / yes (port gnd: no) | 0.46 | 0.88 |
| c_e93952bb6c34 | sg13g2 L | 37 | ok | yes | 973, rung 5 | yes | NO / MATCH | EQUIVALENT | 17/18 | EQUIVALENT 18/18 | yes / yes | 0.38 | 0.47 |
| c_1d56ee3884c9 | sky130 L | - | not run (tcl_hook) | - | - | - | - | - | - | - | - | - | - |

- Certified (presentation copy verified) and re-verified from the saved file: **6/6**.
- Independently name-bound: **1/6** (only the sky130 cell; every IHP drawing fails, P3). Netgen against the original
  deck: MATCH 3/6, PIN_MISMATCH 3/6 (all three = the `gnd` port, P2).
- ngspice (`r6_ngspice_check.py` unchanged): **3/6 EQUIVALENT**, 3/6 PORTS (P2, stops before simulating); mutants
  as expected 53/54 on the three. With the full proposed patch (gnd alias, sky130 LVS keys, zero-value mutant):
  6/6 EQUIVALENT, 108/108 mutants as expected (the earlier miss was r6 "scaling" a 0 V ammeter, P5c).
- DF against the designer drawings (current metric, HEAD f2119df; its round-7 passive-pair change does not touch
  these MOS-only pairs): mean **0.558** over the 6 cells (0.525 with the first annotations, where rail ports were
  scored; no cell below 0.30); the round-6 ALIGN mean is 0.697 (50 scored pairs, `results/round6/layout_fidelity_r6c.md`).
  Outside DF: gate-side agreement 0.75, drain->source agreement 1.00 (drain/source matched by net; the role-based
  reading gives 0.77 only because the framework draws a MOS with drain and source exchanged when that puts the source
  on the rail). Per cell and term: `/tmp/claude-0/r7/nsx/df_dev.md`.
- Runtime: 9-30 s for 4 cells; the two rung-5 cells hit the search's 900 s budget (927 s, 973 s; profiler: 97 % of the
  time in `n2s/route.py` maze search), below the protocol's 1800 s timeout.

## Problems that need a framework change (evidence; nothing was fixed here)

**P1 (critical, ingest). PDK resistors / capacitors / inductors are rejected by the framework's own NSX loader.**
`n2s.datasets._nsx_item` -> `n2s.pdk.to_primitive_spice` rewrites `XC2 net3 vout cap_cmim w=.. l=.. m=1` as
`C2 net3 vout cap_cmim ...` and writes `.model` cards only for MOS / BJT polarity (`_MODEL_CARD` in
`src/n2s/wpi/pdk.py`); `load_spice_top` -> strict `parse_top` then rejects every R/C/L whose model word has no card:
`UnsupportedNetlistError: <input>:19: C2: 'cap_cmim' is neither a value, a defined parameter nor a defined .model
(n+ n- [value|mname] [params])` (c_beca4aae33fe); c_5688aaf6f1ac: 6 such statements (5x
`sky130_fd_pr__res_xhigh_po_1p41`, 1x `sky130_fd_pr__cap_mim_m3_1`). Diodes, BJTs and the IHP taps (`R=` given) pass;
an IHP `inductor2` line fails the same way (tested). The strict parser itself reads the raw xschem X-lines correctly
through its PDK registry (`parse_top(<raw sim netlist>)` gives `XC2` cap, `XR4` res with 3 pins). **Impact**, counted
on the frame list's `prim_multiset` only (aggregate): 76/274 frame cells (sky130 54/195, sg13g2 22/79) and 67/254
MVP-stratum cells contain such a symbol, so the registered R1 ingest claim (lower bound >= 0.85) cannot hold as is.
Options: `.model <m> r|c|l` cards for converted passives (with them both cells ingest, draw, certify and simulate
equivalent, see "diag."), or feed the raw netlist to the strict front end with the PDK registry (keeps body pins).

**P2 (critical for "certified" and "ngspice"). A ground port named `gnd` loses its identity.** The strict front end
maps the SPICE ground alias `gnd` to node `0` (`_GROUND_ALIASES`), while `_nsx_item` takes the declared ports from the
raw text (`spice_ports`): the C-raw item declares port `gnd` but every device pin is on `0`; `load_item(<id>.sp)`
re-reads the port as `0` with no direction. The drawing has ground symbols and no `gnd` pin (the designer drew an
iopin/ipin `gnd`). Netgen against the original deck: "Top level cell failed pin matching" (`gnd | (no matching pin)`,
`(no matching pin) | 0`) on c_e55725e64f16, c_797634c4047f, c_5688aaf6f1ac; `r6_ngspice_check.py`: `PORTS: ports differ:
[..., 'gnd'] vs [..., '0']` before any simulation (its reader does not apply ngspice's `gnd` alias). 3 of the 6 dev
cells have such a port. In c_5688aaf6f1ac the designer's port is `ipin gnd` while the ground symbols carry `GND`: two
nets for xschem (case-sensitive), one node for ngspice; the C-raw input merges both into `0` (simulation semantics,
correct) and the drawing ends with an `iopin 0` (name and direction of the designer's port both lost). Options: keep the declared port name in the framework (as for Spectre decks,
`ground_aliases=False`, typing `gnd` as ground by name), or make the C-raw item consistent and let the checkers apply the
alias (proposed r6 patch, part 1; it follows the original deck's dialect, so Spectre nets named GND are unchanged).

**P3 (critical for "certified"). Name-binding fails on every IHP drawing.** The xschem writer draws sg13g2 MOS with the
PDK symbols and blanks `spiceprefix` (`_pdk_device`), but IHP's `lvs_format` is `M@name @pinlist @model ...`, so the LVS
netlist names the device `MM1`; `scripts/r4_native_lvs.py name_bound` looks for `M1`: "missing M6, missing M2, ...,
extra instances in the drawn cell: ['mm1', 'mm2', ...]" while Netgen reports MATCH (c_b63e4dbee346, c_beca4aae33fe,
c_e93952bb6c34). sky130's `lvs_format` uses `@spiceprefix@name`, so the sky130 cell binds.
(TOOLCHAIN.md 6.9 already noted the IHP `M` prefix.) Options: override `lvs_format` on IHP instances as the writer does
for `format`, or accept the `M`+name spelling in `name_bound`.

**P4 (critical for layout). A MOS with drain and source on the same rail breaks every routed rung.** In both rung-5
cells the routed realization leaves one rail pin of such a device on an unconnected piece (`_u1`), so rungs 0-4 fail
the strict gate and every candidate is the all-label fallback (rung 5): `diag_rungs.py`, first candidate:
DIFF_COMPARATOR dummy `M9 0 0 0 sub` (designer M3): "opens {'0': ['0', '_u1']}", `_u1` holds `m9.d` only;
ota-improved MOS decoupling capacitor `Mdecoup1` (designer Mdecoup3, d = s = b = vdd): "opens {'vdd': ['_u1',
'vdd']}", `_u1` holds `mdecoup1.d`. Rung 0 verifies on the other cells (checked on c_e55725e64f16, c_5688aaf6f1ac).
Consequences: every signal net drawn as labels (Lw 19 / 79), labels and device texts overlapping, the 900 s search
budget used up by routing (21 / 9 candidates), DF 0.50 / 0.35. Dummies and MOS capacitors are common in layout-ready
schematics (round 5 fixed a related all-rail-dummy case on the ALIGN mixer; these cases are not covered).

**P5 (checker). `r6_ngspice_check.py` on PDK decks.** (a) sky130: the drawing is netlisted in LVS mode, where the sky130
MOS `lvs_format` writes only `L W nf m`; the original deck (an xschem simulation netlist) carries
`ad as pd ps nrd nrs sa sb sd mult`, so every sky130 MOS gets "<key> only on the original" value issues (80 on
c_5688aaf6f1ac) and the cell is DIFFERENT although DC/AC agree exactly (worst difference 0) - and the two control
mutants are then "detected" (16/18). (b) the `gnd` alias of P2. (c) The value-scaling mutant can pick a 0 V source
(`scale vmeas1.DC by 1.1` on ota-improved), which no check can detect; 30 of the 274 frame cells (27 of 254 in the
MVP strata) contain an ammeter, so the protocol's "every mutant as expected" can fail by construction. PDK MOS model
names themselves are recognised correctly on both sides (`sg13_lv_nmos`, `sky130_fd_pr__pfet_01v8_lvt`, X- and
M-cards): review check over every MOS symbol the frame uses (aggregate list of symbol names only): the converter's
polarity card, the pinned PDK symbol's `type=` and r6's own name rule agree for all 20 MOS symbols the pinned PDKs
contain, so **no change to r6_ngspice_check.py was needed for model names and none was made**. A minimal patch for
(a), (b) and (c) is in `r6_ngspice_check.proposed.patch` (tested as described in step 8; not applied). Absolute
values in r6 are not physical (sky130 W/L in micrometres are read as metres, a sky130 MIM cap's `mf` and `m` are
both applied) but they are identical on both sides, so equivalence and mutant detection are unaffected.

**P6 (fidelity of PDK passives).** Converted PDK resistors / capacitors are drawn with generic symbols carrying the PDK
model as a word, and the resistor body terminal becomes a parameter text `n2s_b=<net>` (not a wire, not a pin): the
drawing's own netlist line is `R4 net6 net7 sky130_fd_pr__res_xhigh_po_1p41 l=11.75 mult=1 m=1 n2s_b=gnd` (a 2-terminal
R card with a PDK subcircuit name, body missing), and the picture shows "n2s_b=gnd" under each resistor, while the
designer wired the five body pins to gnd (c_5688aaf6f1ac). Such a drawing does not re-simulate with the PDK models;
the generic-model ngspice check cannot see it. Review: the same holds for every PDK MOS. Both PDKs define their MOS
models as subcircuits (the symbols carry `spiceprefix=X`); the writer blanks the prefix, so the drawing's own
simulation netlist reads `M7 out+ net4 vdd vdd sg13_lv_pmos w=8u ...` (sky130: `M1 ... sky130_fd_pr__pfet_01v8
l=0.75 ...`) next to the converter's `.model sg13_lv_pmos pmos` card: it simulates only with generic models, not with
the PDK (shown on the netlist text; the pinned PDK subset holds no ngspice models, so not run).

**P7 (presentation, sky130).** sky130 sizes are written in micrometres (`W=0.515 L=0.75`, the PDK models use
`.option scale=1e-6`); the drawing shows them with SPICE suffixes, "w=515m l=750m", "w=564m l=1.5" (c_5688aaf6f1ac),
which reads as millimetres.

**P8 (presentation, minor).** The converter's polarity cards (`.model sg13_lv_nmos nmos`, ...) appear in every NSX
drawing as a card text box, and the model legend prints lines such as "sg13_lv_nmos (nmos):" with nothing after the
colon.

**P9 (reference caveat).** The frozen pin-geometry rule (`mirror_pairs_from_pins`, greedy by distance) also returns
incidental mirror images of unrelated devices (ota-improved: `M10_3` ~ `M1c`, a cascode-bias device and a cascode at
the same height with opposite gate sides); DF's `pair_recall` then asks the drawing for that pair. The label-net term
of the reference comes from the wire-island rule above (a net is a label net when equal-name labels join >= 2 wire
islands); designers often label nets that are also wired, which this rule does not count.

## Review of the pipeline (2026-11-01): defects found and fixed here

Adversarial review of this directory; nothing under `src/`, `scripts/nsx_tools/` or `scripts/r6_ngspice_check.py`
was changed, no commit.

- **R1 Blinding guard incomplete** (fixed, `r7common.py`): it read only the `candidates` sections, so a P0 drawing
  listed in `candidates.json` as a ceiling-pair partner (`c_5b60e850a224`) went through the pipeline (see
  "Blinding"; outputs quarantined). Audit: no non-P0 id occurs in any output, log, script or git store; `tree/` holds
  exactly the dev cells' closure + licence files; the git stores hold no other blob; no mirrored file has the content
  of a listed candidate's closure file.
- **R2 Supply ports scored in port_side** (fixed, `annotate_from_sch.py`): see step 5-6; DF 0.525 -> 0.558 on the 6
  cells. The `side` field now holds the side DF computes (it held a different, extent-based rule).
- **R3 Annotated orientation never scored** (fixed, `layout_fidelity.py`): gate side / drain->source direction do
  not reach DF for generated drawings; now reported next to DF (not inside it, so DF stays ALIGN-comparable), with
  drain / source matched by net.
- **R4 No independent check of the conversion** (fixed, new `check_craw.py`): every other check compares with the
  framework-made C-raw deck; the new check compares the deck and the drawing with the designer's own netlist.
- **R5 Unmapped designer devices** got the name `<name>?`, which the metric's `rstrip('?')` turns into a possibly
  existing C-raw name (fixed: `?<name>`; no dev cell had one).
- **R6 Zero-value mutant** (proposed patch, third rule; see P5c).
- **R7 False net-map conflicts** (fixed, `make_inputs.py`): the SPICE ground-alias merge of c_5688aaf6f1ac's designer
  nets `gnd` and `GND` into `0` was recorded as three `net_map_issues`; it is now `spice_ground_merge` (inputs
  regenerated: every deck byte-identical, maps unchanged; first version kept in `inputs_v1/`).
- Verified unchanged: closure files (23) against the locked sha256 and git blob ids and the pinned trees; licence files
  (4); stage-2 netlist hashes 6/6 sim + 6/6 LVS after replacing ONLY line 1 (`** sch_path:`; the normalized length
  equals the locked length); the rename maps (independently re-derived); MOS polarity cards against the PDK symbols.

## Code state and reproducibility notes

- The dev run started on HEAD `5fe910091f0c` with a clean tree (`run_dev.git_state`). The first run process was stopped
  at 30 min by this session's background-job limit while the last cell was running; that cell was re-run alone from
  `code_5fe9100` (identical code). The lead committed and edited `src/`, `probe/` and `scripts/r4_run_designer.py`
  during the run (HEAD is now later); export, ngspice and the diagnostics therefore use the snapshot.
- `make_inputs.py` and `annotate_from_sch.py` use the current `src/` read-only (datasets, pdk, spice_out, xschem_read,
  designer_fidelity were not among the changed files).
- Not part of this pipeline: `scripts/r7_nsx/draw_r7.py` (the lead's sampler for the test sample).
- Disk: `/tmp/claude-0/r7/nsx` holds about 32 MB.

## Round 7 (generality): the framework fixes for P1-P8 (2026-11-01, after this review)

Fixed in the framework by cause, never per cell (code comments `round 7 (generality)`; tests
`tests/round7/test_round7_generality.py`). No flag where the old behaviour was simply wrong (a rejected valid netlist,
a dropped port, a wrong instance name); the presentation fixes are flags of `scripts/r4_run_designer.py`.

| problem | fix | where | flag |
|---|---|---|---|
| P1 PDK R/C/L rejected at ingest | the converter writes `.model <m> r\|c\|l` for converted passives (as `nmos\|pmos` for MOS) | `src/n2s/wpi/pdk.py` `_MODEL_CARD` | none |
| P2 declared port `gnd` became node 0 | a declared port of the top cell spelled as the dialect's ground alias keeps its name; every pin on 0 / another alias spelling joins it (one node, as in ngspice), typed ground by name, direction kept in the circuit's interface (the drawing shows the port as a named ground glyph, which carries no direction; the "ports map back" check takes the direction from the input deck); sub-cell ports and undeclared `gnd` nets keep the alias | `src/n2s/netlist.py` `parse_top`, `_keep_ground_port` | none |
| P3 IHP drawings not name-bound (`MM1`) | IHP MOS instances get `lvs_format` = their own `format` (drawn name, pins, model, keys); sky130's `lvs_format` already names the device as drawn and is kept | `src/n2s/eda/xschem.py` `_pdk_device` | none |
| P4 D = S on one rail -> all-label fallback | a MOS whose drain and source sit on one rail is tied to ONE rail glyph (round-5 C26 rule extended; gate / bulk elsewhere wired as usual), used as a repair: a routed rung that fails is redrawn with the tie before the next rung, so a drawing that verifies without it is unchanged | `src/n2s/realize.py` (tied rail jobs, `Repr.ds_rail`), `probe/m3/drawing.py` (`draw`, `has_ds_rail`) | `dsrail` |
| P5 checker | `r6_ngspice_check.proposed.patch` applied to `scripts/r6_ngspice_check.py`; ALIGN 55/55 EQUIVALENT, 973/973 mutants as expected (identical mutant lists) | `scripts/r6_ngspice_check.py` | - |
| P7 sky130 `w=515m` | a w / l written as a plain number is shown as written (`w=0.515`); exponent / suffix forms and all other values keep SPICE units; the visibility check finds either spelling | `src/n2s/display.py` `shown_value`, `Repr.size_text` | `sizetext` |
| P8 card box, `model (kind):` lines | type-only `.model` cards whose type is the kind of every device of the model leave the directives box; those devices carry the type (`n2s_model_type`, read back by `extract._carried_cards`, checked against the drawn kind; `reverify` compares the box with the source minus the carried cards); a key-less legend line reads `<model> (<kind>)` | `display.type_only_cards`, `realize._text_blocks`, `extract`, `reverify` | `quietcards` |

Not fixed (report): P6 (PDK passives drawn with generic symbols and the body pin as `n2s_b=` text; PDK MOS drawn as
M-cards with polarity cards, so the drawing's own netlist simulates with generic models only) - the converter turns
X-called PDK primitives into SPICE primitives by design; a fix means keeping the X form through the strict front end's
PDK registry (body pins as real pins). P9 (the frozen reader's greedy mirror-pair rule) is a reference caveat. Netgen
on a sky130 drawing now reports MATCH_PROPERTY_ERRORS instead of PIN_MISMATCH: the original deck is a simulation
netlist (ad as pd ps nrd nrs sa sb sd mult), the drawing is netlisted in LVS mode by sky130's own `lvs_format` - the
Netgen counterpart of P5a, in the generic Netgen setup of `scripts/oracles/netgen_lvs.py` (changed in the follow-up
below: one-sided simulation-only MOS properties are no longer compared; the cell gives MATCH).

Checks (2026-11-01, one generator worker on a loaded 4-CPU container; outputs in `/tmp/claude-0/r7/gen_f59/`):
- NSX-dev P0, 6 cells, the README pipeline. Before = afa2adc, arm BASE (`rules+r5+facelock+portaxis+refmirror+
  pairsizes+loadmirror+flowmiss+axispair`), the inputs above; after = this commit, BASE+`dsrail+sizetext+quietcards`,
  inputs and annotations rebuilt (`gen_f59/nsx/`). Ingest by the frozen loader 4/6 -> 6/6 (no diagnostic input);
  certified + re-verified 6/6 -> 6/6; name-bound 1/6 -> 6/6; Netgen MATCH 3/6 -> 5/6 (the sky130 cell:
  MATCH_PROPERTY_ERRORS, see above; before: 3 x PIN_MISMATCH); ngspice EQUIVALENT 3/6 (r6 as it was) -> 6/6, mutants
  108/108 (patched r6; the patched r6 on the before drawings: 6/6, 108/108); C-raw = designer 6/6, drawing maps back
  6/6 with ports 5/6 -> 6/6; rung 5 (all-label fallback, 900 s budget) 2/6 -> 0/6 (928 s -> 86 s, 951 s -> 835 s
  under load, 24 unique candidates instead of 5-6); DF mean 0.560 -> 0.552 (c_e55725e64f16 0.61 -> 0.45: the same
  BASE arm on the rebuilt input gives the same drawing, i.e. the gnd naming changed the search's tie-breaks;
  c_797634c4047f 0.48 -> 0.53, c_e93952bb6c34 0.49 -> 0.55; the others unchanged).
- Corrections (independent review of these fixes, 2026-11-01; see the follow-up section below): the fallback gain 2/6 ->
  0/6 is one cell from P2 and one from P4 - c_797634c4047f from P2 (its kept `gnd` port; the dummy `M9 0 0 0 sub` is
  still drawn with a glyph per pin, no tie) and c_e93952bb6c34 from P4 (the dsrail tie of Mdecoup3, whose glyph the
  router could not reach - the defect fixed below). The c_e55725e64f16 DF drop (0.61 -> 0.45) is a P2 effect: the
  ground glyphs of the kept port carry the text `gnd` (node 0's glyphs carry none) and need room for it, so other
  arrangements win. The kept `gnd` port's direction is kept in the circuit's interface, not drawn (see the P2 row).
  The dev cells' ngspice gain (3/6 -> 6/6) comes from the checker patch P5 (the patched r6 gives 6/6 on the drawings
  made before the fixes too), not from the framework fixes.
- ALIGN, arm BASE on the 18 pairs with a touched feature (PDK-style passives with model words; key-less legend lines;
  plain-number values; the mixer's D = S dummies; no ALIGN deck has a declared ground-alias port, a type-only card or
  a PDK MOS) + 8 others: 26/26 deliverables byte-identical to `gate_g1` after normalizing `n2s_src` (the input path),
  26/26 certified, DF identical, ngspice 26/26, 454/454. The parser reads all 55 ALIGN decks identically (devices,
  pins, models, parameters, ports, rails). BASE + the three flags on the 12 pairs where a flag can act: 12/12
  certified, ngspice 12/12, 216/216, DF identical; the 11 legend pairs differ only by the legend's colons, the mixer is
  byte-identical (the dsrail repair is not triggered: its drawing verifies without the tie).

## Round 7 (generality follow-up): the review's items (2026-11-02)

The independent review of the fixes above (refine-logs/round7/HANDOFF.md, "independent review of the generality
fixes") found one real defect and five smaller items. Fixed by cause; new behaviour of the drawing engine behind flags
of `scripts/r4_run_designer.py` (default off), parser / checker defects without a flag. Code comments `round 7
(generality follow-up)`; tests `tests/round7/test_round7_generality_followup.py` (9) and the dsrail test of
`tests/round7/test_round7_generality.py`.

| item | fix | where | flag |
|---|---|---|---|
| 1a floating tie glyph (real defect): with dsrail, Mdecoup3's `vss` tie glyph in c_e93952bb6c34 could not be reached by the router; the tied pins' piece was named by a label and the glyph stayed in the drawing attached to nothing (17 of 24 candidates); the same failure hits per-pin glyphs (ALIGN mixer, unselected candidates: a `vdd` glyph beside a kept load block) | a rail glyph the router could not join to its pins is removed instead of being named on its own (before: a glyph with a label of its own, or with nothing when no label fit); the pins' piece takes the rail name by a label like every failed piece; connectivity unchanged | `src/n2s/realize.py` (failed-net loop), `Repr.rail_prune` | `railprune` |
| 1b general check | `n2s.metrics.floating_rail_glyphs`: a rail glyph (gnd / vdd / vneg / body) attached to no device pin - nothing touches its pin (no wire end or wire point, no pin, no dot, so no bus), or what touches it reaches no device pin (its own label, another glyph); geometric pieces as `extract` forms them, no join by name; exempt: a glyph whose net no device touches (an unused declared rail pin, drawn unconnected on purpose). Counted per candidate (`drawing.measure` `float_rails`) and added to the severe visual count of the designer key with weight 1000 per glyph (`DesignerPool.key`, also in the primitive-cell / replica / side-stage preferences that compare key[:3]): a candidate with one loses to every verified candidate without one | `src/n2s/metrics.py`, `probe/m3/drawing.py`, `probe/m3/designer_search.py` | `floatrail` |
| 2 dsrail unit test | asserts that the repaired drawing verifies (certificate on the saved file, at the ladder's second pitch; at the first pitch the gate net finds no room with or without the tie) and that the tie glyph is wired to the tied device, no rail glyph unattached | `tests/round7/test_round7_generality.py` | - |
| 3 P2 edge cases | `.GLOBAL GND` with a kept ground port: the global list names the kept net instead of node 0 (read from the statement ledger; without such a card the implicit `0` stays, so no `.global` card is invented); two declared spellings of node 0 (`gnd` and `GND`, or `gnd` and `0`): one port at the first one's place, directions joined (equal ones stay, different ones give `inout`) - before, a duplicate port and the second direction lost | `src/n2s/netlist.py` `parse_top`, `_keep_ground_port`, `_global_ground`, `_kept_ground_ports` | none |
| 4 sky130 Netgen | the native LVS check no longer compares simulation-only MOS properties (ad as pd ps nrd nrs sa sb sd mult) that one netlist carries and the other does not (a sky130 simulation netlist vs the drawing's LVS netlist): a setup that sources the given one deletes them per model and side; W, L, nf, m (and these keys when both sides carry them) are compared as before | `scripts/oracles/netgen_lvs.py` (`one_sided_sim_props`, `lvs(sim_one_sided=True)`) | none |
| 5 check_craw | drawing port names compared as drawn; the gnd / 0 alias only for a designer port declared gnd (its map entry may be node 0, the drawing keeps the declared name); a designer port drawn as node 0 is flagged (the first fix folded every drawing port through the alias, so a port `0` passed as `gnd`) | `scripts/r7_nsx/check_craw.py` | none |
| 6 records | this README (corrections above); the quarantined cell's two closure files removed from `tree/` (`quarantine/README.md`) | - | - |

Checks (2026-11-02, one generator worker; outputs in `/tmp/claude-0/r7/wp_generality-followup/`; the runner
`run_designer_probe.py` there is `scripts/r4_run_designer.py` plus a recorder of every realization that pruned a glyph):
- Scan with the new check: the 55 gate-g3 deliverables (`/tmp/claude-0/r7/gate_g3/del`) hold no floating rail glyph;
  of the g3 run's 1108 candidates 5 do, all verified and not selected (cdb_rf_mixer 1, 5, 9: a `vdd` glyph beside the
  kept load block xi17; cdb_pm_sc_dc_dc_converter_3_1 17, 21). The review's dev deliverable c_e93952bb6c34
  (`gen_f59/del_dev_after`) is found (`rail2`), and 17 of the 24 candidates of that run.
- NSX-dev P0, the 6 cells end to end (inputs and annotations rebuilt with this code in `nsx/`: decks byte-identical to
  `gen_f59/nsx/inputs`, annotations equal up to paths), arm `rules+r5+r7` (base) vs `rules+r5+r7+railprune+floatrail`:
  the 6 deliverables byte-identical; certified + re-verified 6/6, name-bound 6/6, Netgen MATCH 6/6 (the sky130 cell
  too, item 4), ngspice EQUIVALENT 6/6 with 60/60 mutants as expected (`--mutations 4`), C-raw = designer 6/6, drawing
  maps back 6/6 with ports (the new check_craw rule), DF mean 0.630 in both (0.74, 0.59, 0.73, 0.47, 0.79, 0.46);
  floating glyphs: deliverables 0/6 in both, candidates 1/140 (base: c_e93952bb6c34 candidate 5) -> 0/139 (21 of the
  cell's 40 realizations pruned a glyph). Under the full round-7 flag set the delivered c_e93952bb6c34 drawing has no
  floating glyph already (another arrangement wins than in the generality run).
- Parser: the 55 ALIGN decks and the 6 dev decks give the same circuits as before (devices, pins, models, parameter
  texts, ports with directions, rails, globals, ground, aliases).
- Netgen (item 4): the sky130 dev cell c_5688aaf6f1ac gives MATCH (MATCH_PROPERTY_ERRORS before: one-sided mult sa sb sd
  nrd nrs). On the 55 g3 deliverables no netlist pair has a one-sided simulation-only property (no setup was
  augmented), so the change cannot act there; name binding 55/55 and the topology verdicts (8 MISMATCH, 3
  PIN_MISMATCH) are unchanged. The MATCH / MATCH_PROPERTY_ERRORS split on decks with expression-valued sizes (`w=w`,
  `l=l1`) is not stable in Netgen itself: prim_decap (MATCH_PROPERTY_ERRORS in the g3 manifest) gives MATCH in every
  re-run (4 with the g3 code itself, 2 with the f0aa9d6 code, 4 with this code); prim_cmfb and the CM-OTA testbench
  gave MATCH_PROPERTY_ERRORS once in a run with the f0aa9d6 code and MATCH in all other runs (12 and 8). Only
  ex_telescopic_ota_guard_ring (`nfin=no_of_fin` vs 5) keeps it every time.
- Tests: round 5/6/7 164 pass (155 + 9 new); round 3 the same 132 failures as f0aa9d6 (pre-existing), round 4 and
  the round-2 fixes the same as f0aa9d6.
- ALIGN, all 55 pairs with `rules+r5+r7+railprune+floatrail` (recorder on): the flags act on 4 pairs only - glyphs
  pruned in 62 of 86 realizations of the clock generator (all `GND` glyphs), 5 of the mixer, 4 of the cdb SC filter, 2
  of the DC-DC converter (none of them in a delivered drawing, see below); no candidate of any pair has a floating
  glyph (1120 candidates; floatrail never had to act). On those 4 pairs the base arm `rules+r5+r7` (this code, flags
  off) delivers byte-identical drawings (the mixer selects candidate 13 in both runs; the g3 run selected 2 before the
  later merges), and the base candidates hold 7 floating glyphs (DC-DC 17, 21; mixer 1, 5, 9, 15, 19), the trial's
  none. On the other 51 pairs neither flag acted, so the run is the base run. The 4 trial deliverables: certified,
  re-verified, name-bound 4/4, ngspice EQUIVALENT 4/4 with 40/40 mutants, DF equal to g3 (0.89, 0.83, 1.00, 0.59).
  The 55 delivered drawings of the trial hold no floating rail glyph.
- The review's case itself: c_e93952bb6c34 under the generality run's arm (`rules+r5+facelock+portaxis+refmirror+
  pairsizes+loadmirror+flowmiss+axispair+dsrail+sizetext+quietcards`, this code) reproduces it - selected candidate 21,
  DCO 22.08, the delivered drawing with the unattached `vss` glyph between M6 and Mdecoup3, 17 of 24 candidates with a
  floating glyph. With `+railprune+floatrail`: the same candidate 21 and DCO, 41 realizations pruned, 0 of 24
  candidates with a floating glyph, the delivered drawing the same arrangement without the stray glyph (6 -> 5 rail
  glyphs); both certified, re-verified, name-bound, ngspice EQUIVALENT (10/10 mutants), C-raw / maps back OK, DF 0.55
  both (crops: `/tmp/claude-0/r7/wp_generality-followup/e939_old_decap.png`, `e939_oldfix_decap.png`).
- Not done / limits: the dsrail tie still wires the drain and the source of a PMOS decoupling capacitor to its glyph
  only when the router finds the way (the unit-test circuit: glyph wired to the source, drain joined by a label);
  railprune guarantees no stray glyph, not a single wired piece. A pruned glyph that was the only glyph of its rail can
  leave the 3-terminal MOS of that rail without an implied bulk; that drawing then fails the certificate and the
  ladder moves on (seen only in a diagnostic setting where every rail glyph was made unreachable). The quarantined
  cell's two blobs remain in the git store (`git/IHP-GmbH__IHP-AnalogAcademy.git`; not part of this item).

## The one-shot run on the drawn sample (2026-11-02)

After the freeze and the draw (`refine-logs/round7/GENERALITY_PROTOCOL.md` §2-3), one command runs every step on the
sampled cells, in the gates' solver environment (the script refuses another one):

```bash
source /tmp/claude-0/env.sh
bash scripts/r7_nsx/run_sample.sh data/locked/nsx_v1/r7_sample.json /tmp/claude-0/r7/nsx_test 3
```

Steps (each logs to `<dir>/logs/<step>.log`, exit code and seconds in `<dir>/logs/STEPS`; a failing step never stops
the run, a cell that fails a step is a failure of that cell): mirror (pinned commits, closure hashes, `python -I`),
netlist (xschem stage 2 vs the locked hashes), inputs (C-raw), annotate (`--check`), render (designer drawings), run
(`r4_run_designer.py --arms rules+r5+r7 --seeds 0`, one runner per cell under `timeout 1800`, exit codes in
`logs/run_rc.txt`; 124 / 137 = timeout), export (certificate, re-verification, xschem + Netgen), ngspice (12
mutations), DF (`layout_fidelity.py`), C-raw check, summary (`SUMMARY.md`, `SUMMARY.json`). The deck:
`python scripts/r7_nsx/make_deck.py --sample <manifest> --inputs <dir>/inputs --deliverables <dir>/del --designer
<dir>/designer --df <dir>/df.json --ngspice <dir>/ng/ngspice.jsonl --out <deck>.pptx` (the netlist panel shows the PDK
layout-geometry parameters ad / as / pd / ps / nrd / nrs / sa / sb / sd as one marked `...`, display only).

Dry runs on P0 cells only: two cells, every step rc 0, certified, Netgen MATCH, ngspice 18/18 mutants each, DF 0.74 /
0.79; the timeout path tested with a 40 s limit (rc 124, reported as TIMEOUT, no runner left behind).
