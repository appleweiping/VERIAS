# Round 5 handoff: ALIGN netlist → schematic correctness review (read this first)

Started 2026-10-31 by the local Claude Code session. The work is handed to a cloud Claude session, because the local
machine is too slow. This file is the single entry point. Keep §4 and §6 current after every step.

## 1. The user's request (verbatim, 2026-10-31; this governs round 5)

> 你先把挂着的目标取消掉，你现在先完整理解一下我们的framework，先不要再去做其他baseline，然后也先别急着写论文，我们的数据集先用align的，然后你帮我找到每个网表对应的他的真实的电路图，然后你用我们的framework依次生成相应的电路图用他的网表，然后我就要比较这两个电路图，看看对不对 ，来做相应修改，你懂我意思吧

> 现在你看看能不能用服务器，然后你之后要做的是先针对framework进行修复和改进，然后让我们这个framework根据网表生成出来的电路图，跟真实他数据库里整理出来的网表所对应的对的官方电路图相同，做到校对和修正，然后同时，你把每一个整理好，分别是网表，我们的framework产生的电路图，他的对的官方的电路图，这样作为ppt的一页。之前的那些ppt你不用管，我们重新弄一个ppt，不用花里胡哨的，就按我需求去做即可，然后我希望你能做到就是说彻底的改好，而不是说改了这个另外一个错了，或者改了这个错了那个错了，我会在你自己改好framework之后，交付ppt（网表，我们framework产生的图，他们对应网表官方正确的图）后，我会自己进行人工比对，然后告诉你哪里有问题，你再做好所有的对应修改framework，然后再看，直到没有任何问题。

The request in plain terms:

- **Out of scope for now:** new baselines, the paper and the old decks. The earlier `/goal` and the round-3 workflows
  are cancelled. The user clears the session goal; the round-3 workflows are stopped.
- **Dataset:** ALIGN only, using each netlist's official ("real") designer schematic.
- **Loop:**
  1. Generate a schematic for every netlist with our framework.
  2. Compare it with the official schematic.
  3. Fix the framework until our drawing is electrically correct and drawn like the official one: same devices,
     connections, port/rail names, and an arrangement like the designer's.
- **Regressions:** fix thoroughly. No regressions: a fix for one circuit must not break another (see §5).
- **Deliverable:** a new, plain PPT with one slide per circuit:
  - the netlist;
  - our framework's schematic;
  - the official schematic.
- **Then:** the user compares the PPT by hand and reports problems. We fix the framework, regenerate the PPT, and
  repeat until the user finds no problem.

## 2. Dataset (done): `data/align_pairs/`

39 pairs of "netlist + official designer schematic", copied byte for byte from ALIGN-public commit `8d3cc2e`
(BSD-3-Clause) by `scripts/align_pairs_build.py`. `data/align_pairs/manifest.json` records, per pair:

- the source folder;
- every image and netlist, with its git blob and sha256;
- the primary netlist and why it was chosen.

Sources:

| Source | Pairs |
|---|---|
| `examples/` designs that ship a drawing | 6 (`ex_*`) |
| `CircuitsDatabase/Sized_Netlists`: low-frequency analog 13, power management 3, RF 4, wireline 8 | 28 (`cdb_lfa_*`, `cdb_pm_*`, `cdb_rf_*`, `cdb_wl_*`) |
| `CircuitsDatabase/Generalized_Testbenches/.../dut`: 2s / 5t / cascode / cm / lv_cas OTA | 5 (`cdb_tb_*`) |

Known input caveats, to resolve per pair before generating:

- Many CircuitsDatabase netlists are **Spectre** syntax (`subckt … ends`, `M0 (d g s b) nmos l=… w=…`, `global 0`).
  Some are hierarchical; for example the clocked comparator instantiates two `NOR` sub-circuits, which the official
  drawing shows as gate symbols.
- Some primaries are **testbenches** around the DUT: `cdb_lfa_switched_capacitor_filter`,
  `cdb_lfa_telescopic_ota_fully_differential_sc_cmfb`. Use the DUT only.
