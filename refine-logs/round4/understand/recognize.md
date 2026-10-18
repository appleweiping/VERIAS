# Round 4 understanding: structure recognition and semantics

Author: Claude Opus 5.5 subagent, 2026-10-18. Read-only analysis; no existing file was modified.
Scope: `src/n2s/{recognize,recognize_legacy,roles,semantics,symmetry,containers,hierarchy,labels}.py`,
`probe/m3/{roles,hierarchy,labels}.py`, plus the vendored code that actually runs in production
(`probe/m3/_vendor/proto_I6.py`, `probe/m3/_vendor/common_I6r.py`, `probe/m3/context.py`, `probe/m3/agent.py`).
Line numbers are those shown by the Read tool on 2026-10-18.

Evidence used. I read the code. I also took real recognizer outputs from the frozen R3b production run: the
"Stages / pairs / rails" section of each saved PLAN_V3 prompt in
`results/round3b_final/formal_v4/plans/*.json`, which the recognizer renders deterministically. I read the saved
certificates `results/round3b_final/formal_v4/primary/artifacts/*.raw.cert.json`, the ALIGN netlists
`data/raw/align_examples/*.sp` and the ALIGN designer constraints `data/raw/align_gold/examples/*/*.const.json`.
Nothing was re-executed: this Windows host has no Python with `ortools`, and I did not install packages.

---

## 0. Executive summary

1. **Two recognizer stacks; production uses the older one.**
   - The production ALIGN pipeline (`n2s.search.run_arrangement` → `probe.m3.context.build_ctx`) does not use
     `n2s/recognize.py`'s I6 port. It uses the vendored pre-review prototype `probe/m3/_vendor/proto_I6.analyze`,
     with rails declared by name lists (`common_I6r.declared`), and `common_I6r.refine_blocks` for stages.
   - `n2s/recognize.py` (r3), `n2s/roles.py` and `n2s/hierarchy.py` run in two places: in `pipeline.evaluate`, where
     they compute the convention metrics, and in `pipeline.generate` / `place._place_h_contract`.
   - Result: the structures that generate a drawing and the structures that score it come from different code.
     - **Rails:** the prototype still has the R4 "passive hub" rule. The I6 design removed R4 after measuring precision
       ≤ 29% (`refine-logs/round3/I6_design.md:47,73-74`).
     - **Splitting:** the prototype splits oversized blocks with Kernighan–Lin. The design replaced this with a canonical
       CP-SAT min-cut because Kernighan–Lin was order-dependent (`I6_design.md:78`).
     - **Merging:** the prototype has no rule that a signal-role stage merges only into the same role.
     - **Axis groups:** the prototype unites them through shared net correspondences.
     - **Inverters:** the prototype has no inverter detection.
2. **The deterministic rules already fix almost every decision the score depends on.**
   - Rails, mirrors and differential/cross-coupled seeds come from rules.
   - Derived symmetric pairs and "protected matched branches" also come from rules. In production every pair becomes
     *hard*.
   - Rules also set the channel-connected stages and their size control, the stage role words, the stage flow and
     feedback.
   - The LLM sees all of this in the prompt. It may only:
     - group whole stages into blocks (never split one);
     - order and band blocks, mirror them, and attach satellites;
     - give verdicts on soft pairs.
   - On all 12 frozen ALIGN circuits the soft-pair list is **empty**: "Soft pair candidates: (none)" in 12/12
     prompts, and "All raw `pair_verdicts` were empty" in `results/round3b_final/REVIEWED_RESULTS.md:137`.
   - There are 1–6 stages (mean 2.9), so the legal arrangement space is tiny.
   - The model's semantic outputs (port roles, block function words) are recorded as "diagnostic only"
     (`src/n2s/search.py:192`).
3. **Real recognition errors are visible in production prompts, and the LLM has no channel to fix them.**
   - **Switched-capacitor filter:** 4 of its 6 hard pairs are false. They are same-half phase switches, e.g. (m5,m7)
     sharing net63. The 11 true half-circuit pairs (switch pairs plus capacitor pairs) are therefore lost.
   - **SC DC-DC:** has 1 false hard pair. R4 turns `vout` and `net9` into **supply rails**.
   - **VGA:** R4 turns both outputs `vout_vga1/2` into supply rails. The real supply `vps` is not recognised.
   - **CTLE (linear equalizer):** source-degenerated, so 0 pairs, and no supply rail at all.
   - **Ring oscillator:** inverters and the ring loop are not recognised. The 5 stages are merged 3+2. "Feedback
     edges: (none)".
   - **Comparator:** a false feedback edge S2→S1 appears because the token rule classifies `vin_o`/`vip_o`/
     `vin_d`/`vip_d` as inputs.
