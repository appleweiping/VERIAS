# Round 4 — Human-drawn ground truth (GT) available locally: full notes

Author: round-4 GT investigation subagent (agent:cc), 2026-10-18. Read-only investigation: no existing file was
modified. Scratch renders/extractions live only in the session scratchpad
(`D:\Temp\claude\E--\d45289a3-12c8-44d2-b0e2-24aa326d1d3b\scratchpad\{gt,align_cdb}`), not in the repo.

Sources examined: `E:\DAC_ANCHOR\refs\ALIGN-public` (sparse checkout + its git object store at the pinned commit
`8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18`), `E:\DAC_ANCHOR\nsx_mirror`, `data/raw/circuits_ltspice`,
`refs/{Masala-CHAI,EEschematic,weave,Circuits-LTSpice}`, repo code `src/n2s/wpi/{xschem_read,designer_metrics}.py`,
`src/n2s/datasets.py`, `src/n2s/metrics.py`, `scripts/analyze_v3.py`, results `results/RESULTS_v2.md`,
`examples/all_outputs_round2/D3_lt/results.jsonl`, `results/round3b_final/formal_v4/{comparison.csv,primary/artifacts/*}`.

---------------------------------------------------------------------------------------------------------------

## 0. Headline findings

1. **ALIGN does ship human schematics for most of the formal 12 circuits — more than the 4 in `examples/`.**
   The local checkout is sparse (only `examples/` is materialized; 146 files), but the git object store at the pinned
   commit also contains `CircuitsDatabase/Sized_Netlists/**` (174 files incl. ~35 schematic images with their
   netlists/READMEs). Combining both, **9 of the 12 formal R3b ALIGN circuits have a usable designer drawing**
   (6 with directly matching instance names, 3 needing a topology-derived name map), 2 have only weak CAD
   screenshots of a different netlist variant, and 1 (ring_oscillator) has none. Section 1.3 lists them.
2. **None of these drawings has ever been used for evaluation.** No result in the repo computes a reference-based
   metric for ALIGN. The designer-agreement metrics (tau-b, ARI, mirrored-pair F1, terminal order, label F1,
   conventions vs gold) are implemented (`src/n2s/wpi/designer_metrics.py`) but no recorded result contains
   `tau_x`/`designer_mirror_pairs` (only a source snapshot `results/round3_search_fix/search_before.py`). ALIGN
   "gold" in the repo is only `.const.json` symmetry (7 pairs on 1 benchmark circuit, `data/raw/align_gold/README.md`).
3. **Visual comparison of formal_v4 outputs with the designer drawings shows large, metric-invisible gaps**
   (Section 4): e.g. `current_mirror_ota` scores J=0 (perfect) in every arm yet breaks the designer's mirror-symmetric
   fold; `telescopic_ota_with_bias` (J=3) separates the PMOS load stack from the NMOS cascode/input stack it sits on;
   `switched_capacitor_filter` (J=28) flattens the OTA into transistors and loses the horizontal symmetry axis;
   `double_tail_sense_amplifier` places preamp and latch side by side instead of stacked.
4. **The objective is partly anti-designer**: J = X + Lw counts wire-replacement labels as cost
   (`results/round3b_final/REVIEWED_RESULTS.md:47`), but designers *use* labels for clocks and bias nets
   (comparator: 5 `clk` labels, no clock wire; cascode CM OTA: vbiasn/vbiasp by name; telescopic: Vbias labels).
   ANCHOR's comparator routes `clk` as a perimeter-spanning wire to keep Lw=0.
5. **LLM vs strong control produce byte-identical final drawings in 11 of 24 formal pairs**, including both seeds of
   3 of the 4 `examples/` circuits that have a designer drawing (comparator, DTSA, SCF). On telescopic_ota the two
   arms differ only in the bias-mirror orientation; the LLM arm matches the designer (M1 left of M2), but J=0 ties.
   So for (a): the frozen J objective cannot see the dimension in which the LLM could help; a GT-based metric could.
6. **NSX (xschem) is genuine netlist<->drawing GT with exact geometry, but not ALIGN circuits**; it was built,
   locked and tooled (reader + acceptance rule) yet never used in any reported result (PROJECT_STATUS.md:5 forbids
   expanding to NSX). It is best used as a same-family style corpus / dev set, not as per-instance ALIGN GT.
7. **Circuits-LTSpice (52 accepted) is the only GT ever used** (round 2, `ref_agree`), on board-level discrete
   circuits (rectifiers, BJT amps, RC filters, transformers); LLM and rule arms were indistinguishable there too
   (ref_agree 0.589 agent_labels vs 0.588 rules vs 0.596 rules_bon).

---------------------------------------------------------------------------------------------------------------

## 1. ALIGN-public

### 1.1 The 41 example directories (`refs/ALIGN-public/examples`)

Counts are line-prefix counts in the `.sp` (devices inside subckts included; X = instance lines). 39 decks exist;
the two beamforming dirs ship only pre-built topology JSON (consistent with PROJECT_STATUS "39 available decks").

