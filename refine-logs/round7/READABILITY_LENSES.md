# Engine readability diagnosis: the four lens reports (dev split, 30-pair probe, 2026-11-18)

Raw reports of the diagnosis workflow; the ranked spec built from them is READABILITY_SPEC.md. Scratch harnesses are not in the repo; scripts/r7/engine_gate.py replaces them.

## Orientation lens: findings (dev split only, read-only; scratch work only)

**Bottom line.** The engine sets two-terminal axis and polarity before placement. It uses a current-flow level heuristic that leaves out passives, and the plan has no way to override it.
- On the 30-pair probe, 40% of the parts the official stands vertical are drawn horizontal in the oracle arm. These are all in medium and complex circuits.
- Another 11% have the right axis but are upside down. In complex circuits that is 22%.
- Giving the engine the official's two-terminal orientation, with everything else held equal, kept all 30 drawings exact in every arm. The gains:
  - oracle: DF-X +0.011 [+0.006, +0.018], 16 wins / 0 losses, crossings −10%
  - rules: DF-X +0.037 [+0.013, +0.065]
  - prior: DF-X +0.020, crossings −18%
- Bends fall only 1–4%. Orientation is a real but modest share of the bends gap; most of it lies elsewhere.
- My harness reproduces the recorded rules, oracle and prior runs exactly (30/30 identical DF-X and bends), so the deltas below are directly comparable with `DEV_LOG.md`.
- Exactness is checked by the engine's internal ladder only, not by xschem.

### Method
- **Census on the 30 pairs:** each drawing (rules, prior, oracle, llm_direct) against `reference.json`. Nets go through each record's `net_map`, and the global mirror is chosen the way `orient_inv` chooses it.
- **Conventions on all 2,681 dev references:** 12,529 two-terminal parts in 2,482 pairs.
- **Counterfactual engine runs:** on a snapshot of `src/n2s` taken at session start (HEAD c849c7a0; `place.py` is unchanged since, `realize.py` lines have shifted about 20). The harness swaps `place.analyze_devices` / `place.place` per variant.

### Cause 1 (main): two-terminal axis comes from channel levels, not from the drawing context

**Code.**
- `place.py:analyze_devices` lines 131–142: a res/cap/ind part is vertical only if both nets have channel levels that differ (134–136) or one end is a rail (137–140). Otherwise it is horizontal (141–142).
- The levels come from `_net_levels` (lines 65–90). They are computed over channel devices only (`recognize._upper_lower` lines 37–56). A net reached only through a passive gets no level, or level 0 (the same as the supply).
- `realize.choose_symbol` line 54 then picks `_v` or `_h` from `info.vertical`.
- Diodes and sources are always vertical (`analyze_devices` line 125).
- The decision is made before placement, so plan rows and columns never influence it.

**Frequency, 30 pairs (140 two-terminal parts: 31 simple / 33 medium / 76 complex; 81% vertical in the official drawings):**

| arm | horizontal where official is vertical | vertical where official is horizontal | right axis, upside down |
|---|---|---|---|
| rules | 41/114 (36%), 15 pairs | 10/26 | 13/89 (15%) |
| prior | 41/114 (36%), 15 pairs | 10/26 | 15/89 (17%) |
| oracle | 46/114 (40%), 15 pairs (0 simple / 5 medium / 10 complex; 0% / 48% / 48%) | 6/26 | 10/88 (11%; complex 9/40) |
| llm_direct | 6/114 (5%) | 13/26 (it draws 86% vertical) | 1/121 |

**Frequency, full dev split (10,242 R/C/L parts):**
- Official drawings stand 70.6% vertical (complex 78.5%).
- Engine axis accuracy is 75.3% (simple 79.9 / medium 74.3 / complex 64.7).
- Engine horizontal where the official is vertical: 18.7% of parts (complex 27.9%).
- **Rail-connected parts (49%)** are 94% vertical in the official drawings, and the engine gets them right.
- **Non-rail parts (51%)** are only 48% vertical in the official drawings:
  - The engine is right 57.6% of the time.
  - Propagating levels through passive chains gives 58.9%.
  - No netlist-only feature separates them (conditional vertical rates are 0.34–0.64).
  - A geometric rule — vertical when the nearest attachment pins of the two nets are separated vertically — scores 78% on the official geometry.
  - Official horizontal non-rail parts bridge left–right 86–89% of the time.
- **Diodes:** the engine never draws them horizontal, yet 35% of the 498 official diodes are horizontal.

**Why the oracle's 43 wrong-horizontal R/C/L parts happen:**
- **One net has no level (25 parts).** Feedback RF1/CF1 and Miller Cm1 between VOUT and VFB in ag-2455, ag-2456, ag-2460, ag-2484, ag-2533 and ag-2334/ag-2580 (VOUT and the feedback node, named VFB, FB or fb). In i2n-1347: R14, R4, R5, R8, R19.
- **Neither net has a level (10).** amsnet-642 R1, R2, C1, C2 (the RC to the input pins, drawn as a zig-zag in the oracle picture); ag-1546 R1–R3; i2n-1347 R15.
- **Both nets on the same level (8).** ag-1211 / ag-1324 CO and CFLY; i2n-1347 R10, R11, C1.

**Measured effect.**
- Local wiring around each part (bends on wire chains ending at its pins), oracle arm:
  - Horizontal parts whose nets attach above and below (27 parts in 13 pairs): 2.07 bends and 0.59 wrap-arounds per part.
  - Vertical parts in the same kind of branch: 0.59 bends and 0.12 wraps per part.
  - Parts horizontal in the engine but vertical in the official: 1.70 bends per part, against 0.79 when both agree.
  - The rules arm shows the same gap: 3.00 against 1.70.
  - llm_direct: 0.23 bends per part and no wraps.
- `orient_inv`: the two-terminal axis is 0.070 of the oracle's 0.117 deficit (60%), which is about 0.009 DF-X directly.

**Counterfactual: official axis and polarity injected** (exact 30/30 in every arm):

| arm | ΔDF-X | wins / losses | bends | crossings | area | complex tier |
|---|---|---|---|---|---|---|
| oracle | +0.011 [+0.006, +0.018] | 16 / 0 | 31.9 → 30.5 (−4%) | 3.23 → 2.90 (−10%) | +1% | +0.020 DF-X, −5% bends, −12% crossings |
| rules | +0.037 [+0.013, +0.065] | 13 / 3 | −4% | −7% | +5% | +0.069 DF-X; row_ari +0.073 and tau_y +0.089, because vertical parts join the current-flow rows |
| prior | +0.020 | 12 / 4 | −1% | 9.57 → 7.87 (−18%) | −3% | +0.039 DF-X |

- One pacing change: oracle ag-1474 went from pitch rung 0 to rung 2.
- Biggest gains:
  - i2n-1347 oracle: bends 87 → 57, crossings 11 → 5, DF-X 0.616 → 0.699. In the rules arm its DF-X goes 0.285 → 0.520.
  - ag-1758 oracle: bends 15 → 7.
  - ag-2460 oracle: bends 65 → 59, crossings 10 → 6.
  - ag-2580 rules: DF-X 0.384 → 0.560.
  - amsnet-642 rules: DF-X 0.521 → 0.641.
- Losses:
  - ag-2533 oracle: bends 48 → 52; in the rules arm 76 → 106 (DF-X still +0.09).
  - ag-1758 rules: DF-X −0.061.