4. **The convention metrics cannot measure designer quality.**
   - The symmetry metric checks the recognizer's own `sym_pairs`, which the placer enforces as hard constraints. It is
     1.0 in 32 of the 40 frozen certificates where it is defined (8 are `None`: no pairs). It is below 1 only when the
     evaluation recognizer disagrees with the generation recognizer: SC DC-DC 0.5, VGA 0.8.
   - `signal_flow` is capped at 0.5 for any symmetric single-ended or differential circuit (5T, telescopic,
     comparator), whatever the drawing.
   - J = X + Lw does not use recognition at all.
   - The only designer gold for structure in the 12 circuits is 7 pairs in `high_speed_comparator.const.json`. They are
     recovered 7/7.
   - The planned 40-circuit gold set E1 (`I6_design.md:350,1303`) was never built: no gold-role or AUROC artefact
     exists in `src/`, `data/` or `results/`.

---

## 1. Where each module sits in the data flow

```
SPICE -> Circuit (netlist.py)
  |-- production (scripts/run_align_final.py, N2S_PROFILE=r3) ------------------------------------------
  |   search.run_arrangement (src/n2s/search.py:123)
  |     -> probe.m3.context.build_ctx (context.py:84)
  |          craw_view (shuffle device lines, :15)
  |          probe.m3.roles.rolemap(c, protect_matched=True)   (roles.py:42)
  |               common_I6r.declared(c): name-list rails only   (common_I6r.py:41-46)
  |               proto_I6.analyze(c, g, s)                      (proto_I6.py:597-658)
  |               n2s.symmetry.matched_branches(...)            (roles.py:48-58)
  |          canonical_rank -> devices re-sorted -> rolemap AGAIN on the re-sorted circuit (context.py:103-109)
  |          common_I6r.structures(c, res): calls n2s.recognize.recognize(c) ONLY for port lists (common_I6r.py:65,79)
  |          classify_pairs (hard / soft / unenforced)           (probe roles.py:79-130)
  |          probe.m3.hierarchy.build_hierarchy -> common_I6r.refine_blocks (probe hierarchy.py:62-81)
  |          probe.m3.labels.struct_roles (names on / off), label_space('g_free') (context.py:128-133)
  |          probe.m3.hierarchy.zsrc (seeds/sinks by declared ports, else NAMES) (probe hierarchy.py:215-316)
  |     -> probe.m3.agent.render_plan_v3: prompt = netlist + rails + stages + pairs + flow + feedback (agent.py:88-143)
  |     -> arrangement search / placement / routing (other subsystems)
  |     -> pipeline.evaluate(c, sch, cfg=r3)  (search.py:174)
  |          st = n2s.recognize.recognize(c, cfg)  -> n2s I6 port (pipeline.py:138-139)
  |          orbit_conventions(ref, v, st) -> metrics.conventions (binding.py:1501-1519; metrics.py:189-316)
  |
  |-- pipeline.generate (profile r3): n2s.recognize r3 -> n2s.hierarchy.build_hierarchy -> place (H) with
  |   n2s.arrangement.build_ctx (place.py:1256-1289; arrangement.py:325-351)
  |-- round-2 path: recognize._recognize_r2 (byte-identical to recognize_legacy.recognize)
```

Corrections to the module docstrings:

- **`recognize_legacy.py`.** Its docstring says it "feeds agent._hints, planner_messages and critic_messages"
  (`recognize_legacy.py:3-7`). No module in `src/`, `probe/` or `scripts/` imports it; only tests do
  (`tests/round3/test_WP0_skeleton.py`, `test_I6_final_contract.py:416`, `test_I3_*`). `agent.py` imports
  `recognize` from `.recognize` (`agent.py:26`). Under the default profile r2 that call is byte-identical to the
  legacy copy, so the hint bytes are unchanged, but the file itself is dead code in the product.
- **`n2s/labels.py`.** It is a retired skeleton: every function raises `NotImplementedError` (`labels.py:82-121`).
  The live label space is `probe/m3/labels.py`.
- **`n2s/semantics.py`.** This module is *parameter-value* semantics (`Canon`: SPICE numbers, expressions, sources),
  used by verification and by `symmetry._attrs`. It is not analog-function semantics. It recognises no circuit
  structure.

---

## 2. What is recognised: rules, inputs and outputs

### 2.1 Rails and net roles

#### Production path: `proto_I6.infer_rails`, `proto_I6.py:96-231`

Declared rails come from `common_I6r.declared` (`:41-46`). The name lists are in `netlist.py:170-171` plus regexes
`vdd*` / `vcc*` (`:353-355`).