| # | dir | .sp | M | R | C | X | subckts | circuit type | drawing |
|---|---|---|---|---|---|---|---|---|---|
| 1 | VCO_type2_65 | VCO_type2_65.sp | 4 | 0 | 0 | 8 | 2 | 8-stage ring VCO of 3-terminal current-starved inverters (bused o<1..8>) | – |
| 2 | adder | adder.sp | 4 | 3 | 2 | 2 | 3 | analog summer: stacked nfet2x/pfet2x + RC coupling | CDB `Wireline/Adder/adder_schematic.png` (not viewed) |
| 3 | block_spacing_bug | block_spacing_bug.sp | 3 | 0 | 0 | 0 | 1 | diff pair + tail (P&R bug test) | – |
| 4 | bottom_plate_4path_beamforming | (none; 1_topology/*.json) | – | – | – | – | – | 4-path beamformer, "entrypoint 2" test | – |
| 5 | bottom_plate_4path_beamforming_hierarchical | (none) | – | – | – | – | – | same, hierarchical | – |
| 6 | buffer | buffer.sp | 4 | 0 | 0 | 0 | 1 | two cascaded inverters ("breaks the flow", README) | – |
| 7 | cascode_current_mirror_ota | ✓ | 20 | 0 | 0 | 0 | 1 | single-ended cascode current-mirror OTA + bias gens | **CDB hand sketch, names match** |
| 8 | common_source | ✓ | 2 | 0 | 0 | 0 | 1 | CS amp, diode load | – |
| 9 | comparator1 | ✓ | 19 | 0 | 0 | 6 | 6 | hierarchical clocked comparator + inverters/NAND latch | (CDB Comparator_clocked is a different design) |
| 10 | current_mirror_ota | ✓ | 12 | 0 | 0 | 0 | 1 | single-ended current-mirror OTA (stacked outputs m18s/m20s) | **CDB hand sketch, names match** (+ clean `cm_ota.png` variant) |
| 11 | double_tail_sense_amplifier | ✓ | 14 | 0 | 0 | 0 | 1 | double-tail dynamic comparator | **examples PDF** (+ CDB CAD screenshot of other version) |
| 12 | five_transistor_ota | ✓ | 5 | 0 | 0 | 0 | 1 | 5T OTA | CDB `Five_transistor_OTA/schematic.PNG` (6-dev variant, renumbered) |
| 13 | five_transistor_ota_Bulk | ✓ | 5 | 0 | 0 | 0 | 1 | 5T OTA, bulk variant | as above |
| 14 | five_transistor_ota_high_frequency | ✓ | 6 | 0 | 0 | 0 | 1 | 5T OTA + bias diode | same topology as CDB 5T drawing |
| 15 | fixed_height | ✓ | 0 | 0 | 0 | 5 | 4 | digital NAND/INV/BUF black boxes (placement test) | – |
| 16 | high_speed_comparator | ✓ | 15 | 0 | 0 | 0 | 1 | StrongARM latch + output inverters | **examples PNG (old names)** |
| 17 | high_speed_comparator_charge_flow | ✓ | 15 | 0 | 0 | 0 | 1 | same netlist, charge-flow constraints | same PNG (identical hash) |
| 18 | inverter_current_starved | ✓ | 7 | 0 | 0 | 0 | 1 | current-starved inverters | – |
| 19-21 | inverter_v1/v2/v3 | ✓ | 2/2/3 | 0 | 0 | 0 | 1 | inverters | – |
| 22 | linear_equalizer | ✓ | 4 | 4 | 2 | 5 | 2 | CTLE with switchable R/C degeneration (nfet2x) | CDB CAD screenshot of 2-switch variant (no instance names) |
| 23 | mimo_bulk | ✓ | 88 | 60 | 20 | 64 | 21 | MIMO beamformer system (clock dist., mixers, TIA) | – |
| 24 | powertrain | ✓ | 1 | 0 | 0 | 0 | 1 | single power PMOS | – |
| 25 | powertrain_binary | ✓ | 1 | 0 | 0 | 63 | 2 | binary-weighted power array | – |
| 26 | powertrain_thermo | ✓ | 1 | 0 | 0 | 16 | 2 | thermometer power array | – |
| 27 | ring_oscillator | ✓ | 2 | 0 | 0 | 5 | 2 | 5-stage ring (vctl-starved) | **none** |
| 28 | sc_dc_dc_converter | ✓ | 7 | 0 | 2 | 0 | 1 | 3:1 series-parallel SC DC-DC (switches + 2 C) | CDB conceptual switch-level diagram |
| 29 | single_to_differential_converter | ✓ | 2 | 3 | 3 | 1 | 2 | phase splitter | CDB png (not viewed) |
| 30 | switched_capacitor_filter | ✓ | 22 | 0 | 10 | 1 | 2 | fully-diff SC filter around telescopic OTA subckt | **examples PNG, names match** (+ CDB role-named version) |
| 31 | telescopic_ota | ✓ | 10 | 0 | 0 | 0 | 1 | fully-diff telescopic OTA | **examples PNG, names match** |
| 32 | telescopic_ota_guard_ring | ✓ | 10 | 0 | 0 | 0 | 1 | same, guard-ring constraint | same PNG |
| 33 | telescopic_ota_multi_connection | ✓ | 10 | 0 | 0 | 0 | 1 | variant | – |
| 34 | telescopic_ota_with_bias | ✓ | 36 | 0 | 0 | 0 | 1 | single-ended stacked telescopic OTA + full bias network | **CDB PNG, names match** |
| 35 | test_vga | ✓ | 36 | 0 | 0 | 27 | 7 | VGA with CMFB, digital gain ctrl | – |
| 36 | unity_gain_buffers | ✓ | 14 | 0 | 0 | 15 | 5 | HS/LS unity-gain buffers (stack subckts) | – |
| 37 | variable_gain_amplifier | ✓ | 17 | 2 | 0 | 0 | 1 | 4-way switched diff-pair VGA, R loads | CDB CAD screenshot of finger-expanded variant (poor) |
| 38 | vco_dtype_12_hierarchical | ✓ | 14 | 0 | 0 | 18 | 4 | hierarchical VCO (144 leaves flat) | – |
| 39 | vco_dtype_12_hierarchical_res | ✓ | 14 | 14 | 0 | 18 | 4 | + resistors | – |
| 40 | vco_dtype_12_hierarchical_res_constrained | ✓ | 14 | 14 | 0 | 20 | 6 | + constraints | – |
| 41 | vga_stage | ✓ | 4 | 0 | 0 | 0 | 1 | one switched VGA stage | – |

Example READMEs (only 11 dirs have one) are flow notes; `high_speed_comparator/README.md` embeds the PNG and a
generated Verilog whose instance/net names (`mmn0..mmp7`, `vx, vy, vxx, vyy`) are those of an **older netlist
version** — the drawing was made for that version, the current `.sp` was renamed later.

### 1.2 The four `examples/` drawings — exactly how the designer drew them

**(A) `telescopic_ota/schematic.PNG`** (identical file in `telescopic_ota_guard_ring/` and in CDB
`Telescopic_OTA_fully_differential/`). Visio/PowerPoint style, black lines.
- Single VDD T-bar at top feeding a horizontal top rail; single ground symbol at bottom under a bottom rail.
- Symmetry axis vertical at the centre. Left column top->bottom: M9, M7, (Voutn tap), M5, M3; right column: M10, M8,
  (Voutp tap), M6, M4. Rows: (M9,M10), (M7,M8), (M5,M6), (M3,M4) are each a mirrored pair facing each other.
- Gates of each pair joined by a horizontal wire with the bias name written *on* the wire (Vbiasp2, Vbiasp1, Vbiasn);
  no bias port pins — bias nets are named, not routed to an edge.
- Inputs as short horizontal stubs pointing outward: Vinp at left (M3), Vinn at right (M4). Outputs Voutn left /
  Voutp right as stubs at the cascode junction (signal flow bottom-up, outputs exit sideways).
- Tail mirror at bottom: M1 (diode) at the **left**, M2 under the pair on the right half; the `id` port is drawn as an
  **ideal current source** from VDD into M1's drain (not in the netlist: testbench element added to the drawing).
- Dashed grouping boxes with annotations "Differential pair", "Current Mirror", and per-pair boxes M9/M10, M7/M8, M5/M6.
- Names: drawing M1..M10 = netlist m1..m10; nets Voutn/Voutp/Vinp/Vinn/Vbias* = netlist. **Direct 1:1 mapping.**

**(B) `high_speed_comparator/high_speed_comparator.png`** (identical in `_charge_flow`).
- Vertical symmetry axis (x≈515 px of 1024). Stack bottom->top: tail (labelled mn2, clk, ground triangle) ->
  input pair (mn0 vin left / mn1 vip right) -> cross-coupled NMOS (mn4 left, mn3 right) -> cross-coupled PMOS
  (mp1 left, mp0 right) -> individual VDD T-bars per PMOS. Cross-coupling drawn as two horizontal bars (no labels).
- Reset PMOS placed **outboard**: mp2/mp4 at top-left/right (on vxx/vyy), mp3/mp5 at mid-left/right (on vx/vy).
- Output inverters drawn as **logic inverter symbols** (triangle+bubble, "mp6 nf=2 / mn5 nf=2"), at mid height,
  far left (von) and far right (vop) — whole inverter is one cohesive symbol.
- `clk` is a **label at every clocked gate** (5 places) — no clock wire at all.
- Net labels vx, vy, vxx, vyy, vcom written next to wires; device annotations "MD: Net Matching Min Parasitic",
  "MD: CC Matching" (layout intent notes).
- Sizes written as total fingers (nf = netlist nf×m: e.g. drawing mn0 nf=32 = netlist mn1 nf=2 m=16).
- **Name mapping (derived by topology; unique up to the L/R mirror)**: drawing→current netlist:
  mn0→mn1, mn1→mn2, mn2→mn0, mn4→mn3, mn3→mn4, mp1→mp5, mp0→mp6, mp2→mp9, mp3→mp7, mp4→mp10, mp5→mp8,
  inverter(mp6,mn5)→(mp12,mn14) [von], inverter(mp7,mn6)→(mp11,mn13) [vop]; nets vx→vin_d, vy→vip_d, vxx→vin_o,
  vyy→vip_o, vcom→vcom. Checked: von is driven by vin_o in the netlist (mp12/mn14 gate vin_o) and by vxx in the
  drawing; nf totals agree for every device.

**(C) `double_tail_sense_amplifier/double_tail_sense_amplifier.pdf`** (page 1 full drawing; page 2 a fragment).
- Vertical symmetry axis. **Stacked stages**: latch on top (MTAILP1/MTAILP2 at top with VDD, node REGEN; MINVPP/
  MINVPN; MINVNP/MINVNN), reset NMOS MRESN/MRESP in the middle row, preamp at the bottom (MLOADN/MLOADP outboard at
  mid-left/right with VDD text labels, MINN/MINP input pair with VIN left / VIP right, PRE_AMP node, MTAIL1/MTAIL2
  at the bottom with a shared clk gate bar), VSS as **text labels** (no ground symbols).
- Cross-coupled latch wires use **hop-over arcs** at crossings; VON/VOP/DIP/DIN written as text near nets.
- Names = netlist names without underscores (MTAILP1→MTAIL_P_1, MINVPP→MINV_P_P, MRESN→MRESET_N, MLOADN→MLOAD_N,
  MINN→MIN_N, MTAIL1→MTAIL_1, …); connectivity checks (MRESN drain VON, gate DIP; left inverter = MINV_P_P/MINV_N_P
  with input VON) agree with the netlist.
- **Drawing errors**: PMOS tails gated by "clk" while the netlist uses CLK_B; MLOADN/MLOADP drawn without the PMOS
  bubble. GT must be curated, not taken pixel-literally.

**(D) `switched_capacitor_filter/switched_capacitor_filter.PNG`**.
- Fully differential; **horizontal symmetry axis** through the OTA (top half mirrors bottom half: C0/C1/C3/M0,M3,M6,M7,
  M4,M5 ↔ C4/C7/C6/M14,M11,M12,M10,M8,M9). Signal flow **left→right**: inputs at the left edge, OTA triangle in the
  middle (+/- inputs net66/net64, outputs voutn top / voutp bottom), load caps C8/C9 to ground at the right edge,
  feedback caps C3/C6 spanning above/below the OTA.
- **Abstractions**: every switch transistor is drawn as an ideal **switch symbol** with phase label φ1/φ2 (the
  transistor nature and its vss bulk are hidden); the OTA subckt `xi0` is a **triangle block**; `agnd` is drawn with a
  **ground symbol** (although it is a separate port from vss); the four input stubs are unlabeled.
- Names: M0, M3–M12, M14 and C0–C9 and nets net60..net72, voutn/voutp all match the netlist (the CDB version of the
  same picture uses role names C1/C2/C3/CA/CL instead — the examples copy was relabelled to the netlist).
  Caveat: label placement is loose (the "C5" text sits near the M8/M9 ground symbols, not at its capacitor).

### 1.3 CircuitsDatabase (git object store only; extracted with `git archive` to the scratchpad)

`git ls-tree -r HEAD` at 8d3cc2e lists, besides `examples/`, `CircuitsDatabase/Sized_Netlists/**` and
`CircuitsDatabase/Generalized_Testbenches/**` (174 files). Relevant to the formal 12:

| formal circuit | CDB drawing | style | names vs ALIGN example | usable as GT? |
|---|---|---|---|---|
| telescopic_ota | `Low_frequency_analog/Telescopic_OTA_fully_differential/schematic.PNG` (= examples PNG) | clean | identical | **yes (A)** |
| telescopic_ota_with_bias | `Telescopic_OTA_stacked_single_ended/schematic.PNG` + `2019_10_07_telescopic_OTA_with_bias.sp` | clean | **identical 36 names** (m0..m17, *s) | **yes (A)** |
| current_mirror_ota | `Current_mirror_OTA/schematic.jpg` + `current_mirror_ota.sp` | scanned hand sketch | **identical** (m10,m11,m14–m21,m18s,m20s) | **yes (A)**; plus clean `Generalized_Testbenches/.../dut/cm_ota.png` (10-dev variant m0–m10) as a 2nd independent drawing of the same family |
| cascode_current_mirror_ota | `Cascode_current_mirror_OTA/schematic.jpg` | scanned hand sketch | identical (example renames net17→id) | **yes (A)** |
| switched_capacitor_filter | examples PNG (+ CDB role-named copy) | clean | identical | **yes (A), with abstraction** |
| double_tail_sense_amplifier | examples PDF; CDB `Wireline/.../double_tail_sense_amplifier_schematic.png` | PDF clean; CDB = CAD screenshot of a *different* netlist version (MN1–MN5, MP1–MP3, common_centroid subckts), no visible instance names | PDF ≈ (underscores) | **yes (A-)** from PDF |
| high_speed_comparator | examples PNG | clean | older names, map derived (§1.2B) | **yes (B)** |
| five_transistor_ota | `Five_transistor_OTA/schematic.PNG` (= `_v2`), netlist `xn0..xn3,xp0,xp1` | clean | renumbered M1–M6, 6-dev (adds bias diode M1) | **yes (B)**: 5 of 6 drawn devices map by topology (M2 tail, M3/M4 inputs, M5 diode load, M6 output load) |
| sc_dc_dc_converter | `Power_management/SC_DC_DC_converter_3_1/schematic.png` | conceptual switch diagram inside a block diagram; only C1/C2 named | switches unnamed | **partial (B)**: switch-level topology mapping |
| linear_equalizer | `Wireline/linear_equalizer_2_switches/linear_equalizer_2_switches.png` | CAD screenshot (black bg), stack-flattened variant (MN00–MN11, Rs/Cs), no instance names visible | different version | weak (C) |
| variable_gain_amplifier | `Wireline/variable_gain_amplifier/variable_gain_amplifier.png` | CAD screenshot of a finger-expanded multi-stage variant | different version | **no** (C) |
| ring_oscillator | – | – | – | none |

Other CDB drawings (not in the formal 12): Comparator_clocked/not_clocked (Virtuoso screenshots of StrongARM + NOR
SR latch), Non-overlapping clock generator, Charge pump, gate driver DLDO, RF LNA/mixer/ILO/BPF (Spectre),
adder, single_to_differential, TIA, VGA_4_level, Fully_differential_telescopic_OTA/Schematic.PNG (different hash,
not viewed), Generalized_Testbenches `2s_ota/5t_ota/cascode_ota/cm_ota/lv_cas_ota.png` (clean textbook-style DUT
drawings with their `.sp`).

Design conventions consistent across the clean/sketch drawings (useful as a checklist and as features):
- Differential circuits: vertical symmetry axis, mirrored pairs face each other, gate-to-gate bars between pairs.
- Current path stacks are vertically aligned (PMOS load directly above cascode directly above input device).
- Input pair: negative input on the left in cm_ota/current_mirror_ota/cascode sketches (Vn/Vinn left); positive on
  the left in the telescopic drawings (Vinp left → Voutn left). I.e. the convention is "input and its inverted
  output on the same side", not a fixed polarity.
- Mirror "fold": in current-mirror OTAs the diode PMOS sits inboard and the mirror device outboard on the same side
  (M21 in, M20 out on the left; M19 in, M18 out on the right), and the NMOS output mirror spans the bottom
  (diode M11/M10 left-bottom, output M10/M25 right-bottom), output on the right edge.
- Bias generators are drawn **off to the side** (cascode CM OTA: separate small drawings at the bottom; telescopic
  with bias: bias network occupies the left third) and connected **by net name** (vbiasn/vbiasp labels).
- Clocks and biases are labels, not wires (comparator, DTSA tails).
- Rails: one VDD rail/T-bar at top and one ground at bottom (telescopic, cm_ota) or per-device T-bars (comparator).
- Higher-level abstractions are used when they read better: switch symbols, OTA triangles, inverter gates,
  ideal current sources at bias ports.

### 1.4 ALIGN `.const.json` as GT

Only 4 of 42 constraint files declare symmetry; for the benchmark only `high_speed_comparator` (7 pairs). Its
`Order direction=top_to_bottom [mn0, xdp, xccn, xccp]` is **layout** order (tail at the top) — the opposite of the
schematic convention — so ALIGN constraints can supply pair gold but never vertical-order gold. DTSA/telescopic/SCF
const files hold only Power/Ground/Clock ports (+ GroupCaps for SCF).

---------------------------------------------------------------------------------------------------------------

## 2. NSX mirror (`E:\DAC_ANCHOR\nsx_mirror`)

### 2.1 What is there
- `mirror_log.json`: 78 repo entries (71 mirrored, 7 excluded: 6 without licence file at the pinned SHA, plus
  IHP-Open-DesignLib as a submodule aggregator); pools candidate 73 / dev 5; sources efabless_ip 32, tinytapeout 13,
  chipalooza 9, iic_jku 7, ihp_tapeout 7, sscs_chipathon 4, course 2, pdk_collateral 2, template 1, ihp_designlib 1.
  Each entry pins SHA, dates, licence, GitHub metadata and `ext_count` (sum .sch 3060, .spice 1891 incl. excluded).
- On disk: **2954 `.sch`** and 2039 spice-like files (`.spice/.spi/.sp/.cir/.net`), 745 MB sparse checkouts;
  `_meta/` holds per-repo `*.files.txt` listings (85 entries) and bare `.git` dirs of excluded repos;
  `_mirror_run1.log` shows the 2026-10-14 mirror run (77 listed; one transient error re-done).
- Lock data in the repo: `data/locked/nsx_v1/` (README.md, candidates.json etc.). Stage 1: 534 candidate cells
  (69 projects, 57 authors). Stage 2 (xschem 3.4.4 netlisting on the server): **frame 274 cells** (sky130 195,
  sg13g2 79; 155 flat / 119 hier; 49 authors), gf180mcu 177 out of frame (PDK not installed), 66 isomorphic
  duplicates removed, 15 netlist failures. **P0 dev pool: 105 cells** (sg13g2 99; 75 are std cells); analog P0 cells
  include IHP AnalogAcademy two-stage OTAs, `dynamic_comparator.sch` (12 MOS), DIFF_COMPARATOR, iic-jku
  `ota-5t.sch`, `ota-diff.sch`, `ota-improved.sch`, bandgaps, LDO/OTA example designs.
- xschem netlists (sim + LVS) exist **only on the server** (`/media/lenovo/data2/netlist2schematic/data/nsx/netlists`);
  PDK symbol libraries also only on the server (`default_sym_dirs`, xschem_read.py:401-407 hard-codes server paths).

### 2.2 How the repo code uses it
- `src/n2s/wpi/xschem_read.py` (re-exported as `n2s.eda.xschem_read`):
  - `parse_xschem` (132-208): records `C` (instances: sym, x, y, rot, flip, attrs), `N` (wires), `B 5` pins, graphics
    bbox points, embedded symbols.
  - `read_sch` (410-596): resolves symbols, applies xschem's rot/flip transform (`transform`, 287-296), builds a
    union-find connectivity of wires/pins/labels, names nets by labels, expands bus instances, returns a
    `Schematic` IR with true pin coordinates + `meta['xschem']` netlist view + `meta['circuit']`.
  - `validate_reference` (730-776): two-way check against xschem's own netlist of the same cell (device set by
    netlist name incl. spiceprefix, class, consistent net bijection through every pin incl. bulk, W/L/nf/m/mult),
    then pin-coordinate attachment (every pin on a wire/label/pin).
  - `accept_reference` (797-806): accepted iff two_way ∧ pin_match ∧ `wired_pin_share` ≥ 0.5 (779-794).
- `src/n2s/wpi/designer_metrics.py`: `order_agreement` (Kendall tau-b per axis on quantized centres, 141-161),
  `own_slot_null` (164-182), legacy `ref_agree_kappa` (206-230), `grouping_ari` (275-285),
  `mirror_pairs_from_pins` (320-334, reflection of every pin about a common x0, tol 5), `pair_f1`/`mirror_pair_f1`
  (353-381), `terminal_order_agreement` (389-412), `label_decisions`/`label_f1` (422-446), `conventions_gt`
  (501-630: flow_down, pmos_above_nmos, rail_orientation, symmetry vs gold pairs, stack_aligned, signal_flow vs gold
  ports), `content_free_layouts` (647-659). All take `name_map` for renamed conditions.
- `src/n2s/datasets.py`: `nsx_dev` (798-821: P0 + optional NSX-dev-B, never drawn), `_nsx_item` (757-795: sim
  netlist → PDK-to-primitive converter → parser; keeps `sch_path`, `sym_dirs`, `dev_name_map`), `nsx_reference`
  (824-839: read_sch + accept_reference + designer mirror pairs; sets `ref_schematic` only if accepted),
  `nsx_locked` (845-889: refuses before freeze tags), `designer_pairs` (995-1007).
- `scripts/analyze_v3.py` `agreement` subcommand (lines 9-10, 140-251) scores saved drawings vs `ref_schematic`
  (tau, p_perm, ARI, MP F1, content-free baselines). ALIGN items have no `ref_schematic`, so it cannot run on ALIGN.
- Tests: `tests/round3/test_DATA_designer_gold.py` (synthetic fixtures), `test_DATA_pdk_nsx.py:144-152` (server
  only) asserts the IHP AnalogAcademy two-stage OTA (`c_5b60e850a224`) is accepted with designer mirror pairs
  [M1,M2], [M3,M4], [M5,M6] — the only evidence that the reader works on a real designer cell.
- Results: **no** result file uses NSX or the designer metrics (grep for `tau_x|designer_mirror_pairs` hits only
  `results/round3_search_fix/search_before.py`, a source snapshot). PROJECT_STATUS.md:5 explicitly excludes NSX.

### 2.3 Can NSX serve as netlist↔human-schematic GT?
Strengths: real designer drawings in the tool ANCHOR targets (xschem); exact coordinates, rotation/flip, wires,
labels, ports; the netlist is produced *from* the drawing by xschem, so device names are the drawing names and the
mapping is exact by construction (validated two-way); provenance/licences pinned; isomorphism dedup and author
clusters already computed.

Two cells inspected:
- `iic-jku__sky130_leo_ip__ota5t/xschem/sky130_leo_ip__ota5t.sch`: 5T OTA + bias M6; symmetric about x=300
  (M2 at 240 flipped / M1 at 360; M4 at 200 / M3 at 400 flipped; tail M5 at 280, bias M6 at 140); VDD/VSS
  horizontal rails at y=100/500; bulks via `lab_wire` labels; **3 dummy transistors (M7–M9) drawn in a column at
  x=550** — a layout artefact a generator should not reproduce.
- `IHP-AnalogAcademy/.../dynamic_comparator.sch`: StrongARM-style, symmetric about x=650 (M2 470 / M1 830 flip;
  M5 260 flip / M4 1040; M11 260 / M12 1040 flip; M10 380 / M7 920; M6 600 / M8 700), out+ far left, out- far right,
  inputs at mid height — same conventions as the ALIGN comparator drawing.
- `efabless__sky130_iic_ip__sar_adc1/xschem/adc_comp_latch.sch`: block-level (hierarchical symbols, labels).

Weaknesses for an ALIGN-focused evaluation: (i) different circuits/PDKs — no NSX cell is an ALIGN netlist, so it
cannot give per-instance GT; it can give *same-family* references (5T OTA, StrongARM, two-stage, folded cascode,
bandgap) via topology matching after removing dummies/bias; (ii) heterogeneous quality (student tape-outs, course
material, layout-oriented `schematic_mod` drawings, dummies, ammeters, probes, annotation symbols); (iii) symbol
geometry depends on PDK `.sym` libraries present only on the server, and ANCHOR's own symbols differ, so only
scale-free/relative metrics are comparable; (iv) the acceptance rule's `wired_pin_share ≥ 0.5` systematically
rejects label-heavy designer styles (the same anti-label bias as J); (v) much of the pool is testbenches/std cells
(P0: 75/105 std cells).

---------------------------------------------------------------------------------------------------------------

## 3. Circuits-LTSpice (round-2 D3_lt) and the other refs

### 3.1 `data/raw/circuits_ltspice` = `refs/Circuits-LTSpice`
- 131 `.asc` in 37 folders; loader `datasets.circuits_ltspice` (273-335) extracts the netlist **from the drawing**,
  keeps the drawing as `ref_schematic`, rejects unsupported symbols / unattached pins / duplicate names
  (round-2 reader rejected every mirrored-symbol drawing; `fix_asc_mirror`, 243-253, repairs that).
- Round 2 accepted 52 (54 rows, 2 duplicate ids) — all **board-level discrete** circuits: rectifiers, inverters,
  BJT amplifiers, RC/RL/RLC filters, transformers, zener regulators, logic with BJTs (list in
  `examples/all_outputs_round2/D3_lt/results.jsonl`); mean 9.1 devices (2–39), 38 S-tier, 14 M, 2 L.
- Metric: `metrics.reference_agreement` (metrics.py:325-347): share of device pairs whose x/y order matches the
  human drawing, pairs level in the reference skipped, pairs level in the generated drawing counted as **wrong**,
  no chance correction, not reflection-invariant.
- Numbers (seed 0, my recomputation from results.jsonl; RESULTS_v2.md:398-417): ref_agree human 1.000, Weave 0.475,
  ELK 0.509, rules 0.588, rules_bon 0.596, agent_labels (ANCHOR) 0.589, agent_vis 0.599; bends human 4.65 vs
  ANCHOR 14.07 vs rules_bon 15.17 vs Weave 6.28; LLM judges preferred the human drawing over ANCHOR in 88.5%
  (gpt-6-astra, 41/10/1) and 61% (grok-4.6). The "T4 independent readability (D3_lt)" table is empty.
- Takeaway: on the only GT ever used, LLM ≈ rules (Δref_agree ≈ 0.001–0.007) and both are far from the human
  (bends ×3). Domain mismatch with ALIGN (no CMOS IC analog conventions).

### 3.2 Masala-CHAI (`refs/Masala-CHAI`)
- `Dataset/data_1..5`: **1815 textbook schematic images** (830/343/100/316/226; e.g. data_1/107.jpg is a Razavi
  figure) with **no paired netlists locally** (README: dataset "will be available soon"); `analoggenie.jsonl` 2950
  caption→netlist chat records with no image id (no pairing); `sample-output/516jpg/spice.txt` is an LLM-generated
  netlist (generic node numbers). Pipelines (YOLO/Hough + GPT) could extract a noisy netlist from an image; no
  coordinates GT. Use only as a style corpus / VLM-judge exemplars.

### 3.3 EEschematic (`refs/EEschematic`)
- 3 test netlists (`netlist_to_schema/netlist/*.cir`: inverter, OTA, telescopic), prompts encoding placement and
  wiring rules, and good/bad exemplar images (`place_good.png`: series devices vertically aligned, mirrored pairs
  face each other with gates bridged, diff pair with joined sources). No netlist↔human-drawing pairs.

### 3.4 Weave (`refs/weave`)
- Single-file netlist→LTspice tool with round-trip connectivity verifier; `cli/BENCHMARK.md` evaluates on 117
  LTspice-netlisted Circuits-LTSpice circuits for compile rate and exact connectivity only — no layout GT metric.

---------------------------------------------------------------------------------------------------------------

## 4. Formal R3b outputs vs designer drawings (visual, formal_v4 seed 0)

Renders: `results/round3b_final/formal_v4/primary/artifacts/al_<c>__<arm>__s0.display.svg` converted with PyMuPDF.
J/X/Lw/B/WL/area from `results/round3b_final/formal_v4/comparison.csv`.

Byte-identical display.svg, LLM arm (`anchor_v3`) vs strong control (`anchor_v3_twinE`): **11/24 pairs** —
telescopic_ota_with_bias s0+s100, high_speed_comparator s0+s100, current_mirror_ota s0+s100,
switched_capacitor_filter s0+s100, double_tail_sense_amplifier s0+s100, ring_oscillator s100.
J ties 19/24 (LLM wins: cascode s0 3<4, ring s0 1<2, vga s0 10<11, vga s100 9<11; loss: linear_eq s100 2>0).
The LLM-arm final drawing has LLM ancestry (`arr_source` llm*) only for cascode (both), linear_eq s0, ring s0,
sc_dc_dc (both), vga (both) — none of the four `examples/` GT circuits.

| circuit | J (llm/ctl/rule) | agreement with designer | gaps a designer would flag (not in J) |
|---|---|---|---|
| telescopic_ota | 0/0/0 | very close: same column stacks, same pairs, Vinp/Voutn left, gate bars with bias name | LLM arm: m1 left of m2 = designer; **control: m1 right of m2** (J tie). Per-device VDD/GND stubs vs one rail; no ideal source on `id` |
| high_speed_comparator | 5/5/7 | core stack and L/R assignment match (vin left, latch above, reset PMOS outboard) | output inverters split (mp12 top-left, mn14 bottom-left ~650 px apart) instead of one gate; `clk` routed as a wire around the whole sheet (designer: 5 labels); crossings in the core |
| double_tail_sense_amplifier | 4/4/7 | preamp internally matches (load top, inputs VIN left/VIP right, tails bottom) | **preamp and latch side by side** (designer: latch stacked above preamp on one axis); VOP/VON ports cross-placed mid-sheet; DIP net loops around the left/bottom |
| switched_capacitor_filter | 28/28/43 (Lw=20) | little | OTA subckt flattened into xi0/m* transistors in the centre; caps strung vertically with long wires; no horizontal symmetry axis; switches as transistors with vss labels; 20 label symbols |
| current_mirror_ota | 0/0/0 | input pair present but **vinp left** (designer: vinn left) | no whole-circuit mirror symmetry: output mirror stage (m20,m20s,m11,m10,m18,m18s) grouped at the right; net27 wire spans the full width; aspect ≈ 2.7:1 — yet J=0 |
| cascode_current_mirror_ota | 3/4/5 | input pair, m21/m26 over m17, m19/m27 over m15, output on the right, m14 left of m16 | m20/m22/m24/m11 (designer: left fold) placed on the right; bias gens m1pup/m1pdown inserted inside the core; m1nup/ndown at far right |
| telescopic_ota_with_bias | 3/3/11 | m0/m0s/m9/m9s column; vinp left, vinn right | **PMOS load stack (m1,m2,m6,m7) detached to the upper right**, not above m9/m8; bias network scattered (m17 top-centre, m16 and m13/m14 at the bottom); 2540 px tall; designer: compact core on the right, bias on the left, bottom NMOS mirror row aligned |

---------------------------------------------------------------------------------------------------------------

## 5. Relevance to the two round-4 questions

### (a) Why LLM-free ≈ LLM-intent
- The primary objective J = X + Lw saturates: J=0 for all arms on 4/12 circuits (5T OTA, current mirror OTA,
  telescopic OTA, and near-saturated elsewhere), so any intent can only tie.
- Everything the LLM is asked to decide (stage bindings, pair counts/order/direction, L/R satellites, top/bottom
  bands, label nets) concerns designer structure that J does not score; the shared quality filter then selects by J
  among the same legal move space, so the selected drawing is frequently the same candidate (11/24 byte-identical).
- Where intent does change something visible to a designer (telescopic mirror orientation), J ties; where the
  designer convention is to use labels (clk, bias), J penalizes it. A designer-reference metric is the missing
  signal that could make LLM intent measurable — or show it is still useless.

### (b) Do current metrics capture designer quality?
No. `verified`/`visible_full` are electrical/legibility gates; J/B/WL/area are generic graph-drawing costs.
Missing dimensions, all observed in §4: stage organization (stacked vs side-by-side), whole-circuit symmetry axis,
vertical alignment of current paths, inboard/outboard mirror fold, bias network placement and naming,
label-vs-wire use for clocks/biases, input/output side conventions, hierarchy abstraction (OTA block, switch,
inverter gate), rail style. J=0 drawings (current_mirror_ota) can be clearly non-designer-like.

---------------------------------------------------------------------------------------------------------------

## 6. Recommendation

### 6.1 GT to use for an ALIGN-focused evaluation
Build a curated **ALIGN-Ref** set from the pinned ALIGN commit (BSD-3, same commit as the benchmark netlists):
- Tier A (direct names): telescopic_ota, telescopic_ota_with_bias, current_mirror_ota, cascode_current_mirror_ota,
  switched_capacitor_filter (with abstraction rules), double_tail_sense_amplifier (PDF; record the two drawing
  errors).
- Tier B (topology-derived map, store the map + a uniqueness check): high_speed_comparator (map in §1.2B),
  five_transistor_ota (CDB 6-device drawing, drop M1 bias), sc_dc_dc_converter (switch-level).
- Exclude/report as missing: linear_equalizer, variable_gain_amplifier (CAD screenshots of other netlist versions),
  ring_oscillator (none).
- Add two independent drawings of the same family where available (cm_ota.png vs current_mirror_ota sketch;
  CDB SCF vs examples SCF) to estimate a human–human ceiling.
- Transcribe each drawing once into a JSON reference (by hand, two annotators if possible; ~9 circuits, 5–36 devices
  each): per device normalized centre (or grid row/col), mirror flag, abstraction class; port sides; rail style;
  label nets (clk/bias); groups (stages, bias network); symmetry axis and designer pairs; hierarchy blocks.
  Also extract from the git store with `git archive HEAD CircuitsDatabase` (already reproducible) and pin hashes.
- Use NSX (P0 analog cells + selected frame cells of the same families) only as a dev/style corpus and for a
  "family-level" check, not as per-instance GT; use LTspice only for continuity with round 2.

### 6.2 Reference-based metrics that can be computed
Already implemented (`designer_metrics.py`) once a `ref_schematic` exists — need only a reader for the JSON
reference and name maps:
1. Kendall tau-b per axis on device centres with own-slot permutation null (order_agreement, own_slot_null) —
   report raw and **reflection-invariant** (max over L/R mirror of the reference), because the L/R choice of the
   differential halves is partly arbitrary.
2. Row/column grouping ARI (grouping_ari) with a scale-relative tolerance (fraction of median device pitch, not the
   absolute tol=5).
3. Mirrored-pair F1 against designer pairs (mirror_pair_f1, pairs read from the drawing) — tolerance also relative.
4. Terminal vertical-order agreement (terminal_order_agreement).
5. Label-decision F1 (designer label nets: clk, vbias*, etc.) — and drop Lw as a pure cost.
6. conventions_gt with gold ports/rails/structures: flow_down, rail orientation, stack alignment, signal flow.
New, cheap to add:
7. Procrustes-aligned normalized position error (similarity transform fit on device centres; RMSD / device pitch).
8. Stage/group adjacency & separation: fraction of designer groups that are contiguous (bounding boxes do not
   interleave) and the relative arrangement of groups (stacked vs side-by-side).
9. Symmetry-axis agreement: same axis orientation (vertical/horizontal) and fraction of designer pairs reflected
   about one common axis.
10. Port-side agreement (in/out/bias/supply side) and current-path column alignment (PMOS-cascode-input in one x).
Always report content-free baselines (random grid, export order) and the human–human ceiling where two drawings
exist; treat abstracted devices (switch symbols, OTA block, inverter gates, ideal sources) at group level or mask
them, and never feed these references to the generator for the evaluated circuits (they are test GT).
