# I6 — Functional hierarchy, conflict-resolved structure recognition, and scalability

Final design, round 3, revision after review 2 (the "skeptic" review). Date: 2026-10-14. Code base: HEAD 6ca9248,
unchanged. This document replaces the first final design that was at this path; everything from that version that
still holds is kept, and every change is listed in §3.

Artifacts of this stage (all new files; no tracked file and nothing under `dev/`, `repo/` or `runs/` was modified):

- Contract tests, local `tests/round3/`:
  - `test_I6_hierarchy_recognition.py` (analysis stage, 17 tests);
  - `test_I6_final_contract.py` (first final design, 31 tests);
  - **`test_I6_review2_contract.py` (this revision, 16 tests)**.
- Prototype (read-only use of the dev sources): `/media/lenovo/data2/netlist2schematic/r3/I6/final/proto_I6.py`
  (recognition, roles, stage hierarchy) and its first-round probes in `r3/I6/final/`.
- **Probes of this revision**, all in `/media/lenovo/data2/netlist2schematic/r3/I6/final2/`, each `X.py` with its output
  `X.out`, run with `bash run.sh X.py`:
  - `common_I6r.py`: shared helpers (round-2 CP-SAT model copy with hint/fix/block options, block-size control);
  - `rails2_I6r.py`: rail precision by category, declared and name-free modes;
  - `faults_I6r.py`: ContextVar across threads; draw.io read-back of designer edits;
  - `symfeas_I6r.py`: feasibility of one-partner hard symmetry, tiny budgets, constructive witness;
  - `blocks_I6r.py`, `blocks_inv_I6r.py`: block-size control and its renaming invariance;
  - `contig_saved_I6r.py`: can stage containers be drawn on the round-2 placements;
  - `hierprobe_I6r.py`: flat vs flat+contiguity vs block-wise placement at equal effort (L tier);
  - `scale_eval_I6r.py`, `prof_eval_I6r.py`, `wliso_I6r.py`: where verification and evaluation time goes at 63–156
    devices, and the WL-pruned isomorphism;
  - `ltvals_I6r.py`: whether loaders keep independent-source values;
  - `pytest_review2_I6.out`: the new contract tests on HEAD.

---

## 0. Summary

**Problem (user critique 6).** Round 2 recognizes local structures by pairwise enumeration, with no mutual exclusion,
no scores and name-based rails. Three same-type devices on one non-rail source net yield three pairwise "differential
pairs". The placer merges every pair that shares a net into one axis group. The CP-SAT model then becomes infeasible,
and `place.py` L333-335 silently re-solves the affected island with all hard symmetry switched off. That happens on
15.0% of AG-dev and, predicted from recognizer statistics, 34% of AnalogGenie L-tier circuits. The prediction was
validated on a 19/19 sample. Islands are name-based connected components after cutting label nets; they carry no
functional meaning. The draw.io output is flat, and the reader cannot read containers. Runtime is a budget-bound flat
CP-SAT model solved again for every candidate.

**Final design in one paragraph.**

- An explicit, thread-safe `RoleMap` replaces the ambient `rail_context`. It runs in two modes:
  - *declared*: node 0, `.global`, the I2 port spec and the rail name lists are declared rails;
  - *name-free*: node 0 only.
- Topology adds supply-input rails (R1/R3) and **body nets** (R0). The passive-hub rule R4 is **removed**. The
  ideal-source rule R2 waits for parsed source values.
- A candidate recognizer selects building blocks jointly (CP-SAT set packing). It records margins, rejected
  alternatives and composite kinds: multi-pair, latch, bank, plus *extras* for the odd device. Ties are broken
  canonically (WL colours).
- Under the one-partner invariant, hard symmetry is **provably feasible**; a constructive witness is used when the
  budget runs out. The silent fallback is deleted.
- A deterministic stage hierarchy has:
  - one owner per device;
  - compensation, bias distribution and feedback as an **overlay**;
  - **block-size control**: tiny stages merged, oversized stages split.
- Stages are placed **block-wise**, each stage solved alone, then composed in role order. This keeps blocks
  contiguous, so they can be drawn as expanded draw.io containers. Each container has **boundary port cells**, and a
  **two-level verifier** checks the flat model and the block-level quotient.
  - A probe on 10 dev circuits, used as design input: fewer crossings at 42% of the flat solver effort, about 35% more
    area.
- The reader is hardened: parent chains, `<object>` wrappers, free text, container edges.
- Labels become routing-only (rule L1), declared as a **method change**, with an exact placement cache.
- Scalability claims are limited to what is measured. Above about 60 devices the bottleneck is routing and the
  anonymous VF2 isomorphism check, not extraction.

**New evidence of this revision** (details in §1.3 and §3):

| Question (review 2) | Measured answer | File |
|---|---|---|
| Does `rail_context` reach worker threads? | No. LDO with VIN1: 1 pair in the main thread, **4 pairs** in a `ThreadPoolExecutor` worker. `copy_context().run` restores 1. | `faults_I6r.out` |
| Precision of topological rails (declared mode, AnalogGenie 2917) | 1129 non-declared nets become rails: 662 bulk-only (→ body, not supply), 378 carry same-side sources (VIN1 family; resolves **360/408** round-2 conflicts), 67 R1 "other", **22 R4 hubs, 16 of them VOUT/IOUT-type outputs (false)**. ALIGN: 7 R4 hubs incl. `al_powertrain_binary` vout (63 PMOS drains) as ground. | `rails2_I6r.out` |
| Name-free mode | Supply recall 2319/2737 = 84.7% with R4, 2238 = 81.8% without; ground 90.9% / 90.3%. R4 adds 248 unnamed rails (mostly outputs) for 99 recovered named rails: **precision ≤ 29%** → R4 removed. | `rails2_I6r.out` |
| SIN/PULSE sources as rails (LTspice) | The LTspice loader drops every source value (88/88 V, 9/9 I sources empty; the SPICE-text parser keeps them), so the stimulus filter never fires. 14 R2 rails in declared mode, among them `v_signal` (2 circuits), `signal_1/2` (2 circuits) and the AC inputs of the rectifiers. → R2 only with a parsed pure-DC value. | `rails2_I6r.out`, `ltvals_I6r.out` |
| Is one-partner hard symmetry always feasible? | On all 27 round-2 conflict circuits (AG-dev, AG-test, ALIGN, LTspice) plus 20 clean ones: round-2 structures INFEASIBLE on the conflict set; accepted-only structures FEASIBLE/OPTIMAL at 10 det-s (47/47); **fixing the constructive witness gives OPTIMAL on 47/47**. At 0.005 det-s the solver returns UNKNOWN on 46/47 without the hint and still on 39/47 with the witness as a hint → a constructive return path is needed. | `symfeas_I6r.out` |
| Block sizes | AnalogGenie L/XL (1016 circuits): blocks > 16 devices in **295 → 0** circuits; ≥ 3 two-device blocks in **316 → 0** circuits; largest block median 14 → 12, max 35 → 16. ag1072: the 22-device gain stage (24 after absorbing tiny blocks) → 13 + 7 + 4. | `blocks_I6r.out` |
| Renaming invariance of the refined partition | Stage level 230/230 identical; after merge and split: 224 identical + 5 identical up to WL-equivalent ties + **1 order-dependent split (ag0113)** → canonical min-cut required. | `blocks_inv_I6r.out` |
| Can containers be drawn on the round-2 placements? | **No.** Stage boxes overlap in 56/61 (AG-dev) and 60/62 (AG-test) ANCHOR drawings with ≥ 2 stages; 175/269 and 184/271 box pairs overlap. → contiguity must come from placement. | `contig_saved_I6r.out` |
| Flat vs contiguous placement (design input, 10 L-tier dev circuits, heavy load) | All 40 drawings verify. Crossings: flat F 190 (10.4 det-s median), flat+contiguity FC **131** (10.5 det-s), block-wise H **152** at **4.4 det-s**, flat at reduced effort 213. Area +34–36% for FC/H. | `hierprobe_I6r.out` (§4.10.6) |
| What dominates at 156 devices? | extract 4.7 s and readability 9.2 s per call (load ≈ 100), but the anonymous VF2 isomorphism in `graph.equivalent` takes **874 s** (strict) and 179 s (nobulk) on al_test_vga. With WL-colour pruning the same check takes **1.85 s** (same verdict) | `scale_eval_I6r.out`, `prof_eval_I6r.out`, `wliso_I6r.out` |
| Draw.io read-back of designer edits | a free text `vinp` touching a vout wire **shorts the nets** (equivalence False); an `<object>`-wrapped device loses its id (dict key `None`); container-relative edge waypoints change crossings 1→4, oblique 0→2 | `faults_I6r.out`, `pytest_review2_I6.out` |

**MVP.** Core recognition, roles, symmetry and reader fixes (≈ 6 developer days) plus block-wise containers and
the verification speed-up (≈ 2.75 days). Code freeze 10-28, together with I8's method freeze. Scale claims are limited
to ≤ 45 devices unless hierarchical routing is built and measured.

---

## 1. Problem statement and reproduction

### 1.1 The user's point (critique item 6)

- Local structures (differential pairs, mirrors) are recognized and subcircuits are flattened. But the final method
  discards the LLM's blocks, and the islands are connected components after cutting some nets. There is **no
  expandable or collapsible functional hierarchy** (bias / input / gain / output / feedback).
- Recognition has **no conflict handling and no confidence**. Three same-type MOS on one tail give three pairwise
  differential pairs and conflicting hard symmetry constraints. When the solver fails, hard symmetry is switched off.
  The drawing is correctly connected but misrepresents the function.
- **Runtime.** At 26–45 devices the ANCHOR median is about 131 s, against under 4 s for Weave and ELK. Parallel
  candidates are not a substitute for hierarchical abstraction.

### 1.2 Reproduction

Three contract test files, each asserting the correct behaviour, so each fails on HEAD 6ca9248:

| File | HEAD result | Server log |
|---|---|---|
| `tests/round3/test_I6_hierarchy_recognition.py` (analysis stage) | **17 failed** | `r3/I6/pytest_I6.out` |
| `tests/round3/test_I6_final_contract.py` (first final design) | **27 failed, 4 passed** (the 4 are regression guards) | `r3/I6/final/pytest_final_I6.out` |
| `tests/round3/test_I6_review2_contract.py` (this revision) | **16 failed** in 51.6 s | `r3/I6/final2/pytest_review2_I6.out` |

Observed failures in the new file (HEAD):

- **A. Roles**:
  - `n2s.roles` does not exist;
  - `Structures.net_roles` is missing (stimulus source, bulk-only net, passive output hub).
- **B. k-way nodes**: no composite record for node `t` of TRI, so the losing device M3 is not recorded.
- **C. Symmetry**:
  - `place(TRI, time_limit=1e-4)` → `RuntimeError: placement infeasible: UNKNOWN`. The fallback at L333-335 fires on
    UNKNOWN too, and its re-solve also times out.
  - `place(BIAS_AMP, plan={"cols": {"M1": 500}, "rows": {"M6": 40}})` → `RuntimeError: placement infeasible:
    INFEASIBLE`. The plan slack domains are `[0, R]` and `[0, C+64]` (place.py L262-271), so an out-of-range target
    makes the model infeasible regardless of symmetry.
  - `Structures.axis_groups` is missing.
- **D. Hierarchy**: `n2s.hierarchy` does not exist.
- **E. Containers and reader**:
  - no containers are emitted, and `drawio.quotient_check` is missing;
  - an `<object>`-wrapped `dev_M1` is absent from `sch.insts` (it is keyed `None`);
  - a free text `vinp` touching a vout wire makes the extracted Cc terminal land on net `vinp`, so equivalence is
    False;
  - container-relative edge waypoints change crossings 1→4, oblique segments 0→2 and wire_through_symbol 0→2.
- **F. Reuse**: `place.PlacementCache` is missing.

The analysis-stage and first-final failures are listed in those files' logs. In short:

- TRI gives `diff_pairs=[(M1,M2,t),(M1,M3,t),(M2,M3,t),(M5,M6,t2)]`, `tails=[M4,M4,M4,M7]`, and tail→pair "cascodes".
- `_place_single` is called with `use_symmetry=[True, False]` while the status reads OPTIMAL.
- The LDO's VIN gives three pairs, and VIN is cut as an input label.
- Islands change under renaming.
- `flatten_circuit` keeps no path, and no containers are emitted.

Corrections to earlier tests:

- `test_grouped_drawio_reads_back_identically[True]` (analysis) asserted metrics of hidden content in a collapsed
  container. It is superseded by `test_collapsed_container_is_a_view_with_ports` and
  `test_edge_on_container_is_rejected`.
- `test_conflict_resolved_by_matched_context` encodes one heuristic as ground truth. It is complemented by the TRI3
  bank case; gold annotation (E1) decides the general case.
- Several analysis-stage tests assert particular outcomes (exact flipH values, island lists) and run real CP-SAT. The
  new file asserts invariants instead: one partner per device, mirrored columns per axis group, disjoint containers,
  one owner per device, solve counts. It uses short deterministic budgets. Measured on the server: 22.7 s at load ≈ 18
  (reviewer) and 51.6 s at load ≈ 60 (this run).

### 1.3 Extent

**Conflict and silent fallback (round 2).**

- An island symmetry conflict always triggers the fallback: 19/19 predicted, 0/19 false positives
  (`r3/I6/fallback_I6.out`).
- Conflict circuits:

  | Set | Conflict circuits |
  |---|---|
  | AG-dev | 16/107 (15.0%) |
  | AG-test | 8/90 (8.9%) |
  | ALIGN-main | 2/33 |
  | LTspice | 1/54 |
  | AnalogGenie (all) | 396/2917 (13.6%), predicted from recognizer statistics |
  | AnalogGenie L tier | 339/999 (34%), predicted |

- The fallback re-solves only the affected island (it runs per `_place_single`). The correct phrasing is "lost all
  hard symmetry in the affected island".
- On fallback circuits, 31/138 (22%) transistor symmetric pairs end on one row and mirrored, against 17/20 (85%)
  without fallback.