| Rule | Lines | What it does |
|---|---|---|
| R0 body | `:111` and the inline sets | A net whose terminals are all MOS bulks is a body net. |
| R1 well | `:131-135` | ≥ 2 foreign same-side bulks, or 1 foreign bulk plus 1 same-side source; no same-side drain; no opposite-side source or bulk. |
| R2 ideal V source | `:137-146` | A V source to a known rail, filtered by a regex for waveforms (`sine?\|pulse\|pwl\|ac\|exp\|sffm`). |
| R3 multi | `:151-164` | ≥ 3 same-side sources/bulks/follower drains, or ≥ 2 devices with source and bulk tied; with a tail test. |
| **R4 passive hub** | **`:195-214`** | Fires only when one side has no rail. A net whose terminals are only R/L/I elements and opposite-side drains, ≥ 3 of them, becomes a rail of the side its far ends point to. |
| Ambiguity record | `:215-230` | Records ambiguous cases but never creates a rail. |

#### Port path: `n2s/roles.py:243-389`

- R0, R1, R2 and R3 are the same as in the prototype, except that R2 needs a parsed pure-DC value (`is_pure_dc`,
  `:168-174`).
- **R4 is removed** (docstring `:22`).
- Margins are `log1p(own) − log1p(odd)` (`:281-285`).
- `declare()` also reads `c.interface.rails`, `.global` and an explicit I2 spec (`:178-239`).
- The production `declared()` ignores all three.

#### S8 control roles: `roles.control_roles:393-433`, `proto_I6.control_roles:662-700`

- `signal_in`: an undriven gate net of an accepted or bank differential seed.
- `bias`: an undriven gate net whose gated devices are all tails, mirror members, cascode uppers or shared-gate pair
  members, or rail-sourced devices.
- `control_in`: any other undriven gate net.
- Driven nets are `internal`.
- Resistors count as drivers. A net reached only through an input resistor is therefore never `signal_in`.

#### Port classes by name: `recognize._classify_port_r3:213-246`

The rule splits names into tokens. `vin*` / `in*` with an allowed suffix, or `vi`/`vip`/`vim`/`ip`/`im`, means
"in". Because `_` splits tokens, **`vin_o`, `vip_o`, `vin_d`, `vip_d` are "in"**. These are internal latch and
pre-amplifier nodes of the ALIGN comparator.

`vmirror_vga`, `id`, `vctl`, `s0`, `d1` and `vps` all classify as "other". The r2 rule (`:182-197`) is substring-based
and fails the same way.

### 2.2 Current mirrors

`recognize._find_mirrors:422-433`, `proto_I6.find_mirrors:255-267`:

- Rule: same kind, same control net (not a rail), same source net, ≥ 2 members, at least one diode-connected member.
- Output: `{devices, gate, source, ref}`.

Not detected:

- **Cascode-mirror upper devices.** They share the gate but not the source.
- **Mirrors whose reference is not locally diode-connected.** This covers an externally supplied `vbias`, the
  diode in another block, wide-swing (Sooch) and beta-helper mirrors.
- **Source-degenerated mirrors.** Their sources differ.
- **BJT mirrors with emitter resistors.**

Mirrors are never shown to the LLM: `render_plan_v3` prints only pairs (`agent.py:114-124`). Mirrors constrain
placement only through derived or matched pairs and the `bias_distribution` relation.

### 2.3 Differential and cross-coupled seeds

Code: `recognize._seeds_and_trees:463-519`; prototype `seeds_and_trees:286-344`. Every same-kind transistor pair
sharing a source/emitter node is a candidate.

**Cross-coupled seed:** `ctrl(a)=drn(b)` and `ctrl(b)=drn(a)`. The node may be a rail. Base weight 2.5.

**Differential seed requirements:**

- the node is not a rail;
- the gates are distinct and the drains are distinct;
- no member is diode-connected;
- no member is switched off by a rail-tied gate (`_off:416-419`);
- no member is a mirror output on that node.

**Differential seed weights** (pre-registered):

| Feature | Weight |
|---|---|
| Base | 2.0 |
| Tail element on the node (TR drain, or R/I/L to a rail) | +1.0 |
| Per gate that is a diode-gate ("bias-like") | −1.5 |
| Both gates driven or both undriven (`gate_drive_homog`) | +0.5 |
| w/l/m/nf and model equal / unequal | +1.0 / −2.0 |

What these weights do in practice:

- A true pair with a tail scores 4.5. With agreement bonuses it reaches 5.0 (seen in production).
- Two equal-size **clocked switches sharing a node score 3.5**: 2 + 0.5 + 1. Nothing penalises clock gates, missing
  tails or the opposite phases of the gates.
- Anything ≥ 0.5 is "hard" (`probe roles.py:23,92`).
- The only feature that separates a switch pair from a real pair is the +1 tail bonus. Both are far above the
  threshold.

### 2.4 Symmetry propagation (derived pairs)

`recognize.py:521-568`, `_match:436-460`:

- **Breadth-first walk per seed.** Each seed starts an isolated walk over the nets touched by its pair. A pair (x,y)
  of the same kind is accepted when every pin of x maps to y's same-role pin, either through an identical net or
  through an already-mirrored net, with at least one mirrored correspondence.
- **Two-terminal elements.** Passives may match in either orientation.
- **One-fresh-net extension.** The option `extend` (one new correspondence) is off by default
  (`recognize.py:259`, `proto analyze extend=False`).
- **Derived-pair weights:** 0.5 for transistors, 0.3 for passives.

### 2.5 Joint selection

`recognize._select:571-676`; prototype `select:427-525`. CP-SAT maximum-weight set packing:

- **Partners:** at most 1 partner per device. A derived pair needs a selected parent.
- **Coaxial seeds:** seeds on the same node with conflicting mirror maps exclude each other.
- **Agreement bonus:** β = 1 per agreeing pair of candidates. γ = 0.
- **Margins:** the objective drop when one seed's decision is flipped.
- **Solver:** one worker, seed 0, so the result is deterministic.

### 2.6 Composites and banks

`recognize._composites:712-753`. For each node the composite kind is one of pair / cc_pair / multi_pair / latch /
composite:…, with `extras` and `tail`. A node with ≥ 3 devices becomes a **bank** when some seed has margin < 0.5
and the alternative optimum changes the paired set or the side partition (`_sides:679-703`). No ALIGN circuit in the
12 has a bank.

### 2.7 Tails, cascodes and inverters

| Structure | n2s port | Prototype |
|---|---|---|
| Tails | Drains on the node of accepted *or bank* seeds of **any** kind (`recognize.py:783-788`). | Differential seeds only (`proto_I6.py:613-616`). |
| Cascodes | Lower drain = upper source on a net with exactly 2 terminals, lower device not a tail (`recognize.py:790-798`; prototype `:618-631`). | Same rule. |
| Inverters | NMOS and PMOS with the same gate and the same drain (`recognize.py:799-803`). | **Absent.** `common_I6r.structures` builds `Structures` without inverters (`common_I6r.py:74-79`), so production has `st.inverters == []`. |

The cascode rule never checks the upper gate. It flags:

- **same-gate series stacks**, e.g. the CTLE's `nfet2x` MN0/MN1, which are long-L splits rather than cascodes;
- **a diode-connected upper device.**

The r2 docstring says "upper gate not tied to its drain" (`recognize.py:315`), but r2 does not implement that check
either (`:316-322`). For PMOS the tuple order is (upper, lower), the opposite of the documented (lower, upper).

### 2.8 Protected matched branches

`symmetry.matched_branches:38-160`, called in production through `rolemap(protect_matched=True)`, and in n2s through
`recognize.py:848-855`.

**How it runs:**

1. **Start.** It starts from accepted diff/cc seeds with margin ≥ 0.5 whose attributes are equal. Attributes are
   kind, `str(model)` and **every** canonical parameter, including AD/AS, through `semantics.canon_value`
   (`_attrs:21-35`).
2. **Grow.** It repeatedly adds pairs that:
   - are MOS with 4 pins and equal attributes;
   - map at least one pin through the current net map;
   - introduce at most one fresh non-rail net;
   - have a reciprocal **unique** partner (`:97-98`);
   - agree on the fresh net targets (`:102-110`).
3. **Filter.** Protected pairs need a supporting lineage (`:129-134,151-156`). They join the axis group of their
   seed; a pair supported by several axes is dropped (`:137-150`).

**What production does with the output:** `classify_pairs` turns every protected pair into **hard** with score 1e6,
and removes it from the soft list (`probe roles.py:107-112`).

On the 12 ALIGN circuits this conversion leaves **zero soft and zero unenforced pairs** (§4), so the LLM's
pair-verdict channel is empty by construction.

### 2.9 Stages: the functional hierarchy

**Production: `proto_I6.stage_hierarchy:703-846` plus `common_I6r.refine_blocks:284-427`.**

1. **Channel graph.** Channel-connected components over non-rail nets, using MOS d/s, BJT c/e, all pins of
   passives and sources, and controlled-source outputs. Gates and capacitors cut the graph. Accepted pairs are glued.
2. **Bias-only stages.** A stage is bias-only when signal_in gates cannot reach it, it contains a diode reference or
   an I-source, and it drives a gate net. Bias-only stages that drive each other merge.
3. **Capacitors.** A capacitor whose two ends lie in different blocks becomes a parent-level "relation" device;
   otherwise it joins its block.
4. **Roles.**
   - Inputs are the stages gated by `signal_in`, falling back to `control_in`.
   - Every other stage gets its role from a multi-source BFS from the inputs: `output` if it has no forward
     out-edge, else `gain`; `other` if it is unreached.
   - An edge u→v is feedback iff dist[v] ≤ dist[u].