### Cause 2: polarity (which end is on top) of vertical parts
- **Same level graph.** Nets fed only through a passive get level 0, the supply's level.
- **Diodes are oriented anode-up** (`recognize._upper_lower` lines 48–49; `analyze_devices` line 123 flips them only on rails).
  - In i2n-1347 the zener D2 (anode n11, cathode VIN) creates an n11 → VIN edge, which puts VIN at level 1, below n4, n1 and n8 (level 0).
  - So R13, R17 and R9 are drawn with VIN at the bottom. These are the "wires wrap around R13/R17/R9" in the observed example.
  - R1 and R2 are also inverted (n15 is at level 3, while n2 and n5 sit at level 0), and so is R6: 6 of the 22 two-terminal parts in that pair are upside down.
  - VIN also is not recognised as a supply (`is_supply_by_name`), which overlaps with the supply/rails lens.
- **Full dev split, non-rail parts that both drawings stand vertical:** the engine puts the right end on top for resistors 140/397 (35%), capacitors 78/190 (41%), inductors 4/44 (9%) — worse than a coin flip. Rail-connected parts are 96% right. Propagating levels through passives raises the non-rail figures to 60% / 65% / 26%.
- `realize._optimize_flips` (snapshot line 640, HEAD 663) toggles transistors only. Adding a wire-length-based end-order flip for vertical passives was almost neutral (oracle −1% bends, `orient_inv` +0.002).

### Cause 3: the plan cannot carry two-terminal orientation
- `studio/draft.py:plan_from_drawing` lines 39–44 emits `orient` for transistors only.
- `tools.py` `PLAN_SCHEMA["orient"]` (line 135) allows only `{gate, flip_v}`.
- `draft.sanitize_plan` (line 109) drops any `orient` entry without `gate` L/R, so even a diode's `flip_v` cannot pass.
- `place.requested_flip_v` reaches only devices with an `_upper_lower` (diodes and sources), never R/C/L.
- The `ops.py` `orient` op (line 123) has the same limits, and no edit op rotates a part.
- As a result the oracle's two-terminal axis agreement is only 63% (complex 53%), even though its rows and columns come from the official drawing.

### Cause 4: sideways transistors become upside down (`plan_from_drawing` bug)
- `draft.py` lines 43–44 sets `flip_v = drain not in (None, normal)`. An official transistor drawn sideways (drain to the left or right) therefore gets `flip_v=True`, and the engine draws it upside down. Its gate side is also meaningless.
- 30 pairs: 17 transistors (15 PMOS, 2 NMOS) in 6 pairs: ag-1446, ag-1077, ar-2393, ct-013, ag-1211, ag-1324. The rules and prior arms draw them upright.
- Full dev split: 793 of 15,364 transistors (5.2%) in 314 pairs are sideways.
- Dropping those entries does not change the score (oracle ΔDF-X −0.004, n.s.), but it removes upside-down PMOS from oracle and draft drawings.

### Cause 5: transistor gate side (rules and prior arms)
- Gate side is wrong for 37% (163/442) in rules and 34% (152/442) in prior — the same as llm_direct (34%) and close to the official's 62% gate-left base rate. The oracle gets 0% wrong because the plan carries it.
- This is 0.200 of the rules arm's `orient_inv` deficit (about 0.025 DF-X).
- Drain direction is 96% conventional in the official drawings, matching the engine's default; the other 4% are sideways (cause 4).
- Blocks (6 subcircuit/opamp instances) have no orientation descriptor and are not measured.

### Proposed engine changes

**P1. Plan channel for two-terminal orientation** (largest gain, safe):
- Format: `orient[dev] = {"axis": "V"|"H", "first": "<net at the top (V) or left (H)>"}`. Net names rather than p/n roles, so it does not depend on how a drawing names the pins and an LLM can write it.
- Places to change:
  - `PLAN_SCHEMA` / `sanitize_plan`: validate per device kind; `first` must be one of the device's nets; sources take V only (there is no `_h` symbol).
  - `plan_from_drawing`: emit `{"axis", "first": net of od["first"]}` for res/cap/ind/diode/vsrc/isrc.
  - `analyze_devices`: a requested axis overrides the heuristic. V sets upper/lower so the part joins the rows and stacks; H allows diodes too (`diode_h` exists).
  - `realize`: for a horizontal part, honour `first` instead of the "put p toward its connections" heuristic (HEAD line ~149).
  - `ops` `orient` op, the adherence readback, and the house-rules text.
- Expected effect: the counterfactual numbers above (oracle +0.011, prior +0.020, rules up to +0.037 if the prior or LLM supplies the axis).
- Exactness risk: none observed in 90 runs; it changes geometry only, and the ladder still verifies.

**P2. Default house rule when the plan is silent** ("bridge2"):
- Rule:
  - Rail-connected parts stay vertical (94% official).
  - Non-rail R/C/L/diodes, after placement: horizontal only when they bridge two columns at their own row (both nearest attachments within half a row and on opposite sides). Otherwise vertical, with the higher-attaching net on top.
  - Then re-solve placement with those axes.
  - Apply only to circuits with more than 10 devices.
- Measured with the tier gate (exact 30/30 in all arms):

| arm | ΔDF-X | wins / losses | bends | crossings |
|---|---|---|---|---|
| rules | +0.013 | 9 / 6 | 52.3 → 47.8 (−9%) | 11.17 → 9.60 (−14%) |
| oracle | +0.004 | 13 / 2 | 31.9 → 30.1 (−6%) | 3.23 → 2.87 (−11%) |
| prior | +0.007 | 9 / 6 | 48.2 → 46.1 (−4%) | 9.57 → 9.57 (0%) |

- Complex tier, rules arm: +0.035 [+0.007, +0.064], bends −10%, crossings −18%.
- Against the `DEV_LOG` gate: the worst circuit-type mean is −0.018 (prior, reference_bias), within the 0.02 limit. Bends fall in all three arms, but prior crossings are flat, so the "bends and crossings go down" clause is not fully met. Worst single pairs: −0.061 (ag-1758 rules), −0.055 (ag-2580 oracle).
- Why not apply it to simple circuits: there the current rule matches 97% of axes, and this rule drops that to 74% (rules −0.034, prior −0.048). The engine puts horizontal parts in an extra row above their columns (`place.py` line 228), so a series part in a simple circuit looks like it sits in a vertical branch.
- The cleaner long-term fix is to have horizontal parts occupy the channel between the two columns they bridge; then the tier gate can go.
- Variants I measured and rejected:

| variant | result |
|---|---|
| everything vertical (allv2) | oracle simple −0.012, rules simple −0.080 |
| promote horizontal to vertical only (h2v2) | about 0 |
| port-aware bridging | worse in simple circuits |
| ungated geometric rule (geo) | oracle +0.003 |

**P3. Levels through passives**
- In `_net_levels` / `analyze_devices`: give levels to nets fed through R/L chains (for example harmonic interpolation between levelled nets and rails), and stop using reverse-biased diodes as level edges (cathode on a supply-like port, as with D2 in i2n-1347).
- On the full dev split this lifts non-rail polarity from 35% to 60%; axis accuracy is unchanged.
- This would fix R13/R17/R9 in i2n-1347. I did not run it in the engine.

**P4. Sideways transistors:** in `draft.py` line 44, emit no `flip_v` (and no gate) when the drain direction is left or right. No score gain, but no upside-down PMOS in oracle or draft drawings.