- Saved L-tier ANCHOR runs: conv_symmetry 0.207 vs 0.965, convention_score 0.838 vs 0.939.

**What causes the conflicts** (this revision, `rails2_I6r.out`, declared mode).

- Of the 408 round-2 conflicting shared-source nets in AnalogGenie, **360 become rails**. All 360 are in the category
  "carries same-side sources": the VIN1 family of LDO and power-stage supply inputs, plus a few local supplies.
- The other 48 are resolved by selection:
  - 25 to one pair;
  - 8 multi-pair, 1 latch, 1 larger composite;
  - 9–12 banks;
  - 1 to no pair.

  (`r3/I6/final/sweep_declared.out`; the bank count differs between the two sweeps, 12 vs 9, because the name-free
  sweep turns 3 more nets into rails.)
- The "≈ 85%" figure of the analysis stage was a projection from name classes. The measured share is 360/408 = 88.2%.
  Whether those 360 rails are *correct* is not established without gold labels, so a targeted audit is added (§7 E1b).

**Rail inference, all categories** (declared mode, non-declared nets that become rails):

| Category | AG-dev | AG-test | ALIGN-main | LTspice | AnalogGenie |
|---|---|---|---|---|---|
| bulk-only (well / body net) | 25 | 24 | 0 | 0 | 662 |
| carries same-side sources (VIN1 family, local supply) | 15 | 7 | 4 | 3 | 378 |
| R1 "other" (e.g. `net22` with 2 PMOS bulks, 2 NMOS drains, 1 R) | 3 | 1 | 0 | 0 | 67 |
| R4 passive hub (removed) | 2 | 0 | 7 | 2 | 22 (16 'out'-class) |
| R2 ideal source (gated on source values) | 0 | 0 | 0 | 14 | 0 |

**Name-free mode** (node 0 only), AnalogGenie:

- named-supply recall 2319/2737 (84.7%); without R4 2238 (81.8%);
- named-ground recall 2651/2917 (90.9%); without R4 2633 (90.3%);
- named rails put on the wrong side: 5;
- unnamed nets made rails: 1358, of which R4 hubs 248 (e.g. ag0046 VOUT1/VOUT2, ag2736 net11/net12/net15/net18),
  bulk-only 662, source-carrying 381, other 67;
- 13 real tails lost (vs 3 in declared mode).

**Other recognizer defects** (analysis stage):

- tail→pair "cascodes" in 62/107 AG-dev and 2036/2917 AnalogGenie circuits;
- duplicated tails in 43 circuits;
- 492 round-2 pairs in which one device is switched off by a rail-tied gate.

**Islands.**

- Every multi-island partition collapses under renaming: 416/416 in AnalogGenie.
- 346 single-device islands in AnalogGenie.
- Labels change the partition in 55% of circuits (I3, `I3_design.md` §4.3).

**Hierarchy lost at every boundary.**

- 33/2950 AnalogGenie netlists contain subckt instances, and the loader drops them.
- 10/33 ALIGN-main circuits are flattened with `_` and lose their instance tree.
- `flatten_circuit` keeps no path.
- `to_drawio` emits every cell with `parent="1"`.
- `read_drawio` ignores `parent` and `<object>` wrappers and reads free text as net labels (§1.2).

**Block sizes of the stage partition** (prototype, before control):

| Set | Circuits with a block > 16 devices | Circuits with ≥ 3 two-device blocks | Circuits with a singleton block | Largest block (median / max) |
|---|---|---|---|---|
| AG-dev | 21 | 16 | 14 | 10 / 35 |
| AG-test | 16 | 18 | 16 | 9 / 25 |
| ALIGN-main | 2 | 4 | 15 | 5 / 140 |
| AnalogGenie L/XL (1016) | 295 | 316 | 153 | 14 / 35 |

**Runtime.**

- Isolated T3 run, L tier (`r3/I6/t3_I6.out`):
  - ANCHOR median 106.7 s (4 candidates of about 26.7 s each) plus 20.5 s of replayed LLM latency;
  - Rules-BoN 114.4 s, Rules 27.6 s, Weave 3.3 s, ELK 1.5 s.
- Per candidate:
  - CP-SAT takes 75–79% of the time; 9/10 L-tier solves end FEASIBLE at the 10 det-s budget;
  - routing takes 15–20%;
  - verification, evaluation and recognition each take ≤ 2%.
- Above about 60 devices (`r3/I6/prof_align_I6.out`):
  - 63 devices: 140 s, of which routing 114 s;
  - 156 devices: 1022 s, of which routing 337 s, the verify ladder 208 s (8 equivalence calls) and evaluate 433 s.
  - This revision attributes the 208 s and 433 s to the VF2 isomorphism, not to extraction (§4.12).

---

## 2. Root cause

**A. Recognition is pairwise enumeration without exclusion, scores or net roles** (`src/n2s/recognize.py`).

- `recognize()` L92-105 pairs every same-kind pair with a shared non-rail source. `used_dp` (L93, L105) is never read.
- Rails come from names only: `is_ground`/`is_supply` (netlist.py L36-37, L127-141).
- The cascode test (L122-129) accepts any `drn(lower)==src(upper)`, so a tail is reported as a cascode of each pair
  device.
- Tails are appended once per pair (L137-141).
- Propagation (L143-199):
  - seeds with all pairs (L147, L157-162), with no one-partner check;
  - fixes mirrored nets first-come via `setdefault` (L153-154);
  - breaks ties by netlist order.
- `self_sym` (L201-206) takes every device on a shared source.
- `Structures` (L18-34) has no candidates, scores or conflicts.
- `classify_port` (L62-76) is a name regex.

**B. Placement turns a recognition conflict into a silent relaxation** (`src/n2s/place.py`).

- `symmetry_groups` (L121-142) merges every pair that shares any non-rail net into one axis.
- `_place_single` (L208-215) imposes `r[a]==r[b]`, `x[a]+x[b]==A2` and `x[a]!=x[b]`. Two partners of one device are
  then forced into one slot, which `AddAllDifferent` (L172) forbids.
- L333-335 re-solves with `use_symmetry=False` on **any** non-feasible status, UNKNOWN included. If the re-solve also
  fails, it raises.
- The returned `Placement` (L344-346) carries the inner status and no flag.
- Two further feasibility leaks:
  - plan slacks with bounded domains (L262-271: `pr` in `[0, R]`, `pc` in `[0, C+64]`);
  - column compaction (L339-343), which remaps used columns monotonically. Inside a group's span, non-members on
    asymmetric columns can then break `x[a]+x[b]` equality for multi-pair groups.
- `paper/sections/method.tex` L36-41 presents the constraints as hard.

**C. No functional hierarchy.**

- `island_split` (L408-441) cuts label nets and name-classified in/bias/clk "auto bridges" (L431). `place()`
  (L444-505) places islands side by side in name-class order (L464-470), and labels change the partition (L454-455).
- The final configuration keeps only `label_nets` (`scripts/run_bench.py` L143; `agent.run_agent` L280-283). LLM
  blocks and rail roles are discarded.
- `netlist.flatten_circuit` (L346-369) keeps only prefixed names. `datasets.analoggenie` (L29-35) drops subckt
  netlists; `load_spice_top` (L51-67) flattens with `_`.
- `drawio.to_drawio` (L54-113) emits `parent="1"` everywhere.

**D. The reader is not robust to edits a designer makes in draw.io** (`drawio.read_drawio` L175-241, new in this
revision).

- Cells are keyed by `mxCell@id` (L182). draw.io moves the id and label to an `<object>`/`<UserObject>` wrapper as soon
  as a custom property is added, so wrapped cells get the key `None` and overwrite each other.
- Any style containing `text` with a value is a net label (L198). Free annotations therefore become connectivity.
- Vertex geometry (L190) and edge points (L224-231) are read as absolute, although children of a container are
  parent-relative.
- Edges may end on any vertex, containers included (L233-237).

**E. Roles are ambient state.** `rail_context` is a `ContextVar` (netlist.py L113-141). Worker threads do not inherit
it. Generation runs inside it (`agent.realize_intent` L195-198) while evaluation runs outside with name rails
(L199-200). Inferred supplies such as VIN1 are therefore drawn as rail symbols but scored as signals.

**F. Runtime: a budget-bound flat model solved per candidate, plus anonymous isomorphism at scale.**

- `_place_single` has C = n columns (L167), a 10 det-s budget and interleaved search with 4 workers (L320-331).
- Pools re-run placement per candidate:
  - ANCHOR: `run_agent.candidate` L280-289 → `realize_intent` → `place`;
  - Rules-BoN: `run_bench.py` L110-124.
- The safe-mode ladder re-realizes and re-verifies up to 6× (`agent._realize_intent` L215-227).
- Equivalence is decided by networkx VF2 with label-only node matching (`graph.equivalent` L61-68,
  `iso_net_mapping` L180-189). It is called three times per `evaluate` and once per ladder rung. On circuits with many
  interchangeable cells this search is the bottleneck (§4.12).

**G. Evaluation inherits the defect.** `pipeline.evaluate` (L30) and `agent.realize_intent` (L200) score conventions
against `recognize(c)`, the generator's own recognizer. `metrics.conventions` (L268-279) counts every `sym_pair`, so
conv_symmetry is capped on conflict circuits for every method (Weave and ELK score 0.000 there).

---

## 3. Response to review 2

### 3.1 Must-fix items