5. **Size control.**
   - Merge blocks of ≤ 2 non-capacitor devices, unless they are a complete atom.
   - Split blocks above 16 with **Kernighan–Lin** from a canonical initial cut (`common_I6r.py:419-422`).

**Port: `n2s/hierarchy.build_hierarchy:169-393`.** It adds:

- instance paths, so merging never crosses an instance;
- the restriction that a tiny signal-role stage merges only into a stage of the same role (`:509-510`);
- a canonical CP-SAT balanced min-cut with name-free lexicographic tie-break (`_min_cut:581-648`);
- name-free node ids (role + WL signature);
- relations: compensation, bias_distribution, feedback (`:316-328`);
- S10 `signal_out` (`:363-378`);
- leaf port directions (`:381-392`).

`containers.quotient_check` verifies drawings that contain containers. In the frozen run `quotient_ok` is `null` in
every certificate: production emits no containers.

---

## 3. Concrete production outputs on the 12 frozen ALIGN circuits

Source: `results/round3b_final/formal_v4/plans/al_*.json`, extracted with a stdlib script. Hard pairs counted inside
stages. The LLM columns come from the same files' `plan`.

| Circuit | Devices | Stages | Hard pairs (seed + matched) | Soft / unenforced | Recognition problems seen |
|---|---:|---:|---:|---|---|
| five_transistor_ota | 5 | 1 | 2 (1 diff + 1 matched) | none | Single stage: nothing to arrange. `signal_flow` metric capped at 0.5. |
| telescopic_ota | 10 | 2 | 4 (1 + 3) | none | — |
| current_mirror_ota | 12 | 3 | 5 (1 + 4) | none | Tail m14 is a 1-device "bias" stage. |
| cascode_current_mirror_ota | 20 | 3 | 7 (1 + 6) | none | — |
| double_tail_sense_amp | 14 | 2 | 4 (1 diff + 2 cc + 1 matched) | none | Preamp and latch each form one stage. |
| high_speed_comparator | 15 | 2 | 7 (1 diff + 1 cc + 5 matched) | none | S2 = 11 devices: input pair + tail + both latch halves + 4 reset switches in one CCC. False feedback S2→S1 (vin_o/vip_o named "in" puts S1 among the Z-src starts). ALIGN gold pairs 7/7 recovered. |
| linear_equalizer (CTLE) | 18 | 3 | **0** | none | Source-degenerated pair not seen (sources net8 ≠ net5). **No supply rail** ("supply ;"): `vps` is not in the name list and has only 2 R terminals. Switch MN9 alone is an "input" stage. |
| variable_gain_amplifier | 19 | 6 | 4 diff | none | **R4: `vout_vga1`, `vout_vga2` become supplies**; real supply `vps` not recognised. One shared-load stage cut into 4 pair stages + "S6: R5 R6 other". Load-resistor symmetry (R5,R6) lost in generation. |
| switched_capacitor_filter | 32 | 5 | 6, of which **4 false** | none | (m5,m7), (m10,m9), (m0,m3), (m11,m14) are same-half phi1/phi2 switch pairs (margin 3.5). True p/n half-circuit pairs (m12↔m6, m8↔m4, m9↔m5, m10↔m7, m11↔m3, m14↔m0; c4↔c0, c6↔c3, c5↔c2, c7↔c1, c9↔c8) blocked by the one-partner constraint. phi1/phi2 become `signal_in`, so 4 of 5 stages are "input". 8 caps are design-level relation devices outside every stage. |
| telescopic_ota_with_bias | 36 | 4 | 8 | none | 12-device bias block shows no structure (mirrors are not printed). |
| ring_oscillator | 10 | 2 | 0 | none | Inverters not recognised (prototype has none). 5 one-inverter CCCs (2 devices each ≤ T_min) merged into 3+2 blocks. No signal_in or control_in → all stages "other" and "Feedback edges: (none)", although the stage flow S1→S2→S1 is a loop. `vctl` (PMOS sources) becomes a supply by R3 — defensible for a supply-regulated ring, but it is the tuning input. |
| sc_dc_dc_converter | 9 | 2 | 1 **false** (m5,m6) | none | **R4: `vout` and `net9` become supplies** (no declared supply). |

**ALIGN designer constraints** (`data/raw/align_gold`) are never read by the method (README).

- They declare `PowerPorts VPS` for the VGA and the CTLE. The R4 error and the missing supply could have been avoided
  with that freely available annotation, or with `interface.rails` as `n2s.roles.declare` already supports.
- Only `high_speed_comparator` carries symmetry gold: 7 device pairs, plus self-symmetric `mn0`, plus groups
  xdp/xccn/xccp/xinv_n/xinv_p.