### Files
All in `<session scratch>/readability/`:
- `cf.py` — counterfactual harness and all variants
- `cf_runs.jsonl` — 30 pairs × 3 arms × variants
- `cf_summary.txt` — per-tier deltas with confidence intervals, from `analyze_cf.py`
- `census.py`, `census_rows.json` — the 30-pair census
- `reasons.py`, `reasons.json` — why each part got its axis
- `predictors.py`, `pred_rows.json` — netlist-only predictors on the full dev split
- `georule.py`, `geo_rows.json` — the geometric rule on official geometry
- `localbends.py`, `localbends.json`, `inbranch.py` — local bends and wraps
- `snap/n2s` — the engine snapshot used for every run

-----

## WIRING lens: why the engine draws more bends and crossings than the official drawings (30 dev pairs, dev split only)

Nothing in the repo was edited. All scratch files are in <session scratch>/readability/ (shared with other lens agents; cf.py, census.py, common.py and similar are not mine).

**Main answer:** router cost tuning is not the lever. Raising the bend cost from 4 to 8 or 12 removes only 3–4% of oracle bends (rules −8%) and adds crossings. Most of the gap is decided before routing:
- **Island concatenation** in placement turns complex drawings into long strips.
- **Port tails:** ports are drawn at the far edge of the drawing.
- **Wraps** come from upside-down or horizontal passives and from gates that face away from their connection.
- **Long multi-pin nets are wired** in the rules arm.
- **Tree shape:** pins join the net's wire tree with an L instead of a straight drop.

One combined set of fixes, tested on the oracle arm:
- bends 32.3 → 24.4 (−24%)
- crossings 3.4 → 2.2 (−35%)
- DF-X +0.108, CI [0.064, 0.157]; complex tier +0.224
- exact on 30/30
- LDO i2n-1347: 87 → 59 bends, 12 → 4 crossings (official 11 / 6), DF 0.614 → 0.751