| # | Review item | Verified? | Change in this design | Evidence |
|---|---|---|---|---|
| 1 | k-way nodes: max-weight matching + bank under-specified (StrongARM, DDA, split pair, odd k); name tie-breaks contradict invariance | Confirmed for the analysis-stage design. The first final design had already replaced matching; this revision completes it. | §4.5–4.6: joint CP-SAT set packing over seeds **and** derived pairs (device-disjoint), with (a) cross-coupled seeds weighted above differential seeds, so a cc pair is never displaced by a diff seed through a shared device; (b) several disjoint pairs per node allowed (`multi_pair`, `latch`, `composite:*`) on one shared axis; (c) a net-mirror agreement bonus maximized jointly; (d) `bank` only when the side partition stays ambiguous (margin < δ). The **odd remainder** is recorded as `extras` and placed on the axis (soft). Tie-breaks use WL colours shared with I8's `canonical_order`; WL-equivalent ties that change the drawing class become `bank`/`uncertain_pairing`, and all other ties are identical up to automorphism. No name tie-breaks. | Prototype oracle 26/26, incl. StrongARM (LATCH), QUAD, DDA, TRI3 bank (`r3/I6/final/oracle_final_I6.out`). Renaming + shuffle: AnalogGenie 2914 identical + 3 identical up to automorphic ties. New test: `test_losing_device_of_an_odd_node_is_recorded_on_the_composite`. |
| 2 | Net roles: circular order; VB vs input; LTspice sources; measured misses/extras; name prior vs name-free; ContextVar | All verified, plus two new defects found (R4 makes outputs rails; LTspice source values are empty) | §4.2–4.3, 4.8:<br>(1) fixed order S0–S11 in which no step reads a later output; the seed feature uses only "gate driven by a diode-connected device";<br>(2) an external pin is `bias` iff it gates only tails, mirror members, cascode uppers or shared-gate pairs (plus rail-sourced current sources), and `signal_in` iff it gates an accepted differential seed;<br>(3) R2 only with a parsed DC value (I1/I7), otherwise off;<br>(4) **R4 removed**, **R0 body role** for bulk-only nets, precision table, targeted audit E1b;<br>(5) two modes: renaming invariance claimed only for *name-free*; *declared* claims "names enter only through the declared rail set";<br>(6) explicit `RoleMap` argument everywhere, `rail_context` kept as a shim. | `rails2_I6r.out` (table in §1.3); `faults_I6r.out`: worker thread 4 pairs vs 1; external pins gating tail/mirror/cascode → bias 1750/1902 (395/417 not named as bias) (`sweep_declared.out`). Tests: `test_rolemap_is_explicit_and_survives_worker_threads`, `test_stimulus_source_is_not_a_rail`, `test_bulk_only_net_is_a_body_net_not_a_supply_domain`, `test_passive_output_hub_is_not_a_rail`. |
| 3 | Symmetry: fallback also on UNKNOWN; "minimal relaxation" only if OPTIMAL; prove feasibility or label relaxations | Verified (L333 condition; HEAD raises on UNKNOWN in the new test). Two further leaks found: plan slack domains and column compaction. | §4.10.1–4.10.4: **feasibility lemma** (one partner, pairs inside one block, C ≥ n, slack domains widened) with a constructive witness W. Solve protocol: hint W; on UNKNOWN retry once at 4× budget; then **return W** with `status="CONSTRUCTIVE"`, `budget_exhausted=True`. Hard symmetry is never dropped and INFEASIBLE is a bug. Relaxation only for soft symmetry sources, via assumptions in a two-phase solve, labelled `proven_necessary` or `budget_limited` with a core. Symmetry-preserving compaction. `method.tex` L36-41 corrected now. | `symfeas_I6r.out`: round-2 structures INFEASIBLE on 27/27 conflict circuits; accepted-only FEASIBLE/OPTIMAL 47/47 at 10 det-s; W fixed → OPTIMAL on 47/47; 0.005 det-s → UNKNOWN on 46/47 without and 39/47 with the hint (so the return path is needed). Tests: `test_budget_exhaustion_keeps_hard_symmetry`, `test_out_of_range_plan_targets_do_not_disable_symmetry`, `test_symmetry_survives_column_compaction`, `test_no_fallback_and_relaxations_reported`. |
| 4 | Hierarchy inconsistent (feedback as node and edge); no block-size control | Verified (ag1072 22-device gain stage; many 2-device blocks; the analysis-stage partition differs from the prototype's, e.g. ag0469 is [10, 7, 5, 2] here, not six 2-device blocks) | §4.9: **one owner per device** (stage leaf, or the design/instance level for relation devices). Compensation, bias distribution and feedback form an **overlay** of `HRelation`s and `SignalFlow` back edges, never subtrees. **Block-size control**: merge stages with ≤ 2 non-capacitor devices that are not a complete accepted structure into their consumer, else driver, else neighbour; split stages with > 16 devices by a canonical balanced min-cut on the macro graph (accepted structures contracted). Cycles: back edges are by definition dist[v] ≤ dist[u], so the forward graph is acyclic; unreached cyclic parts (ring oscillators) get role `other`. | `blocks_I6r.out`: L/XL circuits with a block > 16: 295 → 0; with ≥ 3 two-device blocks: 316 → 0; ag1072 gain 22 → 13/7/4; ag0469 [10,7,5,2] → [10,9,5]. Tests: `test_block_size_control`, `test_every_device_has_exactly_one_owner`, `test_feedback_is_an_overlay_not_a_subtree`. |
| 5 | Collapsed containers do not support "verified in any view state" | Agreed. The reader is also not robust to ordinary edits (new finding). | §4.13: (a) **boundary port cells** (`n2s=hport`), one per boundary net crossing, children of the container on its border, bound by name per I2; (b) inter-block wires are split at and end on hports; (c) **two-level verification**: level 1 = the I1/I2 verifier on the flat model, level 2 = `quotient_check`, the block-level quotient extracted from containers and hports vs the netlist contracted by blocks, with fixed port bindings and no unported crossings; (d) edges ending on a container → `ValueError`; (e) parent-relative geometry for vertices **and edge points**; (f) containers emitted expanded with `collapsible=0` in the MVP. The collapsed view is a generated **block page** (stretch) verified by level 2. A designer-collapsed container fails `view_check`. Additionally: `<object>` unwrapping, free text = annotation, defusedxml. | `faults_I6r.out`; tests `test_boundary_ports_bind_every_crossing_net`, `test_edge_waypoints_inside_a_container_are_parent_relative`, `test_object_wrapped_cells_keep_id_and_label`, `test_free_text_is_an_annotation_not_a_net_label`, `test_edge_on_container_is_rejected`, `test_collapsed_container_is_a_view_with_ports`. |
| 6 | Evaluation circularity: E0 tautological; frozen recognizer = home advantage; E5 leaks via titles; uncalibrated numbers in titles | Agreed | §7:<br>• E0 has two parts: the round-2 prevalence (motivation) and the new code's invariants. Neither is reported as a result; the result is precision/recall against gold (E1).<br>• Conventions are scored only against **independent references**: designer gold (E1) and, on the ALIGN set, ALIGN-public's designer constraint files and ALIGN's own annotator (needs mirroring at a pinned SHA, decision D7). Elsewhere they are reported as self-consistency, never used for ranking.<br>• E5 is a 2×2 within-subject design (layout {block-wise containers, flat} × annotation {role titles, none}).<br>• Titles carry a role word only; numbers only after AUROC on gold. | §7 E0, E1, E5; §4.13 titles. |
| 7 | Runtime evidence: 5.7 s vs 24.6 s was measured under load and compares budgets, not hierarchy | Agreed; the analyst's own variant C contradicted "cheaper at the same quality" | The 5.7/24.6 s figure is **withdrawn as evidence**. Claim 4 depends only on E2/E3: an idle machine (load reported), det-s next to wall time, solve counts, and quality-at-equal-effort curves. This revision adds an equal-effort probe (L tier, pitch ladder) of flat, flat+contiguity and block-wise placement as **design input**, not as a paper result. | `r3/I6/final/place_probe_I6.out` (variant C: L wall 32.1 → 24.9 s, crossings 171 → 201); `hierprobe_I6r.out` (§4.10.6). |
| 8 | MVP does not touch > 60 devices; move the spatial index into the MVP or restrict claims | Partly confirmed. The measurement shifts the remedy: at 156 devices extract is 4.7 s and readability 9.2 s per call, but VF2 takes 874 s (strict) and 179 s (nobulk); WL-pruned VF2 takes 1.85 s. | MVP item 7: WL-pruned isomorphism (node match on WL colour, one shared mapping per evaluation) or I1/I2's name-bound verifier, plus the grid spatial hash for extract/readability. Routing remains flat, so every scalability claim is **limited to ≤ 45 devices** unless hierarchical routing (stretch) is measured in E2. | `scale_eval_I6r.out`, `prof_eval_I6r.out`, `r3/I6/prof_align_I6.out`. |
| 9 | Placement reuse is a method change | Agreed, and quantified | §4.10.7: **rule L1** (labels are routing-only; islands and name-based auto-bridges removed) is the method change, declared in the paper, for ANCHOR, Rules-BoN and every I3 control alike. Under L1 the cache is exact. With today's pool shapes it saves **1 of 4** CP-SAT solves for ANCHOR (seeds {0,1,2} + default at seed 0) and **none** for Rules-BoN (seeds {0..3}). Candidates that share a seed differ only in labels and routing, and are chosen by `agent.score` (0.3 per label, I4 owns the revision). E4(f1) L1 vs label-cut islands at the same pool; E4(f2) solves and time. The **hierarchy-boundary label policy** `HierBoundary` is registered as an I3 control in I3's selector registry and in I8's pre-registration before the locked set runs. | `run_bench.py` L117-118, `agent.py` L301-307; test `test_placement_cache_solves_once_per_seed_not_per_label_set`. |

### 3.2 Should-fix items

| Item | Adopted change |
|---|---|
| Schedule credibility | Two tiers: **core ≈ 6.0 d** (roles, recognizer, symmetry, hierarchy annotation, reader hardening, cache/L1, tests) and **containers + verification speed ≈ 2.75 d**. `place_hier` top-level macro CP-SAT, the collapsed block page, the `.subckt` instance tree in the drawing, calibration and hierarchical routing are stretch goals (§5). |
| Gold annotation over-committed | E1: **40 circuits** annotated by one designer, **20** of them double-annotated (Cohen's κ), drawn from I8's new-source set plus the ALIGN core. Confidence reported as **AUROC** (correct vs incorrect), with a reliability diagram for illustration only; no ECE claim. Plus a 50-net rail audit (≈ 1 designer hour). |
| Precise claims | "lost all hard symmetry **in the affected island**"; 34% is "predicted from recognizer statistics, validated on a 19/19 sample". |
| Sensitivity to heuristics | E1c: per-rule ablations against gold (R1, R3, R0, mirror exclusion, off-device exclusion, agreement β, bank δ, one-fresh-net extension, merge T_min, split K_max). The extension changes accepted pairs in 1407/2917 circuits, so it stays **off** unless E1c shows a precision gain. |
| I7 consistency | Inferred stages are exported as **groups/annotations** (xschem/KiCad text and attribute groups), never as new `.subckt` cells. Only genuine netlist `.subckt` hierarchy maps to hierarchical sheets or instances. `flatten_circuit` keeps both the path and the instance parameters (I1). |
| Same role map for evaluation | `evaluate(c, sch, roles=...)` takes the evaluation role map explicitly (gold if available, else name-based). Rows report the generation map (`roles_gen.mode`) and flag nets whose role differs (e.g. VIN1 drawn as a supply, evaluated as a signal). Rail-orientation conventions are reported under both maps where they differ. |
| Top-level macro placement details | §4.10.5: block macros with pin offsets on their boundaries. Equal axes for differential blocks are *soft* (penalty), so NoOverlap2D and the order constraints are never contradicted. The bias block is constrained to the left column or the top band. Feedback blocks are placed below the forward path (soft). The stage graph is acyclic after the overlay by construction. |
| Novelty positioning | §8: building-block recognition (Hsu & Lin 2022; Massier sizing rules; GANA) and hierarchical constraint extraction (ALIGN/Kunal et al.; Eick et al. TCAD 2011) exist. The defensible contribution is schematic-specific: a name-independent hierarchy with boundary ports, verifiable flat **and** at block level, explicit relaxation reporting, and feasibility by construction. ALIGN's annotator is a **baseline recognizer** in E1 (D7). |
| Tests | New tests assert invariants with short deterministic budgets (§1.2). |
| Container titles parsed as labels | The reader treats only `n2s=netlabel` cells as labels. Swimlane titles are already not parsed (verified, `faults_I6r.out` case d). Free text becomes an annotation. Fault injection in E6. |

### 3.3 Residual reviewer attacks and how the design answers them

| Attack | Answer, or concession |
|---|---|
| "The hierarchy is a rule-based CCC partition plus role heuristics; ALIGN and Eick et al. did this for layout." | Conceded for the partition idea. The paper claims the *schematic-specific* parts: one owner per device, a feedback/compensation overlay, boundary-port containers, two-level verification, and feasibility-by-construction of symmetric placement. It makes no novelty claim for recognition or partitioning (§8). |
| "Runtime is still ~10× Weave/ELK at L tier; XL/ALIGN take minutes to hours." | Conceded. E2 reports the quality–time Pareto front and the time to the first verified schematic. Claims are limited to ≤ 45 devices unless hierarchical routing is measured. |
| "Stage roles on a small author-recruited gold set; class mix" | E1 reports per-class accuracy (fully differential/CMFB, SC, comparator/latch, LDO/power, bandgap) and failure rates; `other` is a first-class answer. No role claim is made beyond the measured classes. |
| "Invariance only in name-free mode" | Stated as such: name-free is the invariance mode; declared is the shipped default, and its accuracy on meaningfully named designs is reported separately (E7). |
| "What does the LLM still contribute?" | Under L1 the LLM chooses label nets for routing only. The I6 hierarchy does not use the LLM. `HierBoundary` is a zero-LLM control registered with I3, so the comparison is explicit. |
| "Containers help comprehension?" | No claim before E5. The 2×2 design separates layout from annotation. |
| "Convention metric is author-defined" | Conventions are scored only against gold or ALIGN's independent constraints/annotator; otherwise they are labelled self-consistency. |
| "Confidence is hand-weighted log-odds" | Called a **margin score** in the paper. AUROC on gold is reported. The API field `confidence` = logistic(margin) with `calibrated=False` until E1. |

---

## 4. Design

### 4.1 Scope and positioning

ANCHOR is a netlist-to-schematic **framework**. Its output preserves the circuit (I1), binds ports (I2) and can be
continued in EDA flows (I7). I6 contributes:

1. **Building-block recognition** that is conflict-free, records margins and alternatives, and is invariant to
   renaming in name-free mode. It compiles into hard symmetry constraints that are feasible by construction, or are
   explicitly reported when relaxed.
2. **A verifiable functional hierarchy.** Stage containers hold I1 device records. Their boundaries are I2-bound port
   sets. They are checked flat and at block level. Genuine `.subckt` hierarchy maps to I7's hierarchical
   sheets/instances; inferred stages map to groups.

The LLM is not used for structure. Its remaining role (label choice) is independent of I6 under rule L1.

### 4.2 RoleMap, modes, and the fixed inference order

```python
# src/n2s/roles.py (new)
@dataclass(frozen=True)
class NetRole:
    net: str
    role: str             # supply | ground | body | bias | signal_in | control_in | signal_out | internal
    rule: str             # declared | R0 | R1 | R2 | R3 | S8 | S10 | gold
    margin: float         # evidence margin (uncalibrated); inf for declared
    confidence: float     # logistic(margin) until calibrated (RoleMap.calibrated says which)
    alternatives: tuple   # (role, reason) pairs, e.g. ('tail', 'fed by M0 from VIN1')
    domain: str | None    # supply domain (I2), e.g. 'VIN1'; inferred supplies keep their own name

@dataclass(frozen=True)
class RoleMap:
    mode: str             # 'declared' | 'name_free' | 'gold'
    roles: Mapping[str, NetRole]
    calibrated: bool = False
    def role(self, n): ...
    def is_supply(self, n): ...
    def is_ground(self, n): ...
    def is_rail(self, n): ...
    def is_body(self, n): ...
    def key(self) -> str: ...    # stable hash for caches and result rows

@dataclass(frozen=True)
class RailDecl:
    ground: frozenset            # node 0, .global grounds, I2 ground domains, (declared mode) name list
    supply: frozenset
    source: dict                 # net -> 'node0' | 'global' | 'i2_spec' | 'name_list' (logged)

def declare(c, mode="declared", i2_spec=None) -> RailDecl
def infer_roles(c, decl: RailDecl | None = None, mode="declared") -> RoleMap      # S1-S2
def control_roles(c, st, rm: RoleMap) -> RoleMap                                   # S8
```

**Explicit passing.** Every function that today calls `netlist.is_supply`/`is_ground` takes `roles: RoleMap`. The list:

- `recognize`;
- `place.analyze_devices`, `symmetry_groups`, `_place_single`, `place`;
- `realize.choose_symbol`, `realize._place_rail`;
- `route`;
- `metrics` / `pipeline.evaluate` (the evaluation map);
- `hierarchy.build_hierarchy`.

`netlist.is_supply(n)` remains for name-based legacy uses (`graph.net_class` until I1/I2 replace it).
`rail_context(...)` becomes a deprecated shim that builds a RoleMap and passes it on. Any worker pool (candidates,
leaf solves) receives the RoleMap as an argument. The faults probe shows why this is needed (1 pair in the main
thread, 4 in a worker). Guarded by `test_rolemap_is_explicit_and_survives_worker_threads`.

**Modes.**

- `declared` is the shipped default. Declared rails:
  - SPICE node 0;
  - `.global` nets;
  - the I2 port-binding spec's supply/ground domains;
  - the rail name lists (`GROUND_NAMES`, `SUPPLY_NAMES`, the vdd/vcc patterns), each logged with its source.
- `name_free` declares node 0 only, plus an I2 spec if the *user* supplied one explicitly. It is used for
  I8's anonymized arms (`G_free`) and for every renaming-invariance claim.
- `gold` uses annotated roles (evaluation only).

**Fixed inference order** (no step reads a later output; the only iterations are a monotone fixpoint inside S2 and one
CP-SAT solve with one re-solve per seed inside S6):

```
S0  parse (+ I7 completeness audit)                             -> Circuit (Device.path, Circuit.hierarchy)
S1  declare(c, mode)                                             -> RailDecl
S2  rails R0 (body), R1, R2 (only with parsed DC values), R3     -> RoleMap (rail part) + ambiguity records
S3  mirrors (shared control+source, diode reference)            reads S2
S4  seed candidates (diff, cross-coupled) + local features      reads S2, S3
S5  per-seed propagation trees + net-mirror maps                reads S4
S6  joint selection (CP-SAT) + margins + reasons                reads S4, S5
S7  composites / banks / extras; tails; cascodes; axis groups   -> Structures (accepted-only legacy fields)
S8  control-net roles (signal_in / bias / control_in)           reads S7
S9  stages: channel-connected components under S2 rails; bias generator merge; block-size control
S10 relations overlay (compensation, bias distribution), signal flow, roles, feedback overlay
S11 (stretch) LLM rename/merge proposals, accepted only if S9/S10 invariants hold
```

The only "bias-like" feature before S8 is local: "gate driven by a diode-connected device", which needs rails only.
This removes the circularity the review identified (bias role → pair score → bias role).

### 4.3 Rails and body nets (S2)

Terminal classes: `g` (gate/base or controlled-source sense pin); `Ps/Pb/Pd`, `Ns/Nb/Nd` (source/emitter, bulk,
drain/collector by polarity); `R` (two-terminal element); `X` (subckt pin). For a supply candidate the side is S = P,
for a ground candidate S = N.

Rules, applied in order R0, then R1 and R2 as a monotone fixpoint, then R3:

- **R0 body.** A net whose terminals are only bulks (any polarity) gets role `body`.
  - It is not a rail and not a supply domain.
  - It is drawn as an ordinary named net with a body-tie flag; I2 binds it by name.
  - Today these nets become supplies via R1: 662 in AnalogGenie, 25 in AG-dev, 24 in AG-test.
  - The prototype's docstring defined R0, but the code never populated it ("body nets: 0" in every sweep).
- **R1 well/substrate tie.** The net is a rail on side S if:
  - foreign_S ≥ 2, or foreign_S ≥ 1 together with an S-source, where foreign_S counts the S-bulks of devices whose
    channel is elsewhere; and
  - it has no S-drain, no opposite source/bulk and no X pin;
  - or foreign_S ≥ 2 and the net is *dominant*: ≥ 4 S-sources and odd terminals ≤ ¼ of the own terminals.

  The 67 "R1 other" nets (2 PMOS bulks, 2 NMOS drains, 1 R; e.g. ag1955 net22) stay rails with a low margin and go
  into the audit (E1b).
- **R2 ideal source.** A V source to an anchor rail with a **parsed, pure DC value** (no SIN/PULSE/PWL/EXP/SFFM
  waveform and no `AC` small-signal spec), no gate, no S-drain, and ≥ 2 other terminals.
  - **Disabled whenever the source value is unavailable.** The SPICE-text parser keeps values (`'12'`,
    `'SINE(0 10m 1k)'`, `'DC 1.2 AC 1'`), but the LTspice `.asc` loader drops all of them: 88/88 V sources and
    9/9 I sources have empty values (`ltvals_I6r.out`). The 14 R2 rails it produced in LTspice were mostly stimuli:
    `v_signal`, `signal_1/2`, the rectifier AC inputs.
  - In LTspice it is enabled once I7's loader keeps the values (the stimulus test then uses the parsed waveform kind).
- **R3 multi-device.** All of the following:
  - no S-drain;
  - no R/L/I element to a same-side anchor or to a stronger R3 candidate (the tail test);
  - no gate and no opposite source/bulk unless dominant;
  - an opposite-drain node with ≤ 3 S-devices is "externally fed", not a rail;
  - and either ≥ 2 devices with source **and** bulk on the net, or ≥ 3 devices with an S-source/bulk or an opposite
    drain.
- **R4 passive hub: removed.** With declared rails it fired 22 times in AnalogGenie (16 'out'-class nets such as
  ag0099 VOUT1/VOUT2 and ag0101 IOUT1), 7 in ALIGN (`al_powertrain_binary` vout with 63 PMOS drains made ground) and
  2 in LTspice. In name-free mode it made 248 unnamed rails while recovering 99 named ones.
- **Ambiguity record.** A non-rail net fed by exactly one S-channel device from a rail, carrying ≥ 2 S-sources
  including a diode reference, gets `alternatives=[('switched local supply', ...), ('tail', ...)]`, e.g. ag0311 net014.
  It is never a rail.

**Policy (decision D1).**

- Rails = declared ∪ inferred. A declared rail is never removed by topology.
- Inferred supplies keep their name and become separate supply domains: a supply symbol labelled VIN1, bound by I2.
- Body nets are drawn as named nets.
- Margins:
  - declared: ∞;
  - R1/R3: `log1p(#own terminals) − log1p(#odd terminals)`;
  - ambiguous records: 0.

**Measured effect** (`rails2_I6r.out`, declared mode, AnalogGenie):

- 360/408 round-2 conflicting shared-source nets become rails, all in the source-carrying category;
- real tails lost: 3/2722 (`r3/I6/final/sweep_declared.out`);
- 13 real tails lost in name-free mode.

### 4.4 Structure candidates (S3–S5)

**Mirrors (S3).** Transistors grouped by (kind, control net, source net), with ≥ 2 members, ≥ 1 diode-connected
member, and a control net that is not a rail.

**Seeds (S4).** For each source node s, every same-kind transistor pair with source s is a candidate.

- **Differential seed:**
  - s is not a rail;
  - distinct gates and drains; neither device diode-connected;
  - **neither device switched off** by a rail-tied gate (excludes 492 round-2 pairs in AnalogGenie);
  - **neither device a mirror output on s** (excludes 167; e.g. the switched local supply net014 in ag0199–0202/ag0311).
- **Cross-coupled seed:** `ctrl(a)=drn(b)` and `ctrl(b)=drn(a)`, same source; the node may be a rail.

**Features and weights** (pre-registered, frozen on AG-dev before any evaluation):

| Feature | Weight |
|---|---|
| base: diff / cross-coupled | 2.0 / 2.5 |
| tail element on s (transistor drain/collector, or R/L/I to a rail) | +1.0 |
| gate drive homogeneity (both gates driven, or both undriven) | +0.5 |
| each gate driven by a diode-connected device | −1.5 |
| model / W / L / m / nf equal vs different (needs I1's parameter IR; topology-only until then) | +1.0 / −2.0 |
| derived pair: transistor / passive | +0.5 / +0.3 |
| agreement bonus β per pair of selected candidates with a consistent mirrored correspondence | +1.0 |
| bank threshold δ (margin) | 0.5 |

**Trees and maps (S5).** Each seed is propagated **in isolation**: a pair (x, y) is derived when every pin maps to an
identical or already-mirrored net and ≥ 1 pin is mirrored.

- R/C/L are matched in both orientations.
- Devices are iterated in canonical WL order.
- A derived pair that is itself a seed is recorded as evidence (`tree_reaches_seed`), not as a parent.
- Each candidate carries its net-mirror map entries.
- The optional **one-fresh-net extension** (one new correspondence between two unmapped non-rail nets per match)
  roughly doubles the accepted pairs (AnalogGenie 4559 → 8424, changes 1407/2917 circuits). It is **off** unless E1c
  shows a precision gain.

### 4.5 Joint selection and k-way nodes (S6)

There is one Boolean per seed and per derived pair:

```
maximize   Σ_k w_k x_k + β Σ_{(p,q) ∈ Agree} y_pq
s.t.       Σ_{k ∋ d} x_k ≤ 1                          ∀ device d                (one partner)
           x_child ≤ Σ_{s ∈ parents(child)} x_s                                 (a derived pair needs a selected seed)
           x_p + x_q ≤ 1      ∀ (p,q) ∈ Clash with node(p) = node(q)           (coaxial seeds: one consistent map)
           y_pq ≤ x_p, y_pq ≤ x_q
```

- *Agree*: pairs of candidates that share a mirrored correspondence {u, v} and are neither parent/child nor siblings.
- *Clash*: pairs that map one net to different images.
- Clashes across different common nodes are legal. The cross-axis penalty is γ = 0, because a positive γ dropped valid
  load pairs in the HIER test case.

How the k-way node cases are handled:

- **(a) Cross-coupled first.**
  - A cc seed (2.5 + tail) outweighs any diff seed (2.0 + tail) that could steal one of its devices.
  - The device-level constraint (not a per-node matching) lets a StrongARM keep its input pair (M2,M3) **and** its
    cc pair (M8,M9) on the same node (`latch`).
- **(b) Several disjoint pairs per node.**
  - Allowed: QUAD → one `multi_pair` pairing vin1 with vin2; DDA → (Q4,Q5) + (Q2,Q3).
  - All seeds on a node share one axis, with the tail on it.
- **(c) Agreement maximized jointly.** TRI picks (M1,M2) only through its agreement with (M5,M6); isolated support is
  1/1/1.
- **(d) Bank only for an unresolvable remainder.** A node with ≥ 3 candidate devices becomes a `bank` when an accepted
  seed has margin < δ **and** the alternative optimum changes the paired device set or the **side partition**. The
  side partition is the 2-colouring in which pair members are opposite and devices sharing a drain or gate net are on
  the same side.
  - If only the pairing inside an unchanged side partition changes (ag0007, ag0053, ag0074), the composite is kept
    with `uncertain_pairing=True`; its hard constraints are the sides and the axis.
- **Odd remainder.** Devices on the node that are neither in an accepted pair nor a tail are recorded as `extras` of
  the composite, e.g. M3 in TRI. They are placed on the axis with the tail (soft `W_SYM` term), so the drawing shows
  them as an extra branch rather than dropping them arbitrarily.

**Margins.** For each seed, the model is re-solved with its decision flipped (`AddAssumptions`); the margin is
(OPT − OPT_flipped)/scale. These are uncalibrated margin scores. Rejected candidates carry a reason, e.g. "shares M1
with diff (M1,M2)" or "no agreement: (M5,M6) maps o1 differently".

**Canonical tie-breaks.**

- One WL colouring function, `canon.wl_colours(c, roles, iters=4)`, is shared with I8's `place.canonical_order`. It
  works on the bipartite device–net graph. Node labels: kind, diode flag, rail side or role. Edge labels: pin role.
- The CP-SAT model is built in WL order and solved with one worker and a fixed seed.
- Remaining ties are between WL-equivalent candidates:
  - if the choice changes the drawing class (side partition or pairing), it becomes a bank or `uncertain_pairing`;
  - otherwise the results are identical up to automorphism.
- Instance names never break a tie in recognition. Measured: 3/2917 AnalogGenie circuits are identical only up to
  automorphic ties.

**Cost.** Tens to a few hundred Booleans; 4 ms median and 120 ms max per circuit on AnalogGenie.

### 4.6 Composite kinds

| Accepted seeds on a node | Kind | Hard constraints |
|---|---|---|
| 1 diff | `pair` | mirrored pair; tail on axis (soft) |
| 1 cc | `cc_pair` | mirrored pair |
| ≥ 2 diff | `multi_pair` (ag0007 quad, ag0134 DDA, ag0053) | all pairs on one axis |
| diff + cc | `latch` (StrongARM, ag0080) | both pairs on one axis |
| other | `composite:<kinds>` | one axis |
| ambiguous side partition | `bank` | none (equal pitch row, tail centred, soft) |

Every composite record has `node`, `kind`, `pairs`, `extras`, `tail`, `uncertain_pairing` and `margin`.

### 4.7 Outputs and invariants (`Structures`)

```python
@dataclass
class Candidate:
    id: str; kind: str; devices: tuple; node: str | None
    entries: list; weight: float; features: dict; parents: tuple
    status: str            # accepted | rejected | bank
    margin: float; confidence: float; reason: str

@dataclass
class Structures:                       # legacy fields hold ACCEPTED items only
    diff_pairs, mirrors, cascodes, cross_coupled, inverters, tails, sym_pairs, self_sym,
    ports_in, ports_out, ports_bias, ports_clk      # name classes, kept for legacy evaluation only (I8)
    candidates: list[Candidate]
    composites: list[dict]              # node, kind, pairs, extras, tail, uncertain_pairing, margin
    banks: list[dict]
    axis_groups: list[list[tuple]]      # accepted pairs united via Agree links and shared common nodes
    net_roles: dict[str, NetRole]
    roles: RoleMap
    version: str                        # 'r3' ('r2' in recognize_legacy)
    calibrated: bool = False
```

- **Tails** are deduplicated: transistor drains or collectors on the node of an accepted or bank seed.
- **Cascodes** require an intermediate net with exactly two channel terminals and a lower device that is not a tail.
  This removes the tail→pair false positives.
- **`self_sym`** holds the tails and extras of accepted composites.
- **Invariant.** One partner per device, asserted at the end of `recognize()`, in `agent.validate_intent` (later
  conflicting LLM pairs are dropped) and in `agent.intent_to_plan` (a rule pair is kept only if both its devices are
  unpaired by the LLM).
- **API for I5.** `confidence = logistic(margin)` with `Structures.calibrated=False`. I5 should consume
  `status=="accepted"` and not re-threshold (§11).

### 4.8 Control-net roles (S8)

An undriven net is one whose terminals are only gates or bases (capacitors ignored).

- **`signal_in`**: it gates a device of an accepted differential seed or a bank. This is checked first.
- **`bias`**: it gates ≥ 1 tail, mirror member, cascode upper or shared-gate accepted pair, and otherwise only
  rail-sourced devices. This is how an external pin such as `q7` or `VB` is told apart from an input without using
  its name.
  - Measured: of 1902 external pins in AnalogGenie that gate a tail/mirror/cascode, 1750 get `bias` and 152 get
    `control_in`.
  - 395 of the `bias` pins are not named as bias.
- **`control_in`**: everything else (switch gates, clocks, single-ended inputs). Structure gives no evidence either
  way. These seed the signal flow only when no `signal_in` exists.

`signal_out` (driven nets that no later stage consumes) is assigned in S10.

### 4.9 Functional hierarchy (`src/n2s/hierarchy.py`, new)

```python
@dataclass
class HNode:
    id: str                  # canonical: role + WL signature + part index (name-free)
    kind: str                # design | instance | stage | structure | device
    role: str                # bias | input | gain | output | other | testbench ; structure kind for 'structure'
    devices: list            # devices OWNED by this node (leaf membership)
    children: list
    ports: dict              # boundary net -> direction (in / out / bias / supply), bound per I2 on export
    margin: float
    evidence: dict
    path: tuple              # instance path for kind='instance'
    part: str                # '' or '1', '2', ... for split parts
    def walk(self): ...

@dataclass
class HRelation:             # overlay; never owns devices
    kind: str                # compensation | bias_distribution | feedback
    devices: tuple           # devices involved (owned elsewhere)
    blocks: tuple            # HNode ids
    nets: tuple

@dataclass
class SignalFlow:
    edges: list              # (src_block, dst_block, net)
    feedback: list           # back edges: dist[dst] <= dist[src]; .src_role / .dst_role

@dataclass
class Hierarchy:
    root: HNode
    relations: list[HRelation]
    signal_flow: SignalFlow
    def owner(self, dev) -> HNode: ...
    def leaves(self) -> list[HNode]: ...
    def boundary_nets(self, node) -> set: ...

def build_hierarchy(c, st, roles=None, kmax=16, tmin=2) -> Hierarchy
```

**Ownership invariant.** Each device is owned by exactly one node:

- a stage leaf (almost all devices);
- the `design` or `instance` level, for relation devices such as a Miller capacitor bridging two stages;
- or an `other` stage (testbench, unreached parts).

Relations and feedback never own devices. They reference owned devices and nets as an overlay. This removes the
review's inconsistency, where feedback was both a node and an edge.

**Construction.**

1. **Instance level.** When the input has `.subckt`, `flatten_circuit` sets `Device.path` and
   `Circuit.hierarchy[path] = {cell, portmap, params}`, and passes instance parameters (`m=` …) to I1's IR.
   `datasets.load_spice_top` keeps the hierarchy. Stages are built inside each instance.
2. **Stages.** Channel-connected components over non-rail, non-body nets, through MOS d/s, BJT c/e, R/L/sources and
   controlled-source outputs. Gate nets and capacitors are cut; accepted pairs are kept together.
3. **Bias generator.** Mark the stages reachable from `signal_in` gates, closed forward under "drives a net that gates
   a device of". Unreached stages that contain a diode reference or a current source and drive a gate net are bias
   stages. Bias stages that drive each other merge into one bias block.
4. **Atomic structures.** Structures **inside one stage** are `structure` children. A mirror spanning stages is a
   `bias_distribution` relation (e.g. (M10, M5, M7) in BIAS_AMP).
5. **Capacitors.**
   - A capacitor to a rail joins the stage of its other node.
   - A capacitor bridging stages is owned by the parent level and listed in a `compensation` relation.
6. **Block-size control (new).**
   - **Merge.** A stage with ≤ T_min = 2 non-capacitor devices merges, unless it is a complete accepted structure
     (pair, composite, mirror) or the only bias block. The target is chosen in this order:
     - a consumer (a block gated by a net it drives);
     - else a driver;
     - else a neighbour sharing a non-rail net; bias stages prefer bias neighbours.
     - Ties go to the most shared nets, then the same role, then the canonical WL signature.

     Repeated until no stage qualifies.
   - **Split.** A stage with > K_max = 16 non-capacitor devices is bisected on its **macro graph**:
     - accepted pairs, composites with their tails, mirrors and cascode stacks are contracted;
     - edge weight = shared non-rail nets;
     - the cut is a **canonical balanced min-cut**: a CP-SAT model with both sides ≤ K_max, minimizing cut weight,
       with ties broken by the WL-colour histogram of the sides;
     - repeated recursively. Parts keep the parent's role with `part="1"`, `"2"`, ….

     The prototype used Kernighan–Lin with WL-ordered insertion. It was order-dependent on one circuit (ag0113),
     hence the canonical min-cut.
   - K_max = 16 is pre-registered: leaf solves of ≤ 16 devices reach OPTIMAL in the probes. Sensitivity
     K ∈ {12, 16, 24} is tested in E1c/E3.
7. **Signal flow and roles.**
   - A→B if a net driven by A gates a device in B.
   - Distances come from a multi-source BFS from the input stages. An edge A→B is **feedback** iff dist[B] ≤ dist[A].
     The forward graph (dist strictly increasing) is acyclic by construction.
   - Roles:
     - `input`: gated by `signal_in`;
     - `output`: reached, no forward out-edges;
     - `gain`: reached, otherwise;
     - `other`: not reached and not bias (including cyclic parts with no input, e.g. ring oscillators).
   - Every role carries a margin.
8. **Boundary nets.** For a block, the nets with a terminal inside and a terminal outside, excluding rails and body
   nets. These are the I2-bound ports of its container and of a future hierarchical export.

**Measured block-size control** (`blocks_I6r.out`; non-capacitor devices per block):

| Set | Blocks before → after | Circuits with a block > 16 | Circuits with ≥ 3 two-device blocks | Circuits with a singleton | Largest block median / max |
|---|---|---|---|---|---|
| AG-dev (107) | 410 → 344 | 21 → 0 | 16 → 0 | 14 → 8 | 10 / 35 → 10 / 16 |
| AG-test (90) | 312 → 239 | 16 → 0 | 18 → 1 | 16 → 9 | 9 / 25 → 9 / 16 |
| ALIGN-main (33) | 168 → 104 | 2 → 1 (4 unsplittable macros > 16) | 4 → 0 | 15 → 14 | 5 / 140 → 5 / 21 |
| LTspice (54) | 187 → 152 | 0 → 0 | 4 → 2 | 28 → 25 | 3 / 9 → 3 / 10 |
| AnalogGenie L/XL (1016) | 5372 → 4378 | 295 → 0 | 316 → 0 | 153 → 117 | 14 / 35 → 12 / 16 |

Named cases:

- ag1072: gain stage of 22 devices (24 after absorbing two tiny output blocks) → 13 + 7 + 4.
- ag0469: [10, 7, 5, 2] → [10, 9, 5].
- ag1197: input stage 18 → 10 + 10.
- ag0348: [16, 16, 4].

Remaining singletons are mostly isolated testbench sources (LTspice) and loose devices with no non-rail neighbour.
They are drawn without a container. The renaming invariance of the refined partition is in §4.9.1.

#### 4.9.1 Renaming invariance of the hierarchy

`blocks_inv_I6r.out`, declared rails kept, all other nets and all devices renamed, device order shuffled:

| Level | AG-dev (107) | AG-test (90) | ALIGN-main (33) |
|---|---|---|---|
| Stage partition | 107 identical | 90 identical | 33 identical |
| After merge | 106 identical, 1 WL-identical | 90 identical | 32 identical, 1 WL-identical |
| After merge + split | 104 identical, 2 WL-identical, **1 different (ag0113, split)** | 90 identical | 30 identical, 3 WL-identical |

"WL-identical" means identical after mapping devices to WL colours, i.e. a tie between WL-equivalent devices. The one
order-dependent case motivates the canonical min-cut above. E7 re-measures it.

### 4.10 Placement (`src/n2s/place.py`)

#### 4.10.1 Feasibility lemma

**Model.** M(c, st, plan, B) is the round-2 `_place_single` model with these changes:

- an optional block partition B (a list of device sets covering all devices) adds block boxes with `AddNoOverlap2D`
  (H3);
- every soft term's slack has a domain that contains its maximal violation. This fixes plan rows/cols: `pr` in
  `[0, max(R, |target|) + R]` and `pc` in `[0, max(C, |target|) + C]`, instead of `[0, R]` and `[0, C+64]`.

**Hard constraints.**

- (H1) `AllDifferent(r·C + x)`.
- (H2) For each accepted pair (a, b) in axis group g: `r_a = r_b`, `x_a + x_b = A_g`, `x_a ≠ x_b`.
- (H3) Block boxes do not overlap; when blocks are on, axis groups are split per block (one axis variable per
  (group, block)), and cross-block coaxiality is soft.

**Lemma.** If the accepted pairs form a matching (one partner per device), every pair lies inside one block, and
C ≥ n, then M is feasible.

*Proof (constructive witness W).* All devices go on row 0. Blocks occupy consecutive column ranges
`[s_b, s_b + n_b − 1]`. Inside block b, its j-th pair goes to columns `(s_b + j, s_b + n_b − 1 − j)` and its unpaired
devices fill the middle.

- Every axis variable of block b is `2 s_b + n_b − 1`.
- `x_a ≠ x_b` holds because 2j < n_b − 1.
- AllDifferent holds because all columns are distinct.
- Block boxes are disjoint intervals of one row.
- Every soft term has a feasible slack by the domain condition. ∎

**Instance check** (`symfeas_I6r.out`): on all 27 round-2 conflict circuits and 20 clean ones, fixing every r/x to W
gives OPTIMAL (feasible). The round-2 structures are INFEASIBLE on all 27 conflict circuits.

**Paper (`method.tex` L36-41), corrected now:**

- round 2: "constraints were hard unless the island model was infeasible or timed out, in which case symmetry was
  dropped for that island (15% of AG-dev circuits)";
- round 3: "hard, feasible by construction".

#### 4.10.2 Solve protocol (no silent fallback)

1. Build M with hint W.
2. Solve with budget T (det-s). OPTIMAL or FEASIBLE → done.
3. UNKNOWN → retry once at 4T with the hint.
4. Still UNKNOWN → **return W**, with `status="CONSTRUCTIVE"` and `budget_exhausted=True`. Symmetry holds and
   verification is unaffected; the drawing is wide and is flagged in the result row.
5. INFEASIBLE → impossible under the lemma. Raise `PlacementBug` with the model statistics; never drop symmetry.

Evidence (`symfeas_I6r.out`, 47 circuits): at 0.005 det-s, 46/47 return UNKNOWN without the hint and 39/47 still
return UNKNOWN with W as a hint, so step 4 is required. At 10 det-s every accepted-only model is FEASIBLE (31) or
OPTIMAL (16).

`Placement` gains these fields, all copied into `sch.meta` and the result rows:

- `relaxed: list[dict]`;
- `budget_exhausted: bool`;
- `det_time: float`;
- `n_solves: int`;
- `status`, where `"CONSTRUCTIVE"` is possible.

#### 4.10.3 Relaxations (only for soft symmetry sources)

In the rule-only path `relaxed == []` always (lemma). Sources that may conflict:

- LLM/plan symmetry pairs (not used by agent_labels; validated to one partner, but plan relations can still conflict);
- the I5 `softsym` ablation;
- top-level coaxiality in `place_hier`.

These get enforcement literals b_g with `OnlyEnforceIf` and a two-phase solve:

- **Phase 1** maximizes Σ w_g·b_g under assumptions.
  - If phase 1 is OPTIMAL, the relaxed groups are `proven_necessary`, and
    `SufficientAssumptionsForInfeasibility` on the dropped literals gives a conflict core.
  - Otherwise they are `budget_limited`.
- **Phase 2** fixes the b_g and minimizes the layout cost.

Entries look like `{group, cause: 'proven_necessary' | 'budget_limited' | 'plan_conflict', core: [...]}`.

#### 4.10.4 Symmetry-preserving compaction

The round-2 compaction (L339-343) removes empty columns monotonically. A column inside the span of an axis group may
be removed only if its mirror column, with respect to every group whose span contains it, is also empty. Otherwise
the column is kept. `test_symmetry_survives_column_compaction` checks equal `col[a]+col[b]` per group on the final
`Placement`.

#### 4.10.5 Block-wise placement for containers

Containers need spatially contiguous blocks. On the round-2 placements they are not contiguous
(`contig_saved_I6r.out`):

| Run | Circuits with ≥ 2 containers | … whose stage boxes overlap | Overlapping / all box pairs |
|---|---|---|---|
| A3_dev ANCHOR | 61 | **56** | 175 / 269 |
| A3_dev Rules-BoN | 61 | 54 | 153 / 269 |
| A3_test ANCHOR | 62 | **60** | 184 / 271 |
| A3_test Rules-BoN | 62 | 58 | 148 / 271 |

So contiguity must come from placement. Two variants were built in `common_I6r.py`:

- **FC (flat + contiguity).** The round-2 model plus H3: block boxes with `AddNoOverlap2D`, axis groups split per
  block, and soft cross-block coaxiality. One model per circuit.
  - In the implementation, each box interval is one slot longer than its members' span. Adjacent containers then
    keep a routing gap in pixel space and never touch after realization.
  - The lemma still holds: the witness gets one empty column between blocks, so C ≥ n + #blocks.
  - Design-level devices (compensation capacitors, loose devices) are singleton boxes outside every container.
- **H (block-wise).** Each leaf block is solved alone with a det budget of `max(0.3, 0.05·n_b)`, with C = n_b and
  hint W_b. Blocks are composed side by side in role order (bias, input, gain, output, other; WL tie-break), local
  rows aligned. Orientations are chosen on the composed placement. This is the minimal `place_hier`: no top-level
  model yet.
  - In the probe, design-level devices were appended at the right end. The implementation inserts each relation
    device between the blocks it connects, i.e. a Miller capacitor between its two stages.

**Full `place_hier` (stretch).** A top-level CP-SAT over block macros (w_b × h_b from the leaf solve):

- NoOverlap2D;
- signal-flow order as soft precedence;
- the bias block in the left column or the top band (hard choice of 2);
- feedback blocks below the forward path (soft);
- equal axes for differential blocks (soft penalty, so NoOverlap2D and order constraints are never contradicted);
- inter-block HPWL with pin offsets taken from the leaf placement.

The stage graph is acyclic after the feedback overlay, so the precedence terms are consistent.

#### 4.10.6 Probe: flat vs contiguity vs block-wise at equal effort (design input, not a paper claim)

`hierprobe_I6r.out`: the L-tier circuits of `runs/T3_ids.txt`, accepted-only prototype structures, inferred rails,
realized with the round-2 pitch ladder, evaluated with round-2 `evaluate`. Server load 60–115 during the run, so
**det-s is the comparable effort measure and wall times are not.** Variants:

- **F**: flat, 10 det-s;
- **FC**: flat + contiguity, 10 det-s;
- **H**: block-wise, Σ max(0.3, 0.05·n_b) det-s;
- **Feq**: flat at H's total det-s (interleaved search overshoots its det limit, so Feq gets *more* effort than H).

Totals over the 10 L-tier circuits (26–39 devices, AG-dev):

| Variant | det-s (median) | wall (median, load 60–115) | Crossings Σ | Bends Σ | Area Σ (px²/dev) | First verified rung > 0 | Crossings vs F |
|---|---|---|---|---|---|---|---|
| F (flat, 10 det-s) | 10.37 | 37.6 s | 190 | 1006 | 296,890 | 0/10 | – |
| FC (flat + contiguity, 10 det-s) | 10.49 | 41.8 s | **131 (−31%)** | 800 | 397,151 (+34%) | 3/10 | better 10, worse 0 |
| H (block-wise) | **4.36** | **9.0 s** | **152 (−20%)** | 834 | 403,446 (+36%) | 0/10 | better 8, worse 1, same 1 |
| Feq (flat at H's effort; overshoots to ≈ 9 det-s) | 9.00 | 29.2 s | 213 (+12%) | 1004 | 295,851 | 0/10 | better 1, worse 6, same 3 |

All 40 drawings verify (`exact_strict`).

Per-circuit crossings:

| Variant | ag0920 | ag1350 | ag0348 | ag1072 | ag0469 | ag0800 | ag1197 | ag1027 | ag0311 | ag0593 |
|---|---|---|---|---|---|---|---|---|---|---|
| F | 12 | 9 | 26 | 44 | 5 | 12 | 43 | 13 | 9 | 17 |
| FC | 6 | 6 | 21 | 24 | 2 | 10 | 33 | 10 | 6 | 13 |
| H | 8 | 13 | 16 | 39 | 2 | 10 | 34 | 7 | 9 | 14 |

In every flat placement F, the refined stage boxes overlap (1–14 overlapping pairs per circuit), consistent with
`contig_saved_I6r.out`.

**Reading for the design** (10 dev-set circuits, one seed, heavy load, so a design input only):

- Making stages contiguous did **not** cost crossings in this sample; it reduced them (FC 10/10, H 8/10). It costs
  about 35% more area.
- The block-wise variant reaches this with about 42% of the flat model's deterministic effort (4.36 vs 10.37 det-s).
- The flat model at reduced effort (Feq) is worse than F on 6/10 circuits. This matches `place_probe_I6.out`: cheaper
  flat solves cost crossings, while decomposition does not, here.
- None of this is a paper claim. E4(d) re-measures it on an idle machine with ≥ 3 seeds, on AG-dev for the decision
  and on the locked set for the claim, with area and label symbols as co-primary outcomes.

**MVP choice (decision D5).**

- Recommended: **H (block-wise) as the container placement**. It is the cheapest way to obtain contiguous blocks, and
  it is the first half of `place_hier`.
- FC stays in the code as an E4(d) arm and as the fallback for circuits whose blocks are too small to benefit.
- The choice is confirmed or reversed on AG-dev before the freeze, using E4(d)'s protocol at reduced size (≥ 30
  circuits, 3 seeds, det-s as the effort measure). The locked set is never used for it.

#### 4.10.7 Rule L1, the placement cache, and pool shapes (declared method change)

**Rule L1.** Label nets affect routing only.

- `island_split`'s label cut and its name-based auto-bridges are removed.
- Disconnected components (after rails) become top-level siblings, ordered by signal flow, with WL tie-breaks.
- `place()` ignores `plan["label_nets"]`.

This is a **method change** for ANCHOR and for every rule-based configuration. In round 2, labels changed the
partition in 55% of circuits (I3), and auto-bridges gave every method name-based labels. It is declared in
`method.tex` and measured in E4(f1).

**Compatibility with I3.** `island_split(c, S)` remains as a shim returning (components, ∅), independent of S.
I3's `CandidateEvaluator` key `(partition, seed)` therefore stays exact, and its B1 test still holds. Its B2 premise
("labels change the partition") becomes false by design.

**Placement cache.** `PlacementCache` is keyed by
`(structures hash, RoleMap.key, plan hash without label_nets, partition hash, seed, budget)`. Every pool (agent
`run_agent`, `run_bench` rules_bon/bonl, I3's evaluator) realizes each (seed, label set) from the cached placement.
There is no cross-circuit cache, so held-out runtimes do not depend on corpus order. `cache.n_solves` goes into the
result rows.

**What reuse saves with today's pools** (exact under L1):

| Pool | Candidates (seed: labels) | CP-SAT solves round 2 | With L1 + cache |
|---|---|---|---|
| ANCHOR agent_labels (`agent.py` L301-307) | 0:L, 1:L, 2:L, 0:∅ | 4 | **3** |
| Rules-BoN (`run_bench.py` L117-118) | 0:∅, 1:∅, 2:∅, 3:∅ | 4 | 4 |
| Rules-BoN+L | 0:∅, 1:∅, 2:H, 3:H | 4 | 4 |

So reuse alone cuts ANCHOR's placement time by 25% and Rules-BoN's by nothing. Larger savings need a different pool
shape (e.g. 2 seeds × {L, ∅}), which changes the search space. That shape is I3/I4's decision (D4), registered before
the locked set runs.

Candidates that share a seed differ only in labels and routing, and are selected by `agent.score` (L181-188,
including the fixed 0.3 per label). That is exactly I4's selection-score critique: I6 does not change the score.

**Label policy derived from the hierarchy.**

- `labels.hier_boundary(c, H, roles, k=3)`: nets with role bias or control_in whose terminals span ≥ 2 leaf blocks and
  have fan-out ≥ k. Name-free.
- Registered as an I3 selector (`HierBoundary`, zero LLM) and in I8's pre-registration before T_pub.
- It is **not** an engine default. Removing round-2 auto-bridges is part of L1, and whether an engine-default label
  rule is needed is decided on AG-dev only (E4(f1)) before the freeze.

### 4.11 Agent and benchmark integration

- **Legacy hint freeze.** `src/n2s/recognize_legacy.py` is a verbatim copy of the round-2 recognizer. It feeds
  `agent._hints`, `planner_messages` and `critic_messages`, so prompts stay byte-identical and cached LLM intents
  replay (`test_legacy_hint_text_frozen`, I3's `test_C1`). Stated limitation: the LLM sees round-2 hints, false pairs
  included.
- **`validate_intent` / `intent_to_plan`** enforce one partner. LLM rails become declared rails only in the
  `agent_roles` ablation.
- **Result rows** gain:
  - `roles_mode`, `rail_decl_sources`;
  - `sym_relaxed`, `budget_exhausted`, `place_det`, `n_solves`;
  - `n_blocks`, `containers`, `hports`, `quotient_ok`, `transit_crossings`;
  - `banks`, `uncertain_pairing`, `ambiguous_rails`.
- **Safe-mode ladder** (`_realize_intent` L215-227): unchanged. With containers, a pitch rung spreads members inside
  containers and the container gaps together.

### 4.12 Routing and verification at scale

**Measured** (saved round-2 ANCHOR drawings; load ≈ 60–100).

`scale_eval_I6r.out`:

| Design | Devices | Segments | `read_drawio` | `extract` | `readability` |
|---|---|---|---|---|---|
| al_test_vga | 156 | 932 | 0.38 s | 4.68 s | 9.18 s |
| al_powertrain_binary | 63 | 295 | 0.26 s | 1.11 s | 0.83 s |
| XL AnalogGenie (46–72 devices) | – | ≈ 400 | – | 1.2–1.4 s | 1.3–1.4 s |

`prof_eval_I6r.out`:

- al_powertrain_binary: every VF2 call ≤ 0.08 s.
- al_test_vga (graph of 299 nodes and 598 edges): `equivalent(strict)` VF2 **873.95 s**, `equivalent(nobulk)`
  178.94 s, `readability` 3.24 s (load ≈ 60). The third VF2 search (`iso_net_mapping`, graph.py L187) was still
  running when the probe was stopped; the faulthandler traceback is in the file.

With 3 VF2 calls per `evaluate` and one per ladder rung, this accounts for the 433 s (evaluate) and 208 s (8 ladder
checks) of `prof_align_I6.out`. VF2 time varies strongly with node order. A spatial index alone would save about 14 s
of them.

`wliso_I6r.out`: the same isomorphism with WL-colour node matching (4 WL iterations over node label and edge roles,
then VF2 constrained to equal colours) returns the same verdict (True) in:

| Design | Devices | WL-pruned VF2 |
|---|---|---|
| al_test_vga | 156 | **1.85 s** |
| al_powertrain_binary | 63 | 0.05 s |
| al_unity_gain_buffers | 50 | 0.12 s |
| ag2698 | 69 | 0.15 s |
| ag1160 | 48 | 0.09 s |
| ag2702 | 72 | 0.16 s |

**MVP (item 7).**

1. **Isomorphism.**
   - Compute WL colours on both graphs; reject on unequal colour multisets.
   - Run VF2 with `node_match` on WL colour; refine on failure.
   - Compute **one** mapping per evaluation and share it between `equivalent` and `iso_net_mapping`.
   - When I1/I2's name-bound verifier lands, it anchors devices by instance name and ports by binding, and
     replaces the anonymous search for verified rows.
   - Acceptance: identical verdicts on all saved round-2 drawings; al_test_vga verification below 10 s.
2. **Spatial hash** for `extract` (pin/segment and end/segment loops, L89-110; member scans, L170) and
   `metrics.readability` (segment pairs), plus union-find member lists. Acceptance: bit-identical metrics on A3_dev,
   A3_test and A3_align.

**Not in the MVP: hierarchical routing.** Intra-block nets would be routed inside the block box plus a margin, and
inter-block nets afterwards through container gaps, with RRR restricted to inter-block nets. Without it, routing
dominates above about 60 devices (63 devices: 114 s; 156 devices: 337 s). So every scalability claim is limited to
≤ 45 devices, and the paper says so.

### 4.13 draw.io containers, boundary ports, and two-level verification (`src/n2s/drawio.py`, `realize.py`)

**Emit (MVP).**

- **One container per stage leaf** with ≥ 3 devices, as an
  `<object id="blk_k" label="input stage" n2s="container" n2s_block="<HNode.id>" n2s_role="input" n2s_path="X1">`
  wrapper around `<mxCell style="swimlane;container=1;collapsible=0;startSize=20;..." vertex="1" parent="1">`.
  - Expanded, collapse disabled (`collapsible=0`).
  - Titles carry only the role word: no device names, no numbers (E5 leakage control).
  - An "annotated" variant (role + structure names) exists only for the E5 annotation factor.
- **Members**: devices, their local rail symbols and their labels get `parent="blk_k"` and parent-relative geometry.
  Edges with both ends inside a container are parented to it, with relative points.
- **Boundary port cells.**
  - After routing, every wire of a boundary net is cut where it crosses its container's border, and an
    `n2s=hport` vertex (6×6) is inserted there, as a child of the container, with value = net name.
  - The inner part becomes an edge parented to the container; the outer part stays at the root. Inter-block wires
    therefore start and end on hports.
  - A boundary net drawn with labels inside the block is bound by the label name instead.
- **Router obstacles.** Container interiors of non-member blocks cost extra for a net; with block-wise placement,
  inter-block nets use the gaps. Residual transits are counted (`transit_crossings`) and fail the level-2 check.
- **Relations** (compensation, bias distribution, feedback) are ordinary wires or labels at the root, with an
  `n2s_relation` attribute.

**Read (MVP).**

- `<object>` / `<UserObject>` wrappers are unwrapped: id and label come from the wrapper.
- Absolute geometry is resolved through the parent chain, for vertices and for edge `sourcePoint`/`targetPoint`/
  `Array` points (relative to the edge's parent).
- Containers (`container=1`, `swimlane`, `n2s=container`) are not symbols. An edge whose source or target is a
  container raises `ValueError`.
- **Net labels are cells with `n2s=netlabel`.** ANCHOR's draw.io shape library provides that shape for designers.
  Any other text cell is an **annotation**: it goes to `sch.meta["annotations"]` and never affects connectivity. An
  annotation whose text equals a net name and touches a wire is listed in `sch.meta["ambiguous_annotations"]`.
- hports are junction points for extraction, plus a name binding.
- `collapsed="1"` is recorded in `sch.meta["collapsed"]`.
- Parsing uses `defusedxml.ElementTree`.

**Two-level verification.**

- **Level 1 (flat).** The I1/I2 verifier on the full model: devices, parameters, port bindings and connectivity. It is
  independent of the view state. Collapsed or not, every cell is in the file.
- **Level 2 (quotient), `quotient_check(sch, c, H)`.**
  - Q(c, H): contract each leaf block into a super-node whose pins are its boundary nets.
  - Q(sch): from the drawing, one super-node per container, with its hports as name-bound pins, plus the root-level
    wires, design-level devices and rails.
  - The check passes iff:
    - Q(sch) ≅ Q(c, H) with fixed bindings (hport name ↔ net);
    - there is no unported crossing (a wire crossing a container border without an hport) and no transit;
    - the device-to-container membership equals the hierarchy's ownership.
  - This is exactly what a collapsed view must show. Swapped hport names fail level 2 even though level 1 passes
    (`test_boundary_ports_bind_every_crossing_net`).
- **`view_check(sch, c)`.** It reports collapsed containers and passes only if no container is collapsed, or if the
  collapsed view is the generated block page. A designer-collapsed container hides its children, hports included, so
  the view fails (`test_collapsed_container_is_a_view_with_ports`). File-level (level 1) and view-level results are
  reported separately.

**Collapsed view (stretch).** A generated **block page**, a second diagram in the same file:

- one box per block with its hports as pins;
- inter-block wires;
- `link="data:page/id,<detail page>"` on each box;
- verified by level 2.

This is the EDA convention (sheet symbol ↔ sheet). It avoids draw.io's collapse semantics, which reroute edges to the
box border.

**Consistency.** Containers are disjoint or nested, and each device centre lies in exactly its owner's container
(`test_containers_are_disjoint_and_hold_only_their_members`).

**Export (with I7).** Genuine `.subckt` instances map to hierarchical sheets or instances. Inferred stages are exported
as groups or annotations, never as new cells, so instance names and LVS back-annotation stay intact.

### 4.14 Evaluation coupling (`metrics.py`, `pipeline.py`, with I8)

- `evaluate(c, sch, ref=..., roles=...)`. The reference structures and the evaluation role map come from I8's gold
  where available.
- On the ALIGN set they come from ALIGN-public's designer constraint files (`SymmetricBlocks`, `SymmetricNets`) and
  from ALIGN's own annotator, once mirrored (D7).
- Elsewhere, convention metrics are labelled **self-consistency (generator's r3 structures)** and appear only in a
  separate table that is never used to rank methods.
- `conv_symmetry` counts accepted pairs only. Banks have their own row-pitch convention.
- `Placement.relaxed`, `budget_exhausted`, banks, `uncertain_pairing`, ambiguous rails, `quotient_ok` and
  `transit_crossings` are first-class reported quantities.

### 4.15 File-by-file changes and interfaces

| File | Change | Interfaces |
|---|---|---|
| `src/n2s/roles.py` (new) | `NetRole`, `RoleMap`, `RailDecl`; R0/R1/R2(gated)/R3; ambiguity; S8 control roles | `declare`, `infer_roles`, `control_roles` |
| `src/n2s/canon.py` (new, shared with I8) | WL colours on the typed bipartite graph | `wl_colours(c, roles, iters=4)`; I8's `place.canonical_order` uses it |
| `src/n2s/recognize.py` | S3–S7 from the prototype; accepted-only legacy fields; composites with extras; WL order; margins | `recognize(c, roles=None, mode="declared", extend=False)`; `Candidate`; extended `Structures` |
| `src/n2s/recognize_legacy.py` (new) | verbatim round-2 recognizer for prompt hints | `recognize(c)` |
| `src/n2s/hierarchy.py` (new) | S9–S10, ownership, overlay, block-size control | `HNode`, `HRelation`, `SignalFlow`, `Hierarchy`, `build_hierarchy` |
| `src/n2s/netlist.py` | `Device.path`, `Circuit.hierarchy`, instance params in `flatten_circuit`; `rail_context` becomes a shim | – |
| `src/n2s/datasets.py` | `load_spice_top` keeps the hierarchy; `analoggenie` reports dropped subckt netlists (I7 audit) | – |
| `src/n2s/place.py` | `roles` argument; lemma-safe slack domains; hint W; constructive return; fallback L333-335 deleted; symmetry-preserving compaction; axis groups from `Structures`; block boxes (FC) and block-wise H; L1 (`island_split` shim); `PlacementCache`; (stretch) `place_hier`, two-phase relaxations | `place(c, st, plan=None, *, roles, blocks=None, mode="H", cache=None, ...) -> Placement`; `Placement.relaxed/budget_exhausted/det_time/n_solves` |
| `src/n2s/agent.py` | `_hints` from the legacy recognizer; one partner in `validate_intent`/`intent_to_plan`; pools through the cache; `roles` passed explicitly; new result-row fields | – |
| `src/n2s/realize.py` | container boxes (header reservation, gaps); hport insertion and edge split; router cost for foreign containers; inferred supply domains as named rail symbols; body nets as named nets | `realize(..., hierarchy=None, roles=None)` |
| `src/n2s/route.py` | per-net region costs (foreign container interiors) | `route_all(..., region_cost=None)` |
| `src/n2s/drawio.py` | emit containers/hports/relations; reader: object unwrap, parent chain (vertices + edge points), container-edge rejection, annotation policy, hport junctions, defusedxml; `quotient_check`, `view_check` | `quotient_check(sch, c, h) -> dict`; `view_check(sch, c) -> dict` |
| `src/n2s/graph.py` | WL-pruned isomorphism; shared mapping | `isomorphism(a, b, mode) -> mapping or None` |
| `src/n2s/extract.py`, `src/n2s/metrics.py` | grid spatial hash; union-find members; accepted-only `conv_symmetry`; visible-view metrics | – |
| `src/n2s/pipeline.py` | `generate` builds the hierarchy; `evaluate(c, sch, ref=None, roles=None)` | – |
| `src/n2s/labels.py` (I3's module) | `hier_boundary` selector | `hier_boundary(c, H, roles, k=3)` |
| `scripts/run_bench.py` | pools through the cache; new row fields | – |
| `scripts/analyze_v2.py` | E0 invariants, relaxations, banks, block stats, quotient results | – |
| `paper/sections/method.tex` | L21-27 recognition; L36-41 symmetry semantics (round-2 qualification now; round-3 "feasible by construction"); L29-48 no islands and L1 declared; worker count (4, not 2) | – |
| `paper/sections/results.tex`, `experiments.tex` | the round-2 symmetry ablation (results.tex L139-141) is qualified ("on arm includes 15% fallback circuits") until re-run | – |
| `tests/round3/test_I6_*.py` | three contract files | – |

---

## 5. Minimum viable version (freeze 2026-10-28; abstract 11-11; paper 11-18)

**Tier 1, core (must ship, ≈ 6.0 developer days).** Most algorithms exist in the prototype (`proto_I6.py`, oracle
26/26) and in `common_I6r.py`.

| # | Item | Days |
|---|---|---|
| 1 | `roles.py` (RoleMap, modes, R0/R1/R3, R2 gated, ambiguity, control roles); `roles` threaded through recognize/place/realize/evaluate; `rail_context` shim | 1.25 |
| 2 | `recognize.py` port (candidates, joint selection, margins, composites with extras, banks, tails, cascodes, WL order via `canon.py`); `recognize_legacy.py` + golden test | 1.5 |
| 3 | `place.py`: slack domains, hint W, constructive return, fallback deleted, symmetry-preserving compaction, `Placement` fields, axis groups, L1 + `island_split` shim, `PlacementCache` | 1.0 |
| 4 | `hierarchy.py` (stages, bias merge, ownership, overlay, signal flow, merge/split with canonical min-cut) + `flatten_circuit` path/params | 1.0 |
| 5 | `drawio.py` reader hardening: object unwrap, parent chain incl. edge points, container-edge rejection, annotation policy, defusedxml | 0.5 |
| 6 | Tests: three I6 files green; regression on saved artifacts (every saved drawing still verifies) | 0.75 |

**Tier 2, containers and verification speed (≈ 2.75 days; ships if done by 10-28, otherwise the paper shows the
hierarchy as metadata only).**

| # | Item | Days |
|---|---|---|
| 7 | Block-wise placement (variant chosen by D5) + realize container boxes, gaps and headers | 1.0 |
| 8 | hports, edge split, router region cost, `quotient_check`, `view_check` | 1.0 |
| 9 | WL-pruned shared isomorphism + spatial hash, with verdict/metric identity on saved drawings | 0.75 |

**Fallback scope if the schedule slips:** Tier 1 only. The paper claims conflict-free recognition, feasible-by-
construction symmetry with no silent relaxation, explicit roles, and the hierarchy as an analysis output (not drawn).

**Stretch (after the freeze, each gated):**

- full `place_hier` with a top-level model (2 d; claimed only if E4(d) holds at equal effort);
- generated block page / collapsed view (1.5 d);
- margin calibration on gold (0.5 d after E1);
- hierarchical routing (3 d);
- one-fresh-net extension (0.5 d, decided by E1c);
- LLM rename/merge (1 d);
- ELK + same-hierarchy baseline (1.5 d).

**Scale statement without the stretch:** "evaluated and claimed up to 45 devices; above about 60 devices routing
dominates and the hierarchy does not reduce it; verification is sped up by WL-pruned matching". Runtime gains are
credited to placement reuse (25% of ANCHOR's placement) and to block-wise leaf solves, and only if E2/E3 measure them.

---

## 6. Baseline fairness under the new rules

1. **One engine for every structure-using method.** Rules, Rules-BoN, Rules-BoN+L, ANCHOR and every I3 control share:
   - the r3 recognizer and the same RoleMap mode;
   - L1 and the placement cache;
   - the same block-wise placement and containers (or containers off for all);
   - the same safe-mode ladder.

   Nobody keeps the round-2 fallback, the islands or the auto-bridges.
2. **Pool shapes** are fixed per configuration together with I3/I4 (D4). Runtime tables report solves and det-s next
   to wall time, so a method is never credited with savings caused only by its pool shape.
3. **External baselines** (Weave, ELK, LLM-direct) are unchanged as generators.
   - They are scored against the **same independent references**: gold, or ALIGN constraints/annotator.
   - Where no reference exists, they appear only in the self-consistency table, never against ANCHOR's recognizer.
   - Where useful, their drawings are also checked by the same level-1 verifier.
4. **Hierarchy-matched baseline (stretch, recommended).** ELK + the same `build_hierarchy` stages as compound nodes. It
   isolates the hierarchy from ANCHOR's placer and router. Without it, no readability gain is attributed to the
   hierarchy.
5. **Same role map for evaluation.** Every method is scored under the evaluation map: gold if available, else
   name-based. Differences between the generation and evaluation maps are reported.
6. **All round-2 numbers move.** References, partitions, pool cost and labels all change. Everything is re-run on
   frozen code, together with I1/I2/I8, and old and new numbers never share a table. LLM outputs are replayed through
   the frozen legacy hints, so no live calls are needed.
7. **Equal-effort comparisons.** Flat vs block-wise vs `place_hier`, and solver modes, are compared at equal det-s on
   an idle machine, with the cache off, using quality-at-equal-effort curves.

---

## 7. Experiments (frozen code; pre-registered with I8; seeds and sets fixed)

**E0. Motivation and invariants** (no LLM; reported as motivation and invariant checks, not as results).

- (a) **Round-2 prevalence** (motivation): conflict circuits, silent fallbacks, mirrored-pair share in fallback
  circuits, on AG-dev, AG-test, ALIGN, LTspice and AnalogGenie (§1.3).
- (b) **New-code invariants**, expected 0 by construction:
  - one-partner violations;
  - `relaxed` in the rule-only path; INFEASIBLE placements;
  - unported crossings and transits, container overlaps and ownership violations;
  - `budget_exhausted` (count, expected ≈ 0 at 10 det-s).
- (c) Descriptive counts: banks, composites, `uncertain_pairing`, ambiguous rails, body nets, block-size histogram.

**E1. Recognition, roles and hierarchy against designer gold.**

- **E1a, gold set.** 40 circuits from I8's new-source set plus the ALIGN core, stratified by class:
  - fully differential/CMFB, folded cascode, SC, comparator/latch, LDO/power, bandgap, other.
  - One designer annotates structures, net roles, stage partition and roles. 20 circuits are double-annotated for
    Cohen's κ. Annotators are blind to all tool output. About 25 designer-hours.
- **E1b, targeted rail audit.** 50 inferred non-declared rails sampled stratified by category (source-carrying, R1
  "other", body), labelled supply/ground/other by a designer. Precision with Wilson 95% CI. About 1 hour.
- **Metrics:**
  - P/R/F1 per structure kind (pair, cc, multi_pair, latch, bank, mirror, cascode);
  - net-role accuracy (rails, body, bias, signal_in);
  - stage-partition ARI and stage-role accuracy per class;
  - AUROC of the margin score for correct vs incorrect decisions (no ECE claim).
- **Baselines:**
  - the round-2 recognizer;
  - ALIGN's annotator on the ALIGN subset (D7);
  - the ablations "pairwise without exclusion", "isolated scores (β = 0)", "names-only rails".
- **E1c, per-rule sensitivity.** Toggle R0, R1, R3, mirror exclusion, off-device exclusion, β, δ ± 50%, the
  one-fresh-net extension, T_min ∈ {1, 2, 3}, K_max ∈ {12, 16, 24}. Report ΔF1 and ΔARI with paired bootstrap CIs.
- **Statistics:** per-circuit paired bootstrap 95% CIs; McNemar on per-structure correctness; Holm correction across
  kinds.

**E2. Isolated runtime and scaling.**

- Conditions: idle machine (load < 2 reported), one job at a time, core count reported.
- Tiers: S, M, L, XL, ALIGN up to 156 devices; the 978-device case attempted with a 30-minute cap.
- Arms:
  - round-2 flat;
  - MVP (cache + L1 + block-wise containers);
  - MVP + `place_hier` (if built);
  - each with 1 and 4 candidates.
- Breakdown:
  - CP-SAT wall time and det-s;
  - routing (initial / RRR);
  - ladder rungs;
  - verification (VF2 vs WL-pruned);
  - evaluation;
  - LLM latency.
- Pre-registered targets:
  - ANCHOR L-tier placement det-s per circuit ≤ 0.75× round 2 from reuse alone, and ≤ 0.5× with block-wise placement
    (probe: 0.42× per solve);
  - al_test_vga verification below 10 s (probe: 1.85 s for the WL-pruned check);
  - no target on total L-tier wall time.
- Report:
  - time vs devices on log–log axes;
  - **time to first verified schematic**;
  - the quality–time Pareto front against Weave and ELK.

**E3. Quality non-inferiority (paired, per circuit).**

- Comparison: round-2 flat vs MVP, on AG-test and the I8 locked set.
- Outcomes:
  - verified rate under the I1/I2 level-1 verifier (must stay 100%), plus `quotient_ok` (100%);
  - crossings and label symbols (I4), both directions;
  - bends, area, transit crossings;
  - conventions against gold, on the gold subset only.
- Test: paired per-circuit differences with bootstrap 95% CIs of the mean, Wilcoxon signed-rank (with the share of
  zero differences reported), Holm correction across outcomes. Non-inferiority (TOST on the mean difference, not on
  the pseudo-median; cf. I3_design.md §4, root cause 6) with margins of +0.5 mean crossings and +0.5 label symbols per circuit. The conflict
  subset is reported separately.

**E4. Controlled one-factor ablations** (critique item 5; I5's protocol). Everything else is the MVP.

- (a) rails: topological + declared vs names only;
- (b) selection: joint vs pairwise-without-exclusion (round 2 with fallback) vs isolated scores;
- (c) placement under conflicts: accepted-only + feasibility lemma vs round-2 whole-island fallback (conflict
  circuits);
- (d) flat (F) vs flat+contiguity (FC) vs block-wise (H) vs `place_hier`, at **equal det-s**, idle machine, cache off;
  quality-at-equal-effort curves at 1, 2.5, 5 and 10 det-s;
- (e) partition: round-2 islands vs CCC-only vs role-aware stages with block-size control (E1 ARI and readability);
- (f1) **L1 vs round-2 label-cut islands** at the same pool: crossings, label symbols, selected-source distribution,
  score;
- (f2) placement reuse: solves, det-s, wall;
- (g) ELK vs ELK + stage hierarchy (if built).

Statistics as in E3; each runtime effect is credited only to the factor that produces it.

**E5. Comprehension** (with I4; the instrument and task ground truth belong to I4/I8).

- Tasks:
  - locate the bias, input and output stage;
  - trace the feedback path;
  - check a differential pair;
  - find an injected wiring error.
- Measures: time and accuracy.
- **2×2 within-subject design:** layout {block-wise containers, flat} × annotation {role titles, none}. In the flat ×
  titles cell, the same role words are placed as text near the stage's devices, so the annotation effect is separated
  from the layout effect. Counterbalanced.
- Analysis: mixed-effects model with participant and circuit as random effects.
- Titles never contain structure names or numbers.

**E6. Round-trip robustness (fault injection on emitted files).**

| Edit | Expected result |
|---|---|
| move a container; re-parent a device; nest containers | level 1 passes; visible metrics consistent |
| add a custom property to a device (`<object>` wrapper) | level 1 passes; id and label kept |
| add free text, including a net name touching a wire | level 1 passes; reported as an (ambiguous) annotation |
| attach an edge to a container | rejected (`ValueError`) |
| collapse a container in draw.io | level 1 passes; `view_check` fails (ports hidden); block page passes level 2 (stretch) |
| swap two hport names; delete an hport; route a wire across a border | level 2 fails |
| swap two containers' contents; break a boundary net | level 1 and level 2 fail |

**E7. Renaming invariance.**

- **Name-free mode:** rename all nets except node 0 and all devices, shuffle the device order. Structures, roles and
  hierarchy must be identical up to automorphism. Prototype: AnalogGenie 2914 identical + 3 identical up to
  automorphic ties. Hierarchy after block-size control: 1 order-dependent split, to be eliminated by the canonical
  min-cut.
- **Declared mode:** the same with declared rails kept.
- **Accuracy cost of name-free mode** on named designs: rail recall and E3 deltas (quantifies D1).

---

## 8. Claims after the fix

**The paper may claim** (conditional on E0–E4 and E7 as stated):

1. **Conflict-free recognition with recorded alternatives.** Building blocks, including multi-pair, latch and bank
   composites, are selected jointly. No device has more than one symmetry partner. Every rejected alternative carries
   a reason.
   - Round 2 lost all hard symmetry in the affected island on 15% of AG-dev circuits; for AnalogGenie L tier, the
     34% is predicted from recognizer statistics and validated on a 19/19 sample.
2. **Feasible-by-construction symmetry.** Under the one-partner invariant the hard symmetric placement model is
   feasible (lemma, instance-checked on all conflict circuits). Symmetry is never dropped silently; budget exhaustion
   returns a symmetric constructive placement and is reported.
3. **Explicit topological roles.**
   - Supply-input rails (VIN1 family) and body nets are inferred from topology, with measured precision (E1b).
   - External bias pins get structure-derived roles.
   - In name-free mode, recognition and hierarchy are invariant to renaming, up to automorphic ties (E7 numbers).
     Declared mode uses names only through the declared rail set.
4. **A verifiable functional hierarchy.**
   - Bias / input / gain / output stages with one owner per device, a compensation, bias-distribution and feedback
     overlay, and size-controlled blocks.
   - Emitted as expanded containers with boundary ports.
   - Verified flat (level 1) and at block level (level 2) after round trips (E6).
   - Stage-role accuracy against designer gold is X, reported per class (E1).
5. **Runtime, as measured only.**
   - Placement reuse cuts ANCHOR's CP-SAT solves from 4 to 3 per circuit.
   - WL-pruned matching cuts the equivalence check at 156 devices from minutes (874 s in the probe) to seconds (E2).
   - Block-wise placement reduces solver effort, with its quality effect, only if E4(d) shows it at equal effort on
     the locked set.
   - The scale range is the one actually drawn.

**The paper must not claim:**

- that the hierarchy or containers improve comprehension, before E5 (and then only the layout effect the 2×2 design
  isolates);
- role or structure correctness beyond the gold subset and the measured classes; calibrated confidence before E1
  (AUROC only);
- that hierarchy solved scaling;
- runtime parity with Weave/ELK;
- any result at more than 45 devices without hierarchical routing and E2;
- anything about the 978-device design unless measured;
- novelty in building-block recognition, symmetry detection or hierarchical constraint extraction as such. Prior work:
  - Hsu & Lin 2022 (recognition-driven schematic generation);
  - Massier/Graeb sizing rules;
  - GANA, ALIGN/Kunal et al.;
  - Eick et al. TCAD 2011;
  - S3DET, MAGICAL;
- that `.subckt`-driven hierarchy has measured accuracy (it is a capability; about 43 hierarchical inputs);
- that the round-2 symmetry ablation (results.tex L139-141) measured "symmetry on vs off", unless re-run.

---

## 9. Risks

| Risk | Impact | Mitigation |
|---|---|---|
| Stage roles are brittle for folded cascodes, fully differential/CMFB, SC, dynamic comparators, power stages | wrong containers or titles | `other` role; per-class E1; roles never change connectivity; titles are a role word only |
| Inferred rails wrong (R1 "other" nets, 'bias'-class source-carrying nets like ag0057 VB1) | wrong pairs and drawing | ambiguity records; E1b audit; declared rails override; R4/R2 removed; name-free mode reported |
| Block-wise placement adds inter-block crossings or area (probe: crossings −20% but area +36% on 10 dev circuits; one circuit worse, ag1350 9 → 13) | readability regression; larger drawings | E3/E4(d) with area and label symbols as co-primary outcomes; relation devices inserted between their blocks; FC as the alternative; containers can be switched off per run (D5) |
| hport insertion and router obstacles fail on dense designs | ladder rungs, labels | the ladder spreads gaps; label fallback binds boundary nets by name; `transit_crossings` reported |
| Weights, δ, T_min, K_max look like knobs | reviewer attack | pre-registered values; E1c sensitivity; frozen before the locked set |
| The canonical min-cut is slower for big stages (al_test_vga 140-device stage) | analysis time | CP-SAT on ≤ 60 macros with a 1 s cap; KL fallback flagged in E7 |
| L1 changes ANCHOR vs Rules-BoN (labels no longer shape placement) | I3's headline moves | declared method change; E4(f1) on AG-dev before the freeze; one rule for every method |
| VF2 pruning changes verdicts | false passes | WL colours are only a necessary condition; the final mapping is checked edge by edge; identity test on saved drawings |
| draw.io editors re-parent cells or attach edges to containers | false failures | reader rejects container edges with a clear message; E6 fault injection |
| Parameter IR (I1) and source values (I7) are late | R2 stays off; `params_match` feature off | both are optional inputs; recognition is topology-only until they land |
| Schedule (I1/I2/I3/I7/I8 compete; full re-run; gold) | slip | Tier 1/Tier 2 split; freeze 10-28; fallback scope |
| Server load (16–125 during this stage) | timings unreliable | det-s is the effort measure; E2 only on an idle slot |

---

## 10. Effort

| Item | Developer days |
|---|---|
| Tier 1 core (§5 items 1–6) | 6.0 |
| Tier 2 containers + verification speed (items 7–9) | 2.75 |
| Shared re-run + E0 / E2-subset / E3 / E4(a,b,c,d,e,f) / E6 / E7 | 3–4 compute days (≈ 1 developer day of supervision) |
| E1 gold (40 circuits, 20 double) + E1b audit | ≈ 26 designer-hours (parallel) + 0.5 d tooling |
| Stretch: `place_hier` / block page / calibration / hierarchical routing / ELK-compound | 2 / 1.5 / 0.5 / 3 / 1.5 |

**Total on the MVP path: about 10 developer days** including supervision, against 14 calendar days to the 10-28
freeze. This is feasible only if I6 has one developer most of the time; otherwise Tier 1 only (≈ 6 d).

---

## 11. Dependencies

| Issue | Dependency |
|---|---|
| **I1** (parameter IR, strict verifier) | `params_match` seed feature; source values for R2; instance parameters from `flatten_circuit`; level-1 verifier |
| **I2** (fixed port bindings) | declared rails from the port spec; inferred supply domains and body nets as bound nets; hport name binding; level-2 bindings; name-anchored verification that replaces anonymous VF2 |
| **I3** (label controls) | rule L1 and the `island_split` shim (CandidateEvaluator stays exact; B2's premise becomes false); `HierBoundary` registered as a selector; pool shapes (D4) |
| **I4** (selection score, comprehension) | `agent.score` decides between same-seed candidates; E5 2×2 design and tasks |
| **I5** (component attribution) | consumes `status=="accepted"` (no re-thresholding of `confidence`); E4 follows I5's one-factor protocol; the `softsym` ablation uses §4.10.3 relaxations |
| **I7** (input completeness, native export) | parser keeps source values (R2) and subckt instances; inferred stages exported as groups, genuine `.subckt` as hierarchical sheets |
| **I8** (non-circular evaluation, locked set) | gold references; locked new-source set for every recognizer claim; shared `canon.wl_colours` / `canonical_order`; method freeze 10-28; ALIGN references (D7) |

---

## 12. Decisions that need the user

- **D1. Rail mode default.** Recommended: `declared` as the shipped default, with renaming-invariance claims made only
  in `name_free` mode. Alternative: name-free default; measured cost: supply recall 81.8%, ground 90.3%, 13 lost tails.
- **D2. LLM hint freeze.** Recommended: the legacy recognizer feeds the prompts, so cached intents replay.
  Alternative: live re-runs with r3 hints.
- **D3. Rule L1.** Labels become routing-only; label-cut islands and name-based auto-bridges are removed. This is a
  method change for ANCHOR, Rules-BoN and every I3 control. Agree with I3.
- **D4. Pool shapes under the cache.** Keep today's pools (ANCHOR saves 1 of 4 solves), or adopt shared-seed pools
  (fewer solves, different search space), decided with I3/I4 before the locked set.
- **D5. Container placement.**
  - Recommended: block-wise H as the default. Probe on 10 dev circuits: crossings 190 → 152 at 42% of the flat
    det-s, area +36%.
  - Alternatives: flat+contiguity FC (crossings 131, same cost as flat, 3/10 need a wider pitch), or containers off
    with the hierarchy as metadata only.
  - Confirmed on AG-dev before the freeze (§4.10.6).
- **D6. Gold annotation.** Who annotates; 40 circuits with 20 double-annotated; the 50-net rail audit (≈ 26 hours).
- **D7. ALIGN references.** Approve mirroring ALIGN-public at a pinned SHA on the server, a network download, to use
  its designer constraint files and its annotator as independent references and as a baseline recognizer.
- **D8. Full re-run.** Accept that all round-2 numbers move, with one coordinated re-run with I1/I2/I8.
- **D9. One-fresh-net extension.** Off unless E1c shows a precision gain.
- **D10. Scale claim.** Limited to ≤ 45 devices unless hierarchical routing (3 d) is funded and measured.
- **D11. Hierarchy-matched baseline.** Whether to build ELK + stage hierarchy (1.5 d). Without it, no readability gain
  is attributed to the hierarchy.

---

## Appendix A. Evidence files (server, `/media/lenovo/data2/netlist2schematic/r3/I6/`)

| File | Content |
|---|---|
| `pytest_I6.out` | analysis-stage tests on HEAD: 17 failed |
| `final/pytest_final_I6.out` | first-final contract on HEAD: 27 failed, 4 passed |
| `final2/pytest_review2_I6.out` | review-2 contract on HEAD: 16 failed |
| `final/oracle_final_I6.out` | contract expectations on the prototype: 26/26 |
| `final/sweep_declared.out`, `final/sweep_namefree.out` | recognition audit and renaming invariance (declared / name-free) |
| `final/ablate_I6.out`, `final/diag_rej3.out`, `final/diag_rails.out` | joint vs isolated selection; extension; causes of non-accepted pairs; first rail diagnostics |
| `final/place_probe_I6.out`, `final/cpsat_diag_I6.out` | flat-model tuning (variant C trades crossings for time) |
| `final2/rails2_I6r.out` | rail precision by category; name-free recall with and without R4; LTspice R2 rails |
| `final2/faults_I6r.out` | ContextVar across threads; draw.io read-back of designer edits |
| `final2/symfeas_I6r.out` | feasibility of one-partner symmetry; tiny budgets; constructive witness |
| `final2/blocks_I6r.out`, `final2/blocks_inv_I6r.out` | block-size control; renaming invariance of the refined partition |
| `final2/contig_saved_I6r.out` | stage-box overlaps on the round-2 drawings |
| `final2/hierprobe_I6r.out` (and `hierprobe_I6r_rung0.out`, first-rung-only partial run) | F / FC / H / Feq at equal effort, L tier |
| `final2/scale_eval_I6r.out`, `final2/prof_eval_I6r.out` | read/extract/readability/VF2 times at 63–156 devices |
| `final2/wliso_I6r.out` | WL-colour-pruned isomorphism on the largest saved drawings (al_test_vga 1.85 s) |
| `final2/ltvals_I6r.out` | source values after loading (LTspice loader drops all; SPICE text keeps them) |
| `fallback_I6.out`, `prof_I6.out`, `t3_I6.out`, `hier_probe2_I6.out`, `prof_align_I6.out` | analysis-stage measurements cited in §1.3 |