- Production recovers all 7 pairs. Gold also groups each output inverter as a block (xinv_n = mp11+mn13). The
  recognizer has no inverter grouping in production.

### LLM plan vs rules (same files)

The model (deepseek-flash) shows semantic knowledge that the rules lack:

- It names the CTLE "ctle", the VGA "VGA" and the converter "switched_capacitor".
- It marks `vout_vga1/2` as **signal outputs** (the rules made them supplies) and `s0..s3` / `s0_ctle` as
  **enable**.
- It groups the VGA's 4 pair stages into one gain block.

None of this can repair the recognizer:

- `port_roles` and `function` are diagnostic only (`search.py:187-193`).
- Rails are not editable.
- Pairs cannot be added unless they are already in the empty unenforced list.
- Blocks cannot split stages.
- In the comparator and double-tail plans the model simply restated the two rule stages: B1=S2 input, B2=S1 output.

---

## 4. How much designer knowledge is already in the deterministic rules

| Knowledge item | Encoded by | LLM can change? |
|---|---|---|
| Which nets are supply/ground/body | name lists + R0–R4 | no |
| Diff / cc pairs, derived loads, cascodes, reset switches, output inverters (as pairs) | seeds + trees + CP-SAT + matched_branches | only soft pairs — **none exist** on the 12 circuits |
| Which devices belong together (stage) | CCC + bias merge + T_min/K_max | only unions of whole stages |
| Stage role word (bias/input/gain/output/other) | BFS from signal_in/control_in | no (its own words are diagnostic) |
| Signal direction | Z-src: sources, declared ports, else name tokens | yes (`signal_in`/`signal_out` "when valid"), the main real channel |
| Left-to-right order / bands / mirror / satellites | rule generators (ZS, ZLO, part, prox, beam) | yes, but the twin enumerates the same small space |
| Within-stage placement, rows, flow-down, PMOS above NMOS | leaf CP-SAT (placement subsystem) | no |

**Size of the space.** Stages per circuit are 1, 2, 3, 3, 2, 2, 3, 6, 5, 4, 2, 2 (mean 2.92). The number of
partitions of k stages is the Bell number B_k: 1, 2, 5, 15, 52, 203. The zero-LLM generator `prox_enumerate`
enumerates **every** main-band permutation when there are ≤ 5 blocks (`probe/m3/hierarchy.py:673-674`), crossed with
band, ≤ 2-block mirror subsets and satellites on/off, up to 256 keys. The default twin mix includes prox
(`probe/m3/config.py:13`). For 11 of 12 circuits, a model-proposed partition or order lies inside a space that
deterministic search can cover exhaustively.

**What this implies for (a), LLM-free ≈ LLM-intent.** The recognizer interface defines the LLM's action space, and
that space is almost entirely pinned down:

- **All symmetry is hard.** Matched-branch protection turned every derived pair hard (12/12 prompts have no soft
  candidates).
- **The stage space is very small.**
- **The model cannot override the rules.** Its knowledge that could correct a rule error (rails in VGA/DC-DC,
  missing CTLE symmetry, false SC switch pairs, comparator sub-blocks) has no legal outlet.

The near-identity of the two arms (4 wins / 19 ties / 1 loss) is therefore expected from this subsystem alone, before
search budget is considered.

---

## 5. Failure modes and gaps by circuit class

- **Comparators and latches.**
  - Found: the input pair, cc pairs (when sources are shared) and reset or matched branches (as pairs).
  - Missing:
    - a decomposition into preamp / regeneration latch / reset / output buffer, since all are in one CCC;
    - clock-role semantics for the tail and reset gates (`clk` is `control_in`);
    - recognition of StrongARM NMOS cc pairs with different sources, which are reached only via matched_branches.
  - Internal node names with `_o`/`_d` suffixes become inputs.
- **Switched-capacitor circuits.**
  - Phase switches sharing a node give **false differential pairs**. No clock or phase feature exists, and the
    switch-orientation ambiguity (MOS d/s is arbitrary) is ignored.
  - Capacitors are cut out of stages and become design-level relation devices, so the SC core is no stage at all.
  - There is no p/n half-circuit pairing, no GroupCaps notion and no phase grouping.
  - Clocks get the `signal_in` role through the false pairs.
- **Source-degenerated or pseudo-differential pairs** (CTLE, degenerated LNA or OTA, pseudo-differential inverter
  amps): the seed requires a shared source node that is not a rail, so these give 0 pairs. Matched-branch protection
  cannot start without a seed.
- **Bias networks.**
  - Mirrors need a local diode, so a cascode or wide-swing bias generator is only partially found.
  - The beta-multiplier and its start-up are not recognised. "startup" exists only in the LLM vocabulary.
  - Bias stages are recognised only as "unreachable from signal_in + has diode/isrc + drives a gate".