- `cdb_wl_adder` has two non-testbench netlists (`adder.sp`, `Netlist.sp`). Decide which one the drawing shows.
- `cdb_pm_gate_driver_dldo` has two drawings (`Schematic.PNG`, `Circuit_diagram_gate_driver.PNG`).
- Some pairs are the same circuit twice: `ex_double_tail_sense_amplifier` / `cdb_wl_double_tail_sense_amplifier`, and
  the SC filter in `examples/` and in CircuitsDatabase. Keep both. They are useful consistency checks.
- Round 4 found that the CircuitsDatabase SC-filter drawing is a relabelled copy of the `examples/` drawing.

**Pair verification (image ↔ netlist):** four checker agents were started on 2026-10-31. Each looks at the image and
the netlist, then reports:

- the image kind (transistor schematic or block diagram);
- device and port names, and connectivity mismatches;
- the format, hierarchy and testbench status;
- the input to use for generation.

If their results are not in `refine-logs/round5/pair_check.json`, repeat this check first. It decides which netlist
text is the generation input for each pair. Write the decision per pair into `data/align_pairs/inputs.json`.

## 3. Framework: where to read

- **Architecture, data flow and component inventory:** `refine-logs/round4/understand/SYNTHESIS.md`, plus the 9 reader
  notes in the same folder.
- **Round-4 state, environment and conventions:** `refine-logs/round4/HANDOFF.md`.
- **Recommended generation path (round 4):**
  1. `scripts/r4_run_designer.py --arms rules`: designer-aware search with the rule intent and no LLM call.
     Input decks are loaded by `scripts/run_align_deepseek.load_item`, the strict r3 parser `n2s.netlist.parse_top`.
  2. `scripts/r4_export_deliverables.py` writes the display copy (`n2s.junctions.write_presentation`: junction
     dots, node names). It then runs `n2s.reverify` against the deck, renders PNG with cairosvg, and runs
     xschem + Netgen with the name-bound check (`scripts/r4_native_lvs.py`).
- **Explicit hierarchy:**
  - `src/n2s/design_hierarchy.py` keeps definitions, instances and scopes.
  - `src/n2s/hierarchy_render.py` writes one editable page per cell; verify that document with
    `verify_hierarchy_drawio`.
  - The flat path flattens sub-circuits. Official drawings that show NOR/inverter/OTA symbols need the hierarchical
    path or a symbol for the cell.
- **Correctness:** `pipeline.evaluate` (profile r3) is the certificate. `n2s.reverify` re-verifies the saved file.
  `scripts/r4_native_lvs.py` is the independent xschem + Netgen check. Never relabel one as another.
- **Designer-likeness metric:** `src/n2s/designer_fidelity.py` (DF) scores against annotated references. Annotations
  exist only for the 9 round-4 ALIGN-Ref circuits (`data/raw/align_reference_schematics/annotations/`).

## 4. Environment and state (2026-10-31)