### Method and limits
- **Classifier:** `wiring_lens.py` splits every same-net wire chain between pins, junctions and labels, then labels each bend and crossing with one cause (rules in the file docstring). Its bend total equals `drawcheck.bend_points` on all 150 drawings checked.
- **Causes:** rail, label, port tail, wrapO (a pin faces away from where its wire goes), wrapR (the router U-turns beside the pin's own device), detour (bends above the obstacle-free minimum), misalignment, and struct (minimum bends that remain).
- **Harness:** `exp.py` re-runs the engine (`realize_plan` ladder) from a copy of `src/` (`src_snap/`) on the 30 dev pairs. It does not do the xschem round trip.
  - It reproduces 36 of the 60 recorded runs exactly.
  - Aggregates are close: oracle 32.3 bends / 3.4 crossings / DF 0.739 (recorded 31.9 / 3.2 / 0.732); rules 53.2 / 12.2 / 0.524 (recorded 52.3 / 11.2 / 0.508).
  - Every effect below is paired against my own base run. CIs are bootstrap; n = 10 per tier, so treat tier numbers as indicative.
- **Repo drift during the run:** `realize.py` changed during the run, in block-symbol code only. Line numbers after line 63 have shifted by about +19; the logic cited below is unchanged.
- **Pair list:** `runs/r7/dev/llm_direct.jsonl` was emptied by another agent at 02:31, so the pair list is now read from my local copy `pairs.txt`.
- **Oracle-based variants are upper bounds:** `vpass_ref` and `rails_ref` read passive orientation and rail markers from the official drawing.

### Base decomposition (bends / crossings per pair)
| arm, tier | bends total | rail | label | port tail | wrapO | wrapR | detour | misalign | struct | crossings: port / wrap / detour / label / rail |
|---|---|---|---|---|---|---|---|---|---|---|
| official, complex | 24.3 | 3.0 | 7.8 | 0.1 | 0.6 | 0.4 | 1.3 | 0.0 | 11.1 | 1.9 total (struct 1.2) |
| oracle, complex | 57.2 | 0.9 | 4.8 | 14.3 | 5.1 | 1.0 | 8.6 | 0.5 | 22.0 | 6.0 total: 1.9 / 1.0 / 1.7 / 0.8 / 0.2 |
| rules, complex | 113.5 | 0.9 | 47.8 | 5.1 | 3.6 | 3.3 | 24.0 | 1.0 | 27.8 | 30.8 total: 0.8 / 2.6 / 5.4 / 20.3 / 1.4 |
| oracle, all tiers | 32.3 | 0.9 | 2.6 | 7.7 | 2.8 | 0.5 | 4.9 | 0.4 | 12.4 | 3.4 total (official 1.6) |
| rules, all tiers | 53.2 | 0.9 | 18.8 | 2.9 | 2.4 | 1.7 | 11.7 | 0.5 | 14.3 | 12.2 total |

How often each cause exceeds the official (pairs with excess / 30, excess bends per pair):
- **Oracle:** port tail 25/30, +7.5; detour 25/30, +4.0; struct 25/30, +5.8; wrapO 17/30, +2.2.
- **Rules:** label 14/30, +15.6 (9 of 10 complex pairs); detour 26/30, +10.8; struct 25/30, +7.7.
- **Rules, complex crossings:** about 66% are on nets the official draws with labels.

### Causes

**1. Island concatenation (placement root cause behind port tails, detours and gate wraps).**
- *Where:* `place.py:place`, lines 547–600 (snapshot numbering). Label nets cut the circuit into islands; each island is placed with its own sub-plan and then offset left to right. The plan's columns across islands are discarded.
- *How often:* 13/30 oracle placements are split (9/10 complex, 9.4 islands on average). Examples:
  - ag-1324: 19 islands, drawn as a 27 × 4 slot strip.
  - ag-2456: XMD2 has plan column 14 of 15 but lands in engine column 4 of 25.
- *Fix (cheap):* skip the island split when the plan has rows/cols (or place islands at their plan coordinates). Keep it for plan-free plans.
- *Measured (variant `noisl`):*
  - **Oracle:** bends −3.1 (complex −6.2), crossings −0.4 (complex −1.0), wire length −14%. DF-X +0.089, CI [0.047, 0.137]; complex +0.177; tau and ARI terms +0.10 to +0.22. Exact 30/30, no extra rung.
  - **Rules alone:** worse (bends +3.1, crossings +2.8), so the split must stay for plan-free plans unless labels are added (see 3).

**2. Port tails (a cause I added to your list).**
- *Where:* `realize.py:_place_port_side` (505–547) puts the port glyph beyond the device extent on the requested side, at the anchor pin's row, with no limit on the tail length. `place.py` ignores `port_side` (only carried at 417; the port cost at 309–322 uses name classes only).
- *Measured on the drawings:*
  - Official: 145 port tails, median 0.43 pitch, none longer than 3 pitch, 6 bends in total.
  - Oracle: 23 of 100 tails are longer than 3 pitch (up to 24.6: ag-2456 VB5, ag-2455 VB2, ag-2533 VREF); 237 bends; 78% of tails bent.
- *Effect:* port tails are 24% of oracle bends and 26% of oracle crossings (complex 1.9 of 6.0).
- *Experiments:*
  - Dropping `port_side` (`no_ps`) is the ceiling: bends −5.4 (−17%), crossings −1.3 (−38%), but DF −0.034 (port_side term −0.19). Sides must be kept.
  - Keeping only the ports the metric scores (`ps_band`; 21 of 141 plan entries are ports the official draws inside the device extent): little change, −0.5 bends.
  - Preferring longer straight port stubs over short jogs (`portstraight`): worse, +1.4 bends and +1.0 crossings in rules. Reject.
- *Fix (medium):* add a CP-SAT term pulling the port net's outermost device to the requested side. Cap the tail: beyond about 3 pitch, put the port or a name label at the pin.
- *Risk:* none to exactness; port_side DF only if the cap is used.

**3. Long multi-pin nets that the official draws with labels (e).**
- Rules arm: +15.6 bends and +7.2 crossings per pair; complex +40 bends and +20 crossings.
- `autolab4` (label every non-port net with 4 or more devices): bends −56%, crossings −90%, but DF −0.042 (medium −0.114). The labels cut the circuit into islands, and the tau/ARI terms fall by 0.15 to 0.27.
- **`autolab4_noisl` (same labels, one placement):**
  - bends 53.2 → 32.0 (−40%), crossings 12.2 → 3.5 (−71%), wire length −40%
  - DF +0.008, n.s.; complex +0.043, CI [0.016, 0.070]; medium −0.012, n.s.
  - label_f1 +0.083; exact 30/30
- *Fix (cheap):* this pairing (label policy plus no island split) is the biggest win for the rules and prior arms. Tune the threshold for the medium tier.

**4. Router detours (c).**
- Excess: oracle +4.0 bends per pair (complex +7.3), crossings +0.6; rules +10.8, crossings +2.0. Affects 130 oracle nets and 230 rules nets.
- What blocks the minimum-bend path (`detour_why.py`):

  | blocker | oracle (265 detour bends) | rules (654) |
  |---|---|---|
  | another device in the way | 101 (38%) | 228 (35%) |
  | nothing visible in the final drawing (tree order, text boxes, reserved pin exits) | 87 (33%) | 83 (13%) |
  | crossing avoidance | 43 (16%) | 124 (19%) |
  | collinear overlap with another net | 22 (8%) | 214 (33%) |

- Router knobs:
  - `bend8`: oracle −0.9 bends, +0.1 crossings; rules −3.4 bends, +0.4 crossings.
  - `bend12`: oracle −1.3 bends; rules −4.2 bends, +1.2 crossings.
  - Adding bends to the rip-up quality key (`bendq`): about 0.
- *Where:* `route.py` Router line 45 (bend cost 4, cross cost 10), `search` line 152, `_quality` line 293 (no bends), rip-up and reroute 299–345.
- *Recommendation:* do not tune these costs; most detours go away only with placement changes.

**5. Tree topology: pins join with an L instead of a straight drop (struct).**
- Excess: oracle +5.8 bends per pair (complex +10.9); rules +7.7 (complex +16.7).
- Straight drops (pin-to-junction chains with 0 bends) on complex pairs: official 84%, oracle 65%, rules 49%.
- Breakdown of bent drops versus the official:
  - drain/source Z-jogs with 2 bends: 42 vs about 0
  - horizontal passives: 39 vs 7
  - gate drops with 3 bends: 13 vs 2
- *Where:* `route.py:_route_net` lines 235–256 starts the tree at the terminal nearest the centroid and grows nearest-first.
- *Prototypes:*
  - Extreme-first ordering (`extreme`): oracle −1.0 bends, crossings −0.5 (complex −1.3, −22%), wire length +6%; rules −4.4 bends.
  - Straight-trunk-first (`trunk`): −1.2 bends.
  - With no islands (`noisl_trunk`): −4.3 bends overall, −8.7 complex.
- *Fix (medium–high):* a real fix needs channel trunks plus placement that lines pins up under the trunk.

**6. Wraps (a).**
- Excess: wrapO +2.2 bends per pair (oracle, 17/30 pairs), wrapR +0.3; rules +1.8 / +1.5. Wrap crossings: oracle +0.4, rules +1.0.
- Oracle wrap bends: gate/base 50, passive 45, channel 20. Gate wraps fall to 31 with `noisl`; passive wraps fall to 19 with `vpass_ref`.
- LDO root cause (i2n-1347):
  - VIN is not a rail, and the zener D2 (cathode on VIN) makes `_net_levels` (`place.py` 65–90) put VIN below n1, n8 and n4. R17, R9 and R13 are therefore drawn upside down, with VIN at the bottom pin.
  - n1 (R17.n → Q8.e) and n8 (R9.n → Q9.e) each loop with 4 bends.
  - R14 is horizontal because n17 has no level: `analyze_devices` (109–145, horizontal fallback at 142) only levels nets through transistor and diode edges.
- Passive axis versus the official: 52 of 129 passives mismatch (46 are vertical in the official but horizontal in the engine), in 16 pairs.
- *Root cause in the plan:* `studio/draft.py:plan_from_drawing` (24–56) gives orientation only for transistors.
- *Measured:*
  - `vpass_ref` (passive axis and upper net taken from the official): bends −1.4, crossings −0.4, DF +0.012 (orient_inv +0.073, 16 pairs better); rules DF +0.027.
  - My level-propagation heuristic (`vpass_heur`) gives DF −0.004: not good enough.
- *Fix (cheap):* the plan carries passive axis and upper net, and `analyze_devices` honours them.
- I would not add a router rule that forbids wraps: they are mostly forced by orientation, and forbidding them would push nets into failures and the label fallback.

**7. Rails (d).**
- Only 2 of 30 officials draw a non-name net with power markers: i2n-1347 VIN (8 bends, 2 crossings in oracle; 14 crossings in rules) and i2n-1732 Vbat (10 bends, 4 crossings).
- *Where:* `engine7.realize_plan` (lines 49–57) recognises rails by name only. `netlist.rail_context` and the round-2 "rails" intent exist but are unused.
- *Measured:*
  - `rails_ref`: LDO oracle 87 → 74 bends, 12 → 7 crossings, DF +0.038.
  - Structural heuristic `rails_heur` (declared port, not an output, at least 3 pins, no gate/base pin, no bottom channel terminal, at least 2 top channel terminals) on the rules arm: crossings −4.2 (−34%; complex −12.5, −41%), DF +0.017 (complex +0.051, CI [0.027, 0.075]).
  - The same heuristic on the oracle arm: crossings −0.6, bends +1.9, DF −0.011. AnalogGenie officials draw VIN as a wired port net.
- *Fix (cheap):* turn it on for plan-free arms; use a plan "rails" key for plan arms.

**8. Misalignment (b).**
- Small: +0.1 to +0.2 bends per pair, 19 oracle nets (for example amsnet-642 n8/n9 R–C, ag-1446 n2).
- A CP-SAT pin-alignment term is a low priority: at most about 1.5 bends per pair, counting the drain Z-jogs.

### Ranked changes
1. **No island split when the plan has rows/cols.** Cheap. Oracle DF +0.089, −10% bends.
2. **Plan-free arms: label policy for long nets together with no island split.** Cheap. Rules −40% bends, −71% crossings, DF n.s.
3. **Port-side placement term plus a tail cap.** Medium. Up to −17% bends and −38% crossings (oracle ceiling).
4. **Passive axis and upper net in the plan.** Cheap. −4% bends, DF +0.012.
5. **Supply-like rails.** Cheap. Rules −34% crossings, DF +0.017.
6. **Trunk-aware Steiner routing.** Medium–high. The prototypes gave −3% to −8%.
7. Router cost tuning and a wrap-forbidding escape rule: not recommended.

Exactness stayed 30/30 in every variant.

Everything is in <session scratch>/readability/:
- `wiring_lens.py` — the classifier
- `exp.py` — the variants and harness
- `exp/<variant>__<arms>.jsonl` — per-run results; saved drawings in `exp/<variant>/`
- `cmp.py`, `terms.py`, `lens_saved.py` — comparison and summaries
- `detour_why.py` — detour blockers
- `breakdown.py` — pin-drop breakdown


-----

## Spacing and compactness: why the engine drawings are 1.5–2.3× larger than the official ones, and what to change

The extra space comes from four places, in this order: (1) every slot gets the same 160×140 px pitch regardless of what it holds; (2) about half the slots in the oracle grid are empty; (3) islands are laid out in one horizontal strip; (4) a column of name-joined port pins sits 8 grid steps left of the drawing.

**Main recommendation:** add a compaction pass after routing, in `engine7.realize_plan` once an exact rung is found, and re-run the existing verification afterwards. In my tests this kept exactness at 30/30 for every arm and variant, and the full xschem gate passed every compacted drawing. It cuts oracle area by 26–49% and wire length by 17–20% (depending on the variant), with no DF-X loss for the safe variant.

A uniformly smaller pitch is the wrong fix: it made routing much worse (numbers below).

### How it was measured
- **Pairs:** the 30 dev pairs, 10 per tier. "Official" is `reference.json`.
- **Engine drawings:** the saved runs, plus re-runs in scratch from a snapshot of src at e684775d. The re-run reproduces the logged oracle numbers: DF-X 0.735, bends 32.1, crossings 3.3, against 0.732 / 31.9 / 3.2 in `DEV_LOG.md`.
- **llm_direct:** these are the round-6-rules files as they were at 02:07. Another agent has since moved them to `runs/r7/dev/_superseded_r6rules/` and truncated `llm_direct.jsonl`.
- **Normalisation:** the official symbols are smaller (median device size s = 40) than xschem's (s = 60). So area and length are divided by s² and s.

**Medians, all 30 pairs (simple / medium / complex)**

| | official | llm_direct | oracle | prior | rules |
|---|---|---|---|---|---|
| ink-box area per device (s²) | 6.3 (5.7 / 6.6 / 7.3) | 8.1 (5.8 / 8.2 / 15.1) | 14.4 (9.7 / 13.9 / 17.1) | 9.8 | 8.4 (6.0 / 7.9 / 8.8) |
| wire length per device (s) | 3.66 (3.0 / 4.1 / 3.9) | 3.83 | 4.84 (3.6 / 5.3 / 5.8) | 5.60 | 5.51 (3.2 / 5.5 / 7.4) |
| nearest-neighbour pitch (s) | 1.71 | 2.11 | 2.35 | 2.33 | 2.33 |
| share of height with no device | 0.27 | 0.40 | 0.52 | 0.50 | 0.50 |
| strip (aspect) ratio | 1.37 (complex 1.83) | 1.89 | 2.07 (complex **5.0**) | 2.48 | 1.82 |
| utilisation U | 0.365 | 0.146 | 0.084 | 0.129 | 0.158 |

Wire detours are not the cause of the extra wire length. Signal-net wire length divided by the pins' spanning tree is 1.17 for the official drawings, 1.16 for oracle and 1.27 for rules. The excess comes from the pitch, and for rules/prior also from placement order.

### Causes, ranked

**1. One worst-case pitch for every slot.**
- **Code:** `realize.py:23` (`PX, PY = 160, 140`), `realize.py:120-121` (`xc = OX + col*px_`, `top = OY + row*py_`), `engine7.py:24` (`PITCH_LADDER` rung 0).
- **How big:** in all 90 engine drawings, every row gap is exactly 2.33 s and every column gap 2.67 s. The official drawings vary: row gaps have a median of 1.44–1.50 s (IQR 1.0–1.85), column gaps 1.27–1.92 s.
- **Unused room:** device plus name text needs about 76 px of each 160 px column and 58 px of each 140 px row.
- **Tracks actually used:**

| arm | vertical tracks per column channel | horizontal tracks per row channel |
|---|---|---|
| oracle | 1.0 of 7.4 free | 2.4 of 7.3 free |
| rules | 2.3 of 7.2 | 3.7 of 7.0 (complex 6.0 of 6.9) |

- **Example:** i2n-1347 with the oracle plan uses 23.5 s² and 8.8 s of wire per device, against 5.7 and 4.2 for the official drawing.

**2. Empty slots in the grid** (this is the cost of cause 1 multiplied by the grid size).
- Occupancy is devices ÷ (rows × columns). For oracle it is 0.49 (simple 0.65, medium 0.45, complex 0.38, about 64 empty slots per complex drawing). For rules it is 0.81.
- Every empty slot costs a full 160×140 cell. Removing whole empty grid lines cannot reclaim them; the constraint-based compaction (variant cgb below) can.
- There are no empty plan rows or columns: 0 of 90 drawings, because `place.py:407-411` already removes them.

**3. Islands placed in one horizontal strip.**
- **Code:** `place.py:place` lines 562-597 (`merged.col[d] = pk.col[d] + off`, `off += pk.n_cols`, and rows taken per island at line 586).
- **Oracle:** 13/30 pairs have more than one island (medium 4/10, complex 9/10, mean 9.4 islands, maximum 19 on ag-1324). The islands come from the official label nets, about 6.2 per complex pair.
- **Rules/prior:** 6/30 pairs, at most 4 islands.
- **Effect:** the oracle complex strip ratio is 5.0 against 1.83 official.
- **Example:** ag-1324. The official stacks its islands in 2 bands (8×20 rows × columns); the engine gives one 4×27 strip.

**4. Name-joined port column far to the left.**
- **Code:** `engine7.ensure_ports`, lines 149 and 171, put pins at `x0 - 8*g`.
- **How often:** 84 of 90 engine drawings. It adds a median of about 12% to the width (maximum 35%) and matters most in the simple tier. Port glyphs take 13% / 7% / 4% of the oracle ink box by tier.

**5. Pitch ladder rung — minor.**
- Only 3 of 90 logged drawings ran above rung 0: ag-1474 rules and prior at rung 2 (240×200, 2.1× the cell area) and ag-2455 oracle at rung 1.
- ar-510 was at rung 5 in all arms in the logged runs, but is at rung 0 at e684775d.
- Compaction removes this slack anyway: on ag-2455 the grid-line removal took out 134 vertical grid lines.

**6. Text reservation does not match where xschem prints text.**
- `realize._label_box` (`realize.py:395`) reserves MOS/BJT names at y+22..38. The house symbols print the name at (44, 2).
- For horizontal R/C it reserves the name at y−16..−2; the symbol prints it at y−30.
- The value text is never reserved (`@value` sits at y+22 for horizontal parts, at (24,16) for vertical ones; see `io/xschem.py:350-398`).
- Using an approximate model of the house-symbol text, base drawings already have wires through text in oracle 8/30 pairs (19 hits) and rules 9/30 (17 hits).
- This matters for compaction: compacting i2n-1347 without the real text boxes created 10 new hits; with them, 0 were added in every compaction I ran.

**Related causes owned by other lenses:**
- 46 of the 103 passives the official draws vertically are drawn horizontally by the engine with the oracle plan (rules 41); llm_direct does this for only 6.
- VIN is not treated as a supply (`netlist.is_supply_by_name`), so it is drawn as a long wire tree. On i2n-1347 rules, the VIN wire is 2990 px against a 2160 px spanning tree.

### Counterfactuals (deltas against each arm's re-run; median area and wire-length ratios)

Variants:
- **gl1:** after routing, remove every whole grid line that touches no device, text, wire vertex or perpendicular wire, keeping one free line per gap.
- **cgb:** after routing, 1-D constraint-graph compaction on x then y. Slot columns and rows stay glued together, their centres stay at least 80 px apart, ports stay outside the device extent, real text boxes are obstacles, shifts are whole grid steps.
- **isl:** islands arranged in 2-D bands by the plan's rows (oracle); arms without a plan use shelf packing.
- **p120:** extra pitch rungs (120,100) and (140,120) in front of the current ladder.

| arm / variant | engine exact | area | wire | DF-X change (worst pair) | bends / crossings |
|---|---|---|---|---|---|
| oracle gl1 | 30/30 | ×0.74 | ×0.83 | +0.004 (0.000) | unchanged |
| oracle cgb | 30/30 | ×0.51 (7.4 s²) | ×0.80 (3.95 s) | −0.001 (−0.060) | unchanged |
| oracle isl | 30/30 | ×1.00 | complex ×0.98 | +0.043 (0.000); medium +0.050, complex +0.079 | 31.6 / 3.3 |
| oracle isl_gl1 | 30/30 | ×0.73 | ×0.79 | +0.047 (0.000) | 31.6 / 3.3 |
| oracle isl_cgb | 30/30 | 7.4 s² | 3.86 s | +0.042 (−0.060) | 31.6 / 3.3 |
| oracle p120 | 30/30 (8 fell back to a later rung) | ×0.68 | ×1.00 | **−0.014 (−0.083)**; complex −0.032 | **46.6 / 7.1**; complex 93 / 15.8 |
| rules gl1 / cgb | 30/30 | ×0.86 / ×0.66 | ×0.93 / ×0.83 | ±0.002 (−0.021 / −0.013) | unchanged |
| prior gl1 / cgb | 30/30 | ×0.83 / ×0.62 | ×0.91 / ×0.81 | ±0.002 (−0.025 / −0.018) | unchanged |
| rules / prior isl (shelf) | 30/30 | – | – | **−0.015 / −0.009** (−0.179 / −0.111) | – |

- With isl + cgb the oracle drawings are 7.4 s² and 3.86 s per device: about as compact as llm_direct (8.1 / 3.83) and close to the official (6.3 / 3.66).
- ag-1324 oracle with isl: DF-X 0.497 → 0.684, wire 4.8 → 3.0, bends 66 → 53.
- i2n-1347 oracle with cgb: area 23.5 → 9.6, wire 8.8 → 6.2, DF-X 0.616 → 0.615, same 87 bends and 11 crossings.
- **xschem gate:** every compacted drawing was deliverable. That is oracle base, gl1, cgb and isl_gl1 at 30/30 and isl_cgb 13/13 (the multi-island pairs), and rules and prior base, gl1 and cgb at 30/30.
  - gl1 findings are identical to the base drawings.
  - cgb adds close_dots warnings (oracle 13 → 37, rules 19 → 37, prior 23 → 47) and some jogs (+4 to +16 per 30 drawings).

### Proposed engine changes

1. **Compaction after routing** in `engine7.realize_plan`, after the ladder and before `dr = from_schematic(sch, c)` at `engine7.py:89`. Run it on `sch`, re-run `ok(sch)`, and keep the uncompacted drawing if the check fails.
   - Ship gl1 first: no DF-X risk and identical findings.
   - Then cgb, but solve it as minimum total wire length (CP-SAT over the same difference constraints) instead of pushing everything as far left/up as it will go.
     - My cgb implementation pushes every element as far left/up as possible, so loose elements like ports drift. That caused the worst DF-X cases: i2n-1732 port_side 1.0 → 0.5, and column clusters merging on ct-013 and amsnet-607. Minimising wire length should avoid this.
     - Add a 20 px minimum between junction dots, and a minimum length for a run between two bends, to stop the new close_dots and jogs.
   - **Exactness risk:** none by construction (order is preserved wherever elements can meet), and the verification re-check stays as a guard.
2. **Islands in 2-D bands** in `place.py:place`, but only when the plan carries rows (oracle, LLM drafts). Do not use shelf packing for rules/prior: it lowered their DF-X. No exactness risk; this only changes placement and the ladder still verifies it.
3. **Fix `_label_box`** so it uses the house-symbol text positions, including value text. This is a prerequisite for any denser layout.
4. **Move the name-joined port column** in `ensure_ports` closer, to about `x0 - 3*g` with a free-space check, or into the free top-left corner.
5. **Do not shrink rung 0 of `PITCH_LADDER`** (the p120 evidence above).

Line numbers are at e684775d. Since then `engine7.py` (a new `pin` mode) and `realize.py` (5 lines) have changed; `place.py` has not.

One housekeeping note: the readability scratch folder is shared with other lens agents, and my early `readability/agg.py` overwrote a file of that name that already existed. Everything of mine is now under `readability/spacing/`.

Files are in `<session scratch>/readability/spacing/`:
- `compact.py` (gl), `compact2.py` (cg)
- `exp_spacing.py`, `exp4.py`, `sum_exp.py`
- `measure.py`, `grid_facts.py`, `gaps.py`, `gate_check.py`
- results: `measure.json`, `exp_oracle_all.jsonl`, `exp4_rules.jsonl`, `exp4_prior.jsonl`, `gate_*.jsonl`
- rendered examples in `img/`: `oracle_i2n-1347_{gl1,cgb}.png`, `oracle_ag-1324_{base,isl_gl1}.png`, `ag-1324_official.png`

-----

## Labels, rails and ports: findings (30 dev probe pairs, 10 per tier; dev split only)

I edited nothing in the repo; `git status` is clean. Scratch work is in `<session scratch>/readability/`.

**Setup**
- **Data.** The 30-pair llm_direct run that the DEV_LOG numbers come from is now in `runs/r7/dev/_superseded_r6rules/`. `runs/r7/dev/llm_direct/` holds a partial re-run with only 5 records, so I used the superseded run. Dev-wide statistics use every manifest pair with `split=='dev'` and `reference=='exact'` (2,499 pairs). I opened no val or test pair.
- **Engine runs.** They use a `git archive` snapshot of HEAD b61583f9, so other agents' edits cannot leak in.
  - My code copies `realize_plan`'s exactness ladder so it can run on a given placement. Drawings are scored with `F.score` and the identity map, without the xschem round trip.
  - The re-runs reproduce the recorded arm means: rules DF-X 0.526 vs 0.508 recorded, bends 53.5 vs 52.3; oracle 0.746 vs 0.736, bends 30.5 vs 30.0.
  - CP-SAT under a time limit gives about ±0.08 DF-X per complex pair between identical runs. Where possible I therefore compare a policy against the **same placement** without it.

### 1. No signal-net label policy in the engine (biggest lever)
- **How often.** The official drawings label 78 signal nets in 15 of 30 pairs: 1, 15 and 62 nets in simple, medium and complex.
  - The rules engine draws 72 of them as wires, prior 71, oracle 9.
  - Dev-wide, the official labels 3.6% / 12.8% / 27.1% of multi-pin signal nets per tier (235 / 684 / 1,098 nets). The engine's only automatic labels (island bridges) recover 0% / 7% / 8% of them.
- **Label F1** (DF-X `label_f1`, simple/medium/complex/all):

  | arm | simple | medium | complex | all | non-rail nets only |
  |---|---|---|---|---|---|
  | rules | 0.50 | 0.48 | 0.33 | 0.44 | 0.11 |
  | prior | 0.50 | 0.48 | 0.35 | 0.44 | 0.13 |
  | oracle | 0.53 | 0.69 | 0.85 | 0.69 | 0.88 |
  | llm_direct | 0.48 | 0.49 | 0.62 | 0.53 | 0.51 |
  | elk | 0.50 | 0.44 | 0.27 | 0.40 | – |

  - What rules misses, by class: other 47, bias 16, out 4, in 2, clk 2.
  - llm_direct over-labels: 38 false positives on internal nets.
- **Effect.** The 72 missed nets are 19% of rules' nets but carry 36% of its bends (561 of 1,568) and 39% of its crossings (130 of 335).
  - Complex tier: 45% of bends and 44% of crossings; medium: 25% and 22%.
  - Per net: 7.8 bends, 3.6 crossings, wire length 9.4 pitches. Other wired nets average 3.1, 1.3 and 3.2.
- **Worst examples (rules):** ag-2455 VT (fan-out 7, 22 bends, 16 crossings), ag-2455 VIN (14 / 17 / 11), ag-1324 VS (19 bends), ag-2460 VC, ag-1077 fp and fn.
- **What predicts the official choice.** Fan-out ≥ 4 with span ≥ 4 pitches: 60 of 96 nets labelled. Span < 2 pitches: 1 of 182.
  - Against the official decisions, on rules' own drawings, the rule "rate(class|fan-out) ≥ 0.2 **and** span after placement ≥ 4 slots" scores P 0.89 / R 0.64.
  - Using `learned_conventions` rate ≥ 0.5 alone (what `brief.propose` does) scores P 0.67 / R 0.60. Dev-wide that rule gets F1 0.51 / 0.57 / 0.65 per tier.
- **Code.**
  - `scripts/r7/run7.py:make_plan` L55-63: rules plan is `{}`, prior plan has relations only.
  - `engine7.py:realize_plan` L65: label nets = plan ∪ `auto_labels`.
  - `place.py:island_split` L497-529: auto-labels only in/bias/clk nets that bridge islands, L521.
  - `brief.py:propose` L1315-1328: has the conventions policy, but it is used only for the studio's LLM proposal.
- **Proposed change.** Decide labels in `engine7`/`realize` **after placement**, from `pl.row`/`pl.col`: label a non-rail net when rate(class|fan-out) ≥ 0.2 and its span (Δcol + Δrow over its devices) ≥ 4.
  - Measured on the same placement, all 30 pairs: exact 30/30; bends 53.5 → 35.8 (−33%); crossings 12.3 → 4.9 (−60%); label F1 0.43 → 0.59; DF-X +0.02 (11 wins / 2 losses); area per device −4%.
  - Complex: bends 113.5 → 67.3, crossings 30.8 → 10.6, label F1 0.32 → 0.67, DF-X 0.35 → 0.39 (8/1). Medium: bends 36.4 → 29.4, DF-X +0.02.
  - Example ag-2455: 177 → 45 bends, 67 → 5 crossings, DF-X +0.10. ag-1077: 59 → 22 bends, 17 → 3 crossings.
  - Losses: i2n-1732 −0.042 (one false-positive label), ag-2533 −0.001. 9 requested label nets rolled back because their all-or-nothing label placement failed.
- **Risk to exactness: low.** It reuses the existing label path, and the gate checks it.

### 2. Plan label nets are applied before placement as island cuts, which breaks the arrangement
- **Mechanism.** `place.py` L518 (`cut = set(label_nets)`) splits the circuit into islands, and L566-593 lays them out left to right (`off += pk.n_cols`).
- **How often.** With the official label nets, 13 of 30 pairs split further: ag-2455 1 → 18 islands, ag-1324 1 → 19, ag-2456 3 → 18, ag-2460 1 → 13.
- **Effect (oracle).** Applying the same official label nets after placement instead of before:
  - DF-X 0.74 → 0.82 (12/1); complex 0.62 → 0.79 (tau_x_abs +0.41, row_ari +0.31); medium 0.75 → 0.82.
  - Bends 32.4 → 29.3, crossings 3.4 → 2.9, label F1 0.69 → 0.70, exact 30/30.
  - The pre-placement conventions variant (`rules_conv`) shows the same harm: DF-X −0.01 (7/8), area +6%, versus +0.02 and −4% for the post-placement variant.
- **Who is affected.** Pinned placement (`pinplace`, L313) skips islands, so pinned oracle and draft plans are safe. Every non-pinned plan carrying `label_nets` is hit, including `propose()` output.
- **Proposed change.** Keep label nets out of `island_split` when the plan has rows/cols or relations. Apply them only in `realize`. Risk: none to exactness.

### 3. Supply-like ports not named as rails (VIN of regulators/LDOs, Vbat, +5V, V+/V-, VS, VCo…)
- **How often (dev-wide).** 86 declared ports carry an official power/ground marker without a rail name. `classify_port` puts them in other (49), bias (21) or in (16); none is treated as a rail.
  - Names: VIN/Vin 15, VB/VBB/VBIAS 12, SUB 5, Vbat 4, numeric voltages about 20.
  - LDO families add many more: the official draws VIN as a full-width top rail line (rail run ≥ 0.9 of the width) with one port.
- **In the probe.** 6 of 30 pairs, and **5 of the 10 complex pairs**: ag-2455, ag-2456, ag-2460, ag-2484 (VIN feeds 14 PMOS sources; VDD reaches bulks only), i2n-1347 (CW7800, VIN), and medium i2n-1732 (Vbat).
- **How the engine draws them.** Either as a long wire tree or, when VIN bridges islands, as one net label per pin (because `classify_port('VIN')` is 'in').
  - Wire-tree examples: rules ag-2455 VIN 17 bends / 11 crossings; ag-2460 18/10; i2n-1347 17/7; i2n-1732 8/6.
  - Per-pin labels: ag-2456 and ag-2484 get 14 labels each.
  - The official uses 1-3 bends and 0 crossings. Devices on VIN also get no top-row cost.
- **Detector I tested.** A net is supply-like if it is a declared port, never a gate/base, every transistor terminal on it is an upper terminal, no passive ties it to a named rail, it is not an 'out'-class name, and the deck has no named supply on a non-bulk pin.
  - Dev-wide it fires on 76 nets in 70 pairs. 62 (82%) are drawn as rails in the official (28 with a marker, 34 with a rail line ≥ 50% of the width at top/bottom), plus 5 full-width mid-sheet lines.
  - About 9 clear false positives: IO_PIN, X/Y, PWROK, Vi…
  - Recall against the 86 marker nets is 28/86. A narrow name list (VBAT, VCORE, VLINE, V+/V-, VEE\d, ±NN V) catches 35 more, but a broad regex is noisy (precision 0.24).
- **Code.** `netlist.py` L39-40 and `is_supply_by_name` L138-140; `engine7` L59; `realize` L109 and L186; `place.analyze_devices` L109-145, `_net_levels` L84-90, W_RAIL L255-257, HPWL exclusion L285-290, `island_split` L521.
  - `rail_context` (`netlist.py` L124) exists, but only round-2 `agent.py` uses it.
  - `draft.plan_from_drawing` has no `rails` key, so even the oracle plan cannot say "VIN is a supply".
- **Proposed change.** Add a plan key `rails: {supply, ground}`; `realize_plan` wraps placement and realisation in `rail_context`, with the detector as default.

  | 22 supply-like pairs | exact | DF-X | bends | crossings | port_side | label F1 |
  |---|---|---|---|---|---|---|
  | rules → rules + rails | 22/22 | 0.45 → 0.52 (17/5) | 70.7 → 56.0 | 18.4 → 10.5 | 0.48 → 0.64 | 0.65 → 0.47 |
  | rules → rules + rails + post-placement labels | 22/22 | 0.45 → 0.53 (18/4) | 70.7 → 42.7 | 18.4 → 6.0 | – | – |
  | oracle → oracle + rails | 22/22 | 0.80 → 0.76 (9/13) | 40.6 → 38.9 | – | – | 0.94 → 0.66 (−0.21) |

  - With rails alone, tau_x +0.18 and row_ari +0.13. Combined with labels, complex goes 0.34 → 0.44 (8/0), bends 136 → 81, crossings 43 → 13.
  - The label-F1 drop has one cause: the new per-pin markers make VIN multi-piece, while the official draws a single rail line (see 4).
  - For the oracle, the rail costs also pull the plan's rows: row_ari −0.09.
- **Conclusions.**
  - Apply the rail's placement costs only when the plan has no rows.
  - Draw supply-like rails in rail-line style.
  - Example i2n-1347 with the oracle plan: DF-X 0.614 → 0.652, bends 87 → 74, crossings 12 → 7. R13, R17 and R9 now stand vertically under VIN markers (`png_oracle_rail_i2n-1347.png`).
  - Risk: low to exactness (connected by name, exact 44/44). The false positives can hurt fidelity: i2n-1232 IO_PIN DF-X 0.40 → 0.18.

### 4. Rails are always one marker per pin; the official mostly draws supplies as one wired piece
- **Dev-wide (official).** Supply nets are single-piece in 85% / 64% / 48% of cases by tier; ground only 27% / 17% / 12%. The learned-conventions label rate for rail_supply is 0.275.
- **Engine.** A rail net is single-piece only when it has one pin: 13% of rail nets in the probe, versus 40% in the official.
- **Effect on label F1.** Rails are inside `label_f1` (`drawing.label_nets` L261-267). In every engine arm, 14 of 44 rail decisions are false positives, including 10 of 18 supply nets.
  - If rails matched the official: rules label F1 0.44 → 0.59 and DF-X +0.019; oracle 0.69 → 0.93 and DF-X +0.028 (simple +0.043, medium +0.032, complex +0.008).
  - This is why the oracle's label F1 is 0.69 while its non-rail F1 is 0.88.
- **Feasibility.** Official single-piece supplies are mostly a short wire plus one marker (10 of 12), not full-width lines. In the engine drawings, those supplies already have their pins in one row in 10/10 (rules) and 9/10 (oracle) cases.
  - A naive rail line 2 grid above the pins would cross 7-8 other-net segments over 13-14 nets, so it must be reserved before routing.
- **Granularity.** The engine also labels every pin: 5.2 labels per shared signal label net versus the official's 2.2, and 7.3 markers per rail net versus 5.3. Complex drawings average 31.4 labels against 15.3 official.
- **Code.** `realize.py` L186-189 and L195-228 (marker per rail pin), `_place_rail` L448-486; per-pin labels L272-295.
- **Proposed changes.**
  - (a) For supply nets, named or detected, whose pins share a row: one horizontal rail segment reserved before routing, with one marker or port at an end. Keep ground as per-device markers, which matches the official 73-89% rate.
  - (b) Label per cluster: join adjacent pins of a label or rail net by a short wire and put one label per cluster.
  - Expected: rail label decisions follow the official; DF-X up to +0.02/+0.03; about +2 bends per supply net; labels about −50%.
  - Risk: medium. A wire end landing on the rail line joins nets in xschem, so the rail must enter router occupancy. The exactness gate catches mistakes.

### 5. Port placement
- **Side agreement** (DF-X port_side): rules 0.53 (0.65 / 0.56 / 0.44), prior 0.60, oracle 0.88, llm_direct 0.68.
  - Rules by class: bias 0.26, in 0.33, other 0.39, out 0.54; rails 0.95-0.97.
  - 24% of rules' signal ports sit in the interior, against 15% official.
- **Floating ports.** The official draws every port wired to its net (145/145).
  - Oracle: 45 of 144 signal ports float, joined only by name, in 21 of 30 pairs.
    - 28 come from `port_side` requests: `realize._place_port_side` (L529-571) puts the port beyond the device extent, the route fails, and the terminal is left unresolved (L307-333). Example: ag-2456 VB3 and VOUT.
    - 17 are port nets that are also label nets: `add_port` is skipped (L268), and `engine7.ensure_ports` (L160-164) puts the pin in a top-left column. Examples: ag-2456 VB1, VIN.
  - Every engine arm adds 54 floating rail-port pins (1.8 per pair) in that corner; the official draws none.
- **Experiments.** The current mechanism trades readability for little side gain.
  - Port sides from conventions (in L, out R): port_side 0.63 → 0.67, but bends +13% and crossings +32% (port-net bends 382 → 573). DF-X flat.
  - Nearest-side ports, same placement: port_side 0.63 → 0.61, bends +10%.
- **Proposed changes.**
  - (a) For a port net that is labelled, put the port symbol at its outermost pin's label stub instead of the corner column.
  - (b) When the route to a requested-side port fails, re-hang the port on a straight stub off the routed tree (as `_place_label_near` does) instead of leaving it floating.
  - (c) Place rail ports at the rail's marker or line.
  - (d) Do not use `_place_port_side` for scoring until it stops forcing long detours.
  - Risk: low; the gate checks ports by name.

### 6. Outside this lens (from the i2n-1347 observation)
Two-terminal parts on named rails are 100% vertical, like the official's. On signal-only nets the official has 51 vertical and 26 horizontal; rules has 21 / 56, oracle 12 / 65, llm_direct 59 / 18. `place.analyze_devices` (L131-140) stands a passive vertically only when `_net_levels` gives its two nets different levels.

### Files
All are under `<session scratch>/readability/`:
- **Engine runner:** `exp.py`. Variants: rules, rules_span, rules_conv, rules_ports, rules_nearside, rules_rail, rules_span_rail, oracle, oracle_post, oracle_span, oracle_rail.
- **Summaries:** `exp_summary.py`.
- **Analysis scripts:** `a1_labels.py`, `a2b.py`, `a3_ports.py`, `a4_attrib.py`, `a5_rails.py`, `a7_devwide.py`, `railgt.py`.
- **Results:** `exp_<variant>.jsonl` and `dr_<variant>_<pair>.json`.
- **Images:** `ir_official_ag-2460.png`, `ir_rules_ag-2460.png`, `ir_rules_span_ag-2455.png`, `png_oracle_rail_i2n-1347.png`.