- **LDO.**
  - The VIN rail is inferred by R3 (that was the I6 motivation).
  - Pass device, error amplifier and feedback divider are not recognised as such.
  - A resistive divider is a channel element, so it **merges stages** through the divider nets. The same happens to
    any resistive feedback onto a gate net.
- **Bandgap.**
  - BJT core pairs with emitter degeneration have different emitters, so there is no seed.
  - Area parameters differ (n:1), so the score drops by −2 for `params_match`.
  - Diode-connected PNPs to ground: the mirror rule requires a non-rail gate, and a base tied to ground is a rail
    gate, so no mirror.
- **VCO / ring oscillator.**
  - No inverter or ring detection in production.
  - The stage merge cuts the ring arbitrarily (3+2).
  - Feedback is undefined without an input. Current-starved inverters are not recognised.
  - An LC VCO cc pair *is* found (cc seeds allow a rail node).
- **Folded cascode.** The folding node has 3 channel terminals, so the cascode rule (exactly 2) misses the folded
  cascode devices. Pairs are still derived by propagation.
- **CMFB.** The CMFB amplifier pair is found as another differential pair. Its role is not distinguished, and the
  resistive CM sense network merges stages.
- **Name dependence.** Despite the "name-free" design, production rails are name lists only. Ports and the Z-src
  direction fall back to name tokens when ports have no direction: all ALIGN ports are `unspecified` in the prompts.
  `metrics.conventions.signal_flow` uses name classes.

---

## 6. Bugs, design smells and inconsistencies (code facts)

1. **Production still runs the removed R4 rule** (`proto_I6.py:195-214`). This conflicts with `n2s/roles.py:22` and
   `I6_design.md:47,73-74`, and shows up in the VGA and SC DC-DC rows above.
2. **Two recognizers per run.**
   - Generation uses the prototype.
   - Evaluation uses `n2s.recognize` r3 (`pipeline.py:138-139`).
   - `common_I6r.structures` also runs the full n2s recognizer just to get port lists (`common_I6r.py:65,79`).
   - `rolemap` runs twice in `build_ctx` (`context.py:103,109`).
   - Symptom: `conv_symmetry` is 0.5 for SC DC-DC and 0.8 for VGA in every frozen certificate. The evaluation pairs
     differ from the generated ones: for the VGA, (R5,R6) is visible to n2s because the outputs are not rails there.
3. **Production `declared()` ignores** `c.interface.rails`, `.global` and the ALIGN PowerPorts (`common_I6r.py:41-46`).
4. **Token port classifier.** `vin_o`, `vip_d` and similar names count as inputs (`recognize.py:237-243`). This
   produced a false feedback edge shown to the LLM, and it puts devices of the output inverters among the Z-src seeds.
5. **No clock awareness in seed scoring** (`recognize.py:498-515`). Equal switches sharing a node score 3.5, far above
   `HARD_MARGIN` 0.5. The tail feature is only a bonus, not a requirement.
6. **Cascode rule.** No upper-gate check: same-gate series stacks and diode uppers are flagged. Tuple order is
   inverted for PMOS (`recognize.py:790-798`; prototype `:618-631`).
7. **Tails.** The n2s tails include cc-seed nodes; the prototype's do not (`recognize.py:785` vs `proto:614`), which is
   another generation/evaluation divergence.
8. **Inverters.** They exist only in n2s; production `Structures.inverters` is empty (`common_I6r.py:74-79`).
9. **Kernighan–Lin split in production** (`common_I6r.py:419-422`), although the design required a canonical min-cut.
   It is not triggered on the 12 circuits: the largest stage is 15 < 16.
10. **`matched_branches` details.**
    - Model equality is `str(model)`, which is case-sensitive.
    - Every parameter must evaluate (`_attrs` returns None on unresolved expressions or `refs`), so expression-sized
      designs lose protection.
    - In production, any re-found derived pair is promoted to a hard pair with score 1e6, so soft symmetry is empty.
11. **`hierarchy` S10.** The confidence of `signal_out` is a hard-coded literal 0.7310585786300049 (`hierarchy.py:377`).
    Port directions are inferred from drives and senses only.
12. **`containers.quotient_check`.**
    - It raises `NotImplementedError` on oblique segments (`containers.py:310,324`) instead of reporting an issue.
    - It merges names case-insensitively (`:107-109,152`), which is wrong for case-sensitive Spectre nets.
    - It is O(P²) pins × O(P·S) segments.
    - Membership requires the container to equal one block exactly.
    - It is unused in the frozen production rows (`quotient_ok: null`).
13. **Dead or misleading code.**
    - `recognize_legacy.py`: dead in the product (the docstring claim is false).
    - `labels.py`: all `NotImplementedError`.
    - `recognize.Structures.self_sym` in the prototype path is built by an O(n²) scan of `res["tails"]`.