- **Local hub:** `E:\DAC_ANCHOR\Netlist2Schematic` (Windows). It is slow, so do not run experiments locally.
- **GitHub:** `origin`, private, `main`. Everything committable is pushed.
- **Experiment server:** a new AutoDL container (Ubuntu 22.04, CPU quota 18, ~500 GB RAM, `/root/autodl-tmp` 50 GB).
  - Host `connect.westc.seetacloud.com`, port **53711**, user `root`.
  - Key auth only. The local machine's key `id_ed25519_seetacloud` is installed, with local ssh alias `n2s-seeta3`
    and local git remote `seeta3`.
  - A cloud session needs its own key added by the user. **Never put passwords or keys in git, logs or chat.**
  - **Set up and working:**
    - Work root `/root/autodl-tmp/n2s`.
    - `repo/`: a git checkout of `main` with `receive.denyCurrentBranch=updateInstead`.
    - Conda env `n2s` (Python 3.11, `requirements.txt`; OR-Tools 9.15.6755, cairosvg OK).
    - Pinned EDA tools restored by `scripts/server/restore_eda_seeta.sh`: `envs/eda`, `tools/eda_bin` (xschem 3.4.5,
      Netgen 1.5.272, ngspice 41).
    - `source /root/autodl-tmp/n2s/env_seeta.sh` before any run. It sets PYTHONPATH, `N2S_PROFILE=r3`,
      deterministic CP-SAT and the tools.
  - **Not yet run:** `scripts/align_pairs_parse.py`, the strict-loader check of all 39 primary netlists.
  - `tests/test_round2_fixes.py` gives 6 failed / 4 passed under `N2S_PROFILE=r3`. The round-4 handoff lists the
    legacy tests as failing outside the curated acceptance set (`scripts/server/verify_round3b.sh`). Confirm this
    before changing code.
  - CPU quota is 18. Keep ≤ 6 search jobs at once (2 CP-SAT workers each).
  - Long jobs: `setsid nohup bash x.sh > logs/x.log 2>&1 < /dev/null &`.
- **Stale material, do not use:** the git worktrees under `E:\DAC_ANCHOR\wt\*` and the branches `r3/*` (the
  round-3 workflow, superseded; `CLAUDE.md` says the eight branches were merged later).

## 5. Plan (next steps, in order)

1. **Inputs.** Finish the pair verification (§2). Decide the generation input per pair: the DUT only, the hierarchy
   kept or flattened, and how Spectre is converted (make the strict parser accept Spectre, or translate it
   faithfully). Run `scripts/align_pairs_parse.py` on the server.
2. **Baseline generation.** Run all 39 through the recommended path with seed 0. Export the deliverables (PNG,
   `reverify`, independent check).
3. **Compare each pair with the official drawing.** Write a per-pair findings table in
   `refine-logs/round5/REVIEW_<n>.md`. Columns:
   - electrical errors;
   - missing or extra devices;
   - port and rail names;
   - hierarchy symbols;
   - arrangement differences (left/right and up/down order, symmetry axis, stacks, port sides, rails, labels vs
     wires, bends).

   Group the findings by **cause in the framework**, not by circuit.
4. **Fix by cause, with a regression harness on all 39 pairs.** For every change, rerun all pairs and require each
   of the following:
   - (a) every drawing stays verified, re-verified and independently name-bound;
   - (b) no pair gets worse on the per-pair checklist from step 3;
   - (c) the designer-likeness score, where an annotation exists, does not drop for any pair beyond a stated
     tolerance.

   Extending annotations to all 39 pairs (round-4 procedure) gives (c) a quantitative basis.
5. **Plain PPT.** One slide per pair: netlist text on the left (scaled to fit), our drawing in the middle, the
   official drawing on the right. Add the pair id and the verification status. Nothing else. Build it with a script
   that reads only the files, so it can be regenerated after every fix round.
6. **Hand the PPT to the user.** Apply their per-pair findings by cause, with the §5.4 regression rule. Repeat.

### 4b. Cloud session (2026-11-01): where the round-5 work actually runs

- The cloud Claude session has no key for `n2s-seeta3`; the user agreed to shut that server down. Everything runs in the
  session container (4 CPUs, 15 GB): Python 3.13 venv `/root/n2s_venv` (`pip install -r requirements.txt python-pptx`),
  pinned EDA tools from `results/round3b_environment/tools/eda_explicit.txt` installed with micromamba into
  `/root/eda/env` (xschem 3.4.5, Netgen 1.5.272, ngspice 41); wrapper scripts as in `restore_eda_seeta.sh`.
- Session environment: `/tmp/claude-0/env.sh` (PYTHONPATH, `N2S_PROFILE=r3`, deterministic CP-SAT, EDA tool paths).
  The container is ephemeral: everything worth keeping is committed to branch `claude/stoic-goodall-lxvczv`.