14. **Confidence is not calibrated.** The margin is the CP-SAT objective drop: `logistic(margin)`, with `calibrated`
    always False (`roles.py:62-70`).
15. **Agreement bonus semantics.** β rewards any shared net correspondence between unrelated candidates
    (`recognize.py:600-620`). It inflates the margins of real pairs, e.g. 4.5 → 5.0, but not of isolated switch pairs.
    Harmless here, but it means margins are not comparable across circuits.

---

## 7. Do the current metrics capture designer quality? (recognition-related part of (b))

- **J = crossings + wire-replacing label symbols.** It is recognition-agnostic: a drawing with a wrong functional
  grouping, rails drawn as wires, or a missing CTLE mirror scores the same if X and Lw are equal.
- **`convention_score` is internal.** It averages `flow_down`, `pmos_above_nmos`, `rail_orientation`, `symmetry`,
  `stack_aligned` and `signal_flow` (`metrics.py:319-322`).
  - **`symmetry`** checks the recognizer's own `st.sym_pairs`: same row and opposite flip (`metrics.py:268-281`). The
    placer enforces these pairs as hard constraints, so the metric is circular and saturated: 1.0 on 32 of the 40
    frozen certificates where it is defined (linear equalizer and ring have no pairs, so it is `None`). The other 8
    (SC DC-DC 0.5, VGA 0.8) are generator/evaluator disagreements, not drawing defects.
  - **`signal_flow`** requires every name-classified input net's device centroid to be left of every output's
    (`metrics.py:302-315`). For a symmetric 5T OTA, telescopic or comparator, one input sits on the mirror side
    opposite the single-ended output, so the metric is 0.5 regardless of quality. Measured: 0.5 in all 12
    certificates of 5T, telescopic and comparator, in both arms and both seeds.
  - **`flow_down` and `rail_orientation`** are 1.0 in every certificate where they are defined. `rail_orientation`
    uses name/context rails, which again reflects the recognizer's rails.
  - **Arm means:** LLM 0.927 vs twin 0.939 convention score; symmetry 0.930 vs 0.930. No discriminative power.
- **Gold-based metrics exist but have no gold for structure.** `designer_metrics` (pair F1, Kendall τ, grouping ARI,
  terminal order) is built not to call the generator (`wpi/designer_metrics.py:18-21`). Structure gold exists only for
  1 benchmark circuit (7 pairs). The E1 gold set and rail audit (40 circuits, 26 designer-hours) were planned and never
  executed.
- **What is not measured at all:**
  - whether rails are correct (VGA outputs as supplies);
  - whether stages correspond to designer blocks (the comparator's 11-device block, the ring's 3+2);
  - whether clocks and enables are drawn as such;
  - whether the SC half-circuits are mirrored;
  - whether the role words are right (4 of 5 SC stages "input", MN9 "input").

---

## 8. Suggestions (for the round-4 plan; not implemented)

1. **Use one recognizer.** Port production to `n2s.recognize` + `n2s.roles` + `n2s.hierarchy` (no R4, interface
   rails, canonical min-cut), or at least delete R4 from the vendored prototype behind a flag. Then use the *same*
   `Structures` for generation and evaluation.
2. **Consume declared rails.** Read `interface.rails` and the ALIGN `PowerPorts`/`GroundPorts` (they are input
   information, not outcome gold).
3. **Fix seed scoring.**
   - Require a tail element for non-cc differential seeds, or add a clock/phase penalty: gates that are clock-named
     or complementary phases, or switch-like (d/s both non-rail, no current source).
   - Add a "half-circuit" seed for SC: the global graph automorphism / WL orbit pairing across the p and n halves.
4. **Add a degenerated-pair seed:** two devices whose sources connect through a symmetric R/C/switch network.
5. **Restore inverters and add ring detection** (a cycle of inverters gives a ring, with feedback through the loop
   even without inputs).
6. **Fix the port token rule** for suffix tokens (`_o`, `_d`, `_x`) so that they do not make an internal net an input.
7. **Give the LLM a real channel**, measured by an ablation where the model can:
   - propose rail and port-role corrections, verified by topology checks;
   - propose splits of a stage into sub-blocks;
   - propose pairs from a broader candidate set (WL-orbit pairs), not only "unenforced" rejects.
   Today the rules over-commit: everything is hard and stage units are atomic.
8. **Evaluation.**
   - Replace internal `symmetry` with pair F1 against independent gold (ALIGN symmetric constraints, designer
     drawings).
   - Drop or redefine `signal_flow` for symmetric circuits.
   - Report rail and role correctness explicitly.
   - Build at least a small E1 gold set (rails, pairs, blocks, roles) for the 12–33 ALIGN circuits.