- Run commands (all 39 pairs, seed 0, round-5 conventions):
  `python scripts/align_pairs_inputs.py` (inputs), `python scripts/r4_run_designer.py --out RUN --arms rules+r5
  --seeds 0 --workers 4 --inputs data/align_pairs/inputs --ids <ids>`, `python scripts/r4_export_deliverables.py
  --run RUN --arm-suffix r5 --seed 0 --out DEL --inputs data/align_pairs/inputs`,
  `python scripts/r5_make_review_deck.py --deliverables DEL --out DECK.pptx`.

## 6. Log (newest last)

- 2026-10-31: Dataset built: `data/align_pairs/` (39 pairs, commit 3a3234a). Server `n2s-seeta3` set up (env, EDA
  tools, repo). Parse check script added. Pair verification started (results pending; see §2).
- 2026-11-01 (cloud session): inputs for all 39 pairs (`data/align_pairs/inputs.json` recipes, `scripts/align_pairs_inputs.py`;
  Spectre front end `src/n2s/spice/spectre.py`; ALIGN generic primitive registry). Baseline (round-4 configuration,
  `--arms rules`) on 36 pairs: 35/36 certified, re-verified and name-bound; the failing one (SC-CMFB telescopic) exposed
  the unused-pin gap (C11 in `REVIEW_1.md`).
- 2026-11-01: framework fixes by cause C1-C13 (`refine-logs/round5/REVIEW_1.md`), all behind the `r5` arm flag; acceptance
  suite unchanged (3 pre-existing failures). Glyphs: kept standard cells (`*n2s:keep`, `src/n2s/cell_symbols.py`) drawn
  as NOR/NAND/INV/OTA symbols, phase-gated MOS as switches, passives with substrate / centre-tap pins.
- 2026-11-01: causes C14-C20 fixed (`REVIEW_1.md`). Final round-5 run on all 39 pairs (`results/round5/run_r5_s0/`):
  39/39 certified, re-verified from the saved file and independently name-bound (xschem + Netgen; 27 Netgen MATCH, the
  rest naming-level). Deck for the user's review: `results/round5/ALIGN_review_round5_v1.pptx` (`scripts/r5_make_review_deck.py`).
  Acceptance suite: the same 3 pre-existing failures; `tests/round4` 24 passed; `tests/round5` 5 passed.
- 2026-11-01: the user's answer to deck v1: "原件对了，布局也要一致，差得很远的地方要修正。ppt更新。再来一轮，直到这些没问题了，我再来人工校对"
  (components right; layouts must agree with the official drawings; fix the large gaps; update the deck; iterate before
  their proofreading). Review 2 (`REVIEW_2.md`): annotations of all 39 official drawings (`data/align_pairs/annotations/`,
  ALIGN-Ref format, evaluation only), layout fidelity DF per pair (`scripts/r5_layout_fidelity.py`), the gate
  `scripts/r5_gate.py` (certified + re-verified + name-bound + DF not lower), causes C21-C29 fixed (SC template, gate
  template, mirror-pair evidence, aspect of single-column drawings, tied dummies, single-ended output stage beside,
  facing current mirrors). Iteration 1: `results/round5/run_r5b_s0/`, `deliverables_r5b_s0/` (39/39 certified,
  re-verified, name-bound), deck `results/round5/ALIGN_review_round5_v2.pptx`, mean DF 0.562 -> 0.602.
- 2026-11-01: review 2 iteration 2 (causes C30-C33: supplies by topology, one axis per differential path + coaxial
  stacking, per-half buffer stages, stack-propagated partners): `results/round5/run_r5c_s0/`, `deliverables_r5c_s0/`
  (39/39 certified, re-verified, name-bound), deck `results/round5/ALIGN_review_round5_v3.pptx`, mean DF 0.630 (round 1
  0.562). A bias-left precedence was tried and not kept (mixed).
- NEXT: still far (REVIEW_2): charge pump, RF mixer / oscillator / LNA, DC-DC (switch ladder), equaliser bridges,
  clock generator compactness, bias placement (narrower rule); then the user's proofreading.

