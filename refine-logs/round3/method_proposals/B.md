# Method proposal B — the LLM's stage plan, executed by block-wise placement and routing

Author: method designer B. Date: 2026-10-14/15 (night). Status: proposal for `METHOD_V3.md`. Nothing tracked was
modified, nothing was committed.

**Evidence base.** Offline probes on pw-server: the round-2 engine (`dev/`, read-only), the I6 review-2 prototype
recognizer (`r3/I6/final*/`), and the **cached** round-2 Sonnet-5 planner responses, recovered by recomputing the
round-2 cache keys. No LLM or VLM call was made: API keys were disabled and `N2S_CACHE` pointed at an empty directory
that was never created. Code and outputs are in `/media/lenovo/data2/netlist2schematic/r3/methodB/` (1.9 MB,
appendix A).

**Data used.** Only development data were used for decisions: AG-dev S–L and XL, ALIGN, and Circuits-LTspice. I also
started a probe on AG-test L and stopped it after 10 circuits. Before I noticed, 10 of its rows went into one early
interim summary. I discarded that summary and deleted the file. No number or decision below uses AG-test
(ROUND3_DECISIONS §2).

**Server load.** The server ran at load 80–140 on 40 cores during the probes, from my probes, the other designers'
probes and other users. det-s is the comparable measure of solver effort. Wall seconds are comparable only within
one circuit and one run.

**Notation.** All variants use the round-2 router and safe-mode ladder, and no label nets unless stated.

| Symbol | Variant |
|---|---|
| F | flat model, 10 det-s (Z0) |
| Hr | rule (I6) stages, block-wise, rule role order |
| Hl | LLM stages, block-wise, LLM order |
| `_g` | global rows (§2.4) |
| Hr_sf_g | rule stages with the zero-LLM signal-flow order and global rows (Z1) |
| `_R` | per-block routing |
| Hsat_g | LLM stages with ordered satellite merge (§2.3) |
| X | crossings |
| GMR | geometric-mean ratio of (1+X), with a bootstrap 95% CI by circuit |

---------------------------------------------------------------------------------------------------------------------

## 0. Summary

### Idea

The LLM does one piece of semantic work that structure alone does not determine. It groups the devices into
**functional stages** and orders the stages **left to right the way a designer would draw them**. The stage roles are:
bias/reference, input, gain/load, output, feedback/compensation, and the source or load of a testbench.

The engine then **executes** that plan as structure; it does not receive the plan as soft hints:

- every stage is placed alone as a contiguous block, one small CP-SAT model per stage;
- the blocks are composed in the LLM's order and routed;
- the blocks are emitted as expanded containers with boundary ports, verified at block level.

The I6 rule hierarchy has three roles:

- the zero-LLM control;
- the fallback for an invalid plan;
- the concurrent first candidate while the LLM call is in flight.

### Why round 2 got no value from the same blocks

Round 2 already asked the LLM for `blocks` and `block_order`. It used them as two weak soft terms in a flat model:

- W_BLOCK = 3 on block span and W_BORDER = 4 on centroid order (`place.py` L296-317);
- the model's convention terms weigh up to 60, and its LLM row/column sketch terms weigh 6–12.

The pre-registered selection preferred the label-only configuration, with mean score 22.48, over the full plan
(25.36 and 25.54). The saved round-2 drawings that used LLM blocks agree with designers no better than the rules:
LTspice τ_x 0.345 vs 0.324. Executed block-wise, the **same cached plans** reach τ_x = 0.63.

### What the probes show (development data; numbers are re-measured after the freeze)

**1. Executing a hierarchy block-wise beats the flat model, for both sources.**

| Set | Comparison | Crossings |
|---|---|---|
| AG-dev L, 26–43 devices, n = 28 | rule stages vs flat | GMR 0.75 [0.65, 0.88] |
| AG-dev L, n = 28 | LLM stages vs flat | GMR 0.71 [0.61, 0.84] |
| XL + ALIGN, 32–156 devices, n = 20 | rule stages vs flat | GMR 0.70 [0.59, 0.84] |
| XL + ALIGN, n = 20 | LLM stages vs flat | GMR 0.56 [0.44, 0.72] |
| al_test_vga, 156 devices | flat → rule → LLM | 142 → 51 → 59 |

- Placement effort at L: 9.9 det-s flat, 3.6 rule stages, 1.6 LLM stages.
- Cost: +65–90% drawing area.

**2. On designer agreement, the LLM's plan beats the strongest zero-LLM hierarchy by a large margin.** On the LTspice
human drawings (n = 51 paired), τ_x is **0.63 vs 0.12**: Δ +0.51 [+0.34, +0.68], 34 circuits better and 6 worse. For
comparison:

| Drawing | τ_x |
|---|---|
| flat engine | 0.32 |
| saved round-2 ANCHOR | 0.33 |
| ELK | −0.04 |
| Weave | 0.17 |

With global rows, τ_y is kept: 0.60 vs 0.56.

**3. Both parts of the plan carry the τ gain.**

| Variant | τ_x |
|---|---|
| full LLM plan (stages + order) | 0.63 |
| LLM stages, shuffled order | 0.09 |
| rule stages + LLM order | 0.33 |
| LLM stages snapped onto rule atoms, or small stages merged | 0.29–0.30 |
| rule hierarchy, its own order | 0.12 |

The rule hierarchy's own order is no better than random on crossings either (Δ 0.00).

**4. On crossings, the LLM's plan wins at XL, ties at L, and costs bends at both.**

| Tier | LLM vs rule stages (crossings) | Bends |
|---|---|---|
| XL + ALIGN, n = 20 | GMR **0.82 [0.66, 0.99]**, −3.2 per circuit, 13 better / 7 worse | +9 |
| 46-device XL subset, global rows | 24.6 vs 40.2, 5/5 better | — |
| 79–153-device synthetic chains (4 sizes, one chain each, caveats in §7.3) | 1.6–6× fewer crossings than the flat model, 2.5–3.5× fewer than Z1 | — |
| AG-dev L | GMR 0.945 [0.82, 1.08], n.s. | +12 [+7, +17] |
| AG-dev L, global rows (n = 28) | GMR 1.075 [0.96, 1.21], n.s. | +7.8 [+2.9, +12.9] |
| AG-dev L, ordered satellite merge | GMR 1.05 [0.94, 1.17], n.s. | +5.1 [+0.4, +9.9] vs Z1 (−2.8 vs the plain plan) |

Area also rises by 20–25% at L.

**5. Runtime.**

- Block-wise leaf solves are tiny and independent, so placement is no longer the bottleneck. At XL, placement wall
  time under load falls 45 s per candidate.
- Routing becomes the bottleneck. Wider block rows route slower: +47 s at XL with rule stages.
- Per-block routing recovers this at XL, at the price of about +2 crossings (GMR 1.04–1.08):

  | Variant | Route time | Crossings |
  |---|---|---|
  | rule stages | −30 s [−46, −17] | +2.3 |
  | LLM stages, global rows (46 devices, 5/5 faster) | −34 s [−53, −22] | +1.8 |
  | at L tier | no effect | no effect |

- At 79–153 devices (synthetic chains, load ≈ 100), a correct functional order makes routing cheaper: route time
  68–139 s for the LLM plan, against 304–573 s for the flat model and 603–918 s for the wrongly ordered rule
  hierarchy. This is the one place where the LLM's plan itself cuts runtime. It still has to be confirmed on genuine
  hierarchical inputs (§7.3).
- Projected for an idle machine at L tier (to be measured in the quiet window):
  - first verified drawing ≈ 10 s;
  - final drawing ≈ 30 s, against ≈ 127 s for round 2;
  - with a 2-candidate pool, and the rule candidate computed while the LLM answers.
- Never parity with Weave/ELK (1.5–3.3 s).

### Verdict

The LLM is measurably useful in this design in four ways:

- **designer agreement**: the largest effect any component showed;
- **crossings at XL and beyond**, where the rule hierarchy is weakest;
- **placement effort**: −1.2 to −2.0 det-s against the rule stages;
- **routing time above ≈ 80 devices**, in the synthetic chains.

It is not the best on everything:

- it **costs bends and area at L and XL**, because its stages are finer (8.5 vs 5.1 blocks at L);
- at L tier it does not reduce runtime: it adds ≈ 20 s of latency, which is hidden behind the rule candidate.

Under U3 this means the design is not finished:

- the bend cost must be removed on development data before 10-28 (§6, D1: boundary-pin row alignment, satellites
  declared by the LLM, the guard);
- otherwise the size-adaptive fallback F1 applies at L tier (§8).

Per-block routing is kept only as a size-gated runtime option (≥ 45 devices) with its crossing cost reported. Two
components were dropped on the probe evidence:

- the wrapped 2-D floorplan, which slowed routing;
- I6-style merging of the LLM's small stages, which destroyed τ.

The largest open risk is that the τ gain was partly bought by titles and captions in the round-2 prompts. It gets a
C-raw re-test on development data before the freeze (§6, D3).

---------------------------------------------------------------------------------------------------------------------

## 1. Problem and principles

Critique item 6 (I6 §1.1) asked for two things:

- a functional hierarchy (bias/input/gain/output/feedback) that the method actually **uses**;
- an answer on scale, given the L-tier runtime: median ≈ 131 s, against < 4 s for Weave/ELK.

U3 adds three requirements:

- the LLM stays and must give the best results;
- every component must show an effect;
- the LLM is credited only against the strongest zero-LLM controls at matched budget.

**Principles of method B.**

1. **The LLM decides, the engine commits.**
   - The plan becomes hard structure: block membership, block order and containers.
   - It never enters the cost function as a weak soft term, which was the round-2 failure.
   - It never touches connectivity, and verification is unchanged.
2. **I6 invariants hold for the LLM's hierarchy too.**
   - One owner per device.
   - An accepted matched pair is never split across two stages.
   - Every stage has at most K_max = 16 devices.
   - Every repair is logged.
3. **The zero-LLM hierarchy is a complete method.** The rule hierarchy with a zero-LLM signal-flow order is all of the
   following:
   - the strongest single zero-LLM control;
   - the fallback;
   - the anytime first answer.
4. **Effects are measured per component.** A component that does not move a primary outcome on development data, or
   that worsens one beyond its margin, is redesigned or removed before the freeze (§5.3).

---------------------------------------------------------------------------------------------------------------------

## 2. Algorithm

### 2.1 Pipeline

```
netlist ─► IR (WP-A) ─► RoleMap + conflict-free Structures (WP-H, I6) ─► rule hierarchy H_rule (I6) ──────────────┐
                                    │                                                                            │
                                    └─► LLM stage plan (1 call, shared with the label decision) ─► validate/repair ─► H_llm
                                                                                                                 │
 for H in (H_rule, H_llm):  block-wise placement (WP-P) ─► realize + route (WP-G/F) ─► contract gate + ladder
                                                                                                                 │
 guarded selection ─► containers + hports from the selected H ─► level-1 and level-2 verification ─► draw.io / xschem
```

### 2.2 Pseudo-code

```python
def anchor_b(c, cfg):                                    # c: parsed IR (Circuit); cfg: EngineConfig(profile='r3')
    roles  = infer_roles(c, mode=cfg.rail_mode)          # I6 RoleMap (declared rails by default)
    st     = recognize(c, roles)                         # accepted structures, one partner per device
    H_rule = build_hierarchy(c, st, roles)               # I6: CCC stages, bias merge, compensation overlay, size control
    H_rule.order = signal_flow_order(H_rule)             # zero-LLM: bias first, BFS distance from the input stages
    fut = llm_async(stage_plan_prompt(c, st, roles, H_rule))      # ONE call; also returns label_nets (I3 / method A)

    cands = [realize_candidate(c, st, roles, H_rule, cfg)]        # runs while the LLM answers: first verified drawing
    plan = fut.result(timeout=cfg.llm_timeout)                    # CacheMiss / timeout / parse error -> None
    H_llm, rep = from_plan(c, st, roles, plan, H_rule) if plan else (None, {"fallback": "no_plan"})
    if H_llm is not None:
        cands.append(realize_candidate(c, st, roles, H_llm, cfg))
    best = guarded_select(cands, cfg.guard)                       # §2.6
    return emit(best, containers=best.H, hports=True)             # level-2 quotient check on the emitted file

def realize_candidate(c, st, roles, H, cfg):
    blocks, precs = H.leaves_in_order(), H.satellite_precedences()
    pl = place_blockwise(c, st, roles, blocks, precs, rows=cfg.rows(H), budget=lambda nb: max(0.3, 0.05 * nb))
    for rung in PITCH_LADDER:                                     # unchanged safe-mode ladder; gate = contract `verified`
        sch = realize(c, pl, st, roles=roles, labels=cfg.labels(H), router=cfg.router(len(c.devices)),
                      pitch=rung, hierarchy=H)
        v = verify_file(write_drawio(sch), c)
        if v.verified:
            break
    return Candidate(H=H, sch=sch, verdict=v, score=score(v))

def from_plan(c, st, roles, plan, H_rule):                        # deterministic validation and repair (logged)
    owner = first_occurrence(plan.stages, c.devices)              # unknown names dropped; duplicates: first wins
    for d in uncovered(c, owner):                                 # join the stage sharing most non-rail nets
        owner[d] = argmax_shared_nets(d, owner) or new_stage(d, role="other")
    for a, b in st.accepted_pairs():                              # atomic structures: never split a matched pair
        if owner[a] != owner[b]:
            move(b, owner[a])
    stages = split_oversized(stages_of(owner), kmax=16, cut=canonical_min_cut)    # I6 macro graph, WL tie-break
    stages = attach_satellites(stages, plan.flow, max_size=2)     # ordered satellite merge (§2.3), D1 decides
    order  = plan.flow + [s for s in rule_rank(stages) if s not in plan.flow]
    if coverage(plan) < 0.5 or not stages:
        return None, {"fallback": "invalid_plan"}
    return Hierarchy(stages, order, map_roles(plan, VOCAB), overlay=H_rule.relations, source="llm"), repairs

def place_blockwise(c, st, roles, blocks, precs, rows, budget):
    infos, R = global_levels(c) if rows == "global" else (None, None)   # whole-circuit rail rows / levels
    parts = parallel_map(lambda b: leaf_cpsat(c[b], st[b], infos, R, budget(len(b)), hint=witness(b),
                                              prec=precs.get(b)), blocks)
    return compose_left_to_right(parts, gap=1)                    # relation devices between the blocks they join
```

### 2.3 Plan validation and repair (WP-H, `hierarchy.from_plan`)

**Membership.**

- The first occurrence of a device wins; names not in the IR are dropped.
- An uncovered device joins the stage with the most shared non-rail nets, or else becomes an `other` singleton.
- On AG-dev L this affected 6 devices in 28 circuits. On ALIGN the mean plan coverage is 0.81, and on al_test_vga only
  4 of 156 devices were covered. Circuits above 60 devices therefore get a chunked prompt (§3.3).

**Atomic structures.**

- An accepted matched pair is never split; 6 pairs were moved in 28 AG-dev L circuits.
- This keeps the I6 feasibility lemma valid inside every leaf.

**Size.** Stages above K_max = 16 non-capacitor devices are bisected by I6's canonical min-cut.

**Small stages.**

- Merging the LLM's 1–2-device stages by I6's rule (into a consumer, driver or neighbour) destroys most of the τ gain:
  LTspice τ_x falls from 0.63 to 0.30. These stages (sources, loads, compensation) carry the order information. So
  does snapping the LLM's stages onto rule atoms (τ_x 0.29).
- The **ordered satellite merge** instead attaches each ≤ 2-device stage to the nearest larger stage in flow order. A
  heavy soft precedence inside that leaf model keeps it on its side (left if it came earlier).
- On LTspice it keeps the τ gain: +0.02 vs the plain plan on the 20 applicable circuits, and +0.23 [+0.03, +0.42]
  vs Z1.
- On AG-dev L (n = 30) against the plain plan, it:
  - removes 2.8 [0.5, 5.1] bends;
  - halves route time.
- On AG-dev L against Z1, it is:
  - +5.1 [+0.4, +9.9] bends;
  - +0.7 [−1.0, +2.3] crossings.
- It is the leading D1 candidate (§6), not yet the default.

**Order.** The LLM's `flow` is the block order. Stages it omits are appended by rule rank.

**Roles.** Roles come from a closed vocabulary (§3.1). They are used for container titles and for the zero-LLM
comparisons, and never change connectivity.

**Invalid plan.**

- A parse failure, coverage below 50%, or an empty plan falls back to H_rule, with `hier_source = "fallback"`.
- Such cases are counted against the LLM in every ITT table.

### 2.4 Block-wise placement (WP-P)

**Leaf model.**

- Each leaf is one CP-SAT model of the round-2/I6 form:
  - H1 AllDifferent;
  - H2 one-partner symmetry;
  - soft current-flow order, rail rows, stacks, HPWL and ports.
- It is solved alone with budget max(0.3, 0.05·n_b) det-s.
- The I6 constructive witness is the hint. UNKNOWN leads to a retry and then to `CONSTRUCTIVE`; there is no silent
  relaxation.

**Rows: global or local, decided by size in D1.**

- Global rows: the leaf uses the whole circuit's row count and level analysis, so rails line up across blocks.
- On LTspice global rows are clearly better than local rows:
  - τ_y +0.29 [+0.18, +0.40];
  - −2.2 bends;
  - −32% area.
- On AG-dev L they do not help the LLM partition: +1.6 [+0.4, +2.8] crossings, −2.5 bends (n.s.).
- At XL (46 devices) they make no difference (−0.2).
- For the rule partition they help at L (−7.5 area, −0.9 crossings) and hurt at XL (+6.6 [+2.0, +11.2]).
- Rows are therefore a per-size switch, fixed in D1, not a fixed component.

**Composition.**

- Blocks are composed left to right in plan order, with one empty slot column between blocks for the routing gap and
  the container border.
- Relation devices (Miller capacitors, bias-distribution devices) are inserted between the blocks they connect.
- Leaf solves run in parallel. The largest block is the critical path (`det_max`, reported).

**Small circuits.** Circuits with ≤ 2 stages go to the flat model with the plan's order as ordered contiguity (FC-o).
The switch point is a D1 decision.

**Rejected after probing.**

- A wrapped "reading-order" floorplan (blocks fill bands and wrap). On ag2832 it changed:
  - routing 124 → 222 s;
  - area 34 → 58 k px²/device;
  - crossings 40 → 43.
- FC-o as the main composition at L (flat model + block contiguity + order precedence). Compared with block-wise:
  - 15.4 vs 13.8 crossings;
  - smaller area, 33 vs 37 k px²/device.

  It stays only as the small-circuit mode.

The full top-level CP-SAT floorplan (I6 §4.10.5) stays a stretch item.

### 2.5 Routing (WP-F)

**Default.** The round-2 negotiated A*/RRR router on the whole drawing, which I5 found to be the largest readability
contributor.

**Per-block routing, `RouterConfig(hier=True)`.**

- Intra-block nets are routed first inside the block box (+6 grid margin), with RRR limited to that block.
- Inter-block nets are routed afterwards through the gaps, with RRR limited to inter-block nets.
- A net that fails inside its box is re-routed on the full grid.

Measured effect:

| Tier | Effect |
|---|---|
| L | none (route time −0.8 / +2.1 s, crossings +0.4 / +0.1, n.s.) |
| 32–156 devices, rule stages | route −30 s [−46, −17] (−23%), +2.3 crossings [+0.9, +3.8] |
| 46 devices, LLM stages, global rows | route −34 s [−53, −22] (5/5), +1.8 crossings [+0.6, +3.2] |

Decision: per-block routing is a size-gated runtime mode for ≥ 45 devices, and its crossing cost is reported. The D4
redesign tries to remove that cost by routing inter-block nets first.

**Labels** follow rule L1 and are routing-only. The label decision belongs to I3/method A. The probe confirms that
drawing boundary bias nets as labels is the strongest routing-time lever at XL:

| Label policy (46-device XL) | Route time | X + Lw |
|---|---|---|
| zero-LLM `hier_boundary` | −34 s | +2.0 (n.s.) |
| LLM labels, name-gated | −25 s | +7.0 [+4.6, +10.2] |

Method B therefore exposes boundary nets and stage roles to the label policy, and does not decide labels itself.

### 2.6 Candidate pool and guarded selection (WP-J)

**Pool, K = 2.**

- The rule-hierarchy candidate, computed while the LLM call is in flight.
- The LLM-plan candidate.
- Both use the same seed, router and contract gate. Round 2 used 4 candidates × 10 det-s flat solves.

**Guarded execution.** The frozen selection score cannot see designer agreement, so a pure score minimum would drop
the plan's main benefit whenever geometry ties. The LLM candidate is returned iff all of the following hold:

- it is `verified`;
- X_llm ≤ X_rule + max(1, 0.1·X_rule);
- bends_llm ≤ 1.1·bends_rule.

Otherwise the rule candidate is returned. The thresholds are fixed on development data before 10-28 and
pre-registered. The selected source is a result field.

**Anytime.** The rule candidate is a complete verified drawing early in the run, and the LLM candidate replaces it if
it passes the guard.

### 2.7 Containers, boundary ports, level-2 verification (I6 Tier 2; WP-G, WP-D, WP-H)

**Emission.**

- The selected hierarchy is emitted as expanded draw.io containers, one per stage with ≥ 3 devices.
- Each container's title is the role word only: no names and no numbers.
- An hport is placed wherever a wire crosses a container border.

**Verification.**

- Level 1 (the flat contract) and level 2 run on the emitted file. Level 2 is `quotient_check`: block quotient, fixed
  hport bindings, membership = ownership, no transit.
- `quotient_ok` must be 100% for both sources.

**Claims and export.**

- Containers are an output feature measured by verification. Method B makes **no readability claim** about them
  (U2: no human study).
- Genuine `.subckt` hierarchy maps to xschem sheets (I7). Inferred stages are exported as groups only.

---------------------------------------------------------------------------------------------------------------------

## 3. LLM prompt, intent and budget

### 3.1 Intent (prompt version `r3-stageplan`)

```json
{"stages":   [{"id": "s1", "role": "bias|reference|input|gain|load|output|feedback|compensation|cmfb|switch|clock|source|testbench|other",
               "devices": ["M3", "M4"], "attach_to": null, "side": null}],
 "flow":     ["s1", "s3", "s2", "s4"],
 "feedback": [["s4", "s2"]],
 "label_nets": ["..."]}
```

**Instructions** (added to the round-2 designer persona and conventions):

- Every device is in exactly one stage.
- Each listed matched pair stays in one stage.
- A stage has at most 16 devices.
- A 1–2-device stage (input source, load, compensation capacitor) names the larger stage it sits next to
  (`attach_to`) and its `side`. This is the LLM-native form of the satellite merge (D1).
- `flow` lists all stages in the left-to-right order a designer would draw: bias and references first, then signal
  source → input → gain → output → load.
- Feedback paths are listed, not reordered.

**Removed from the round-2 schema:** `rows`, `cols`, `relations`, `symmetry_pairs`, `axis_devices` and
`circuit_type`. The engine does not use them, and `rows`/`cols` were most of the output tokens at L tier.

**Context given to the LLM.** Everything is C-raw, with opaque names guarded per I8:

- the netlist;
- r3 structure hints: accepted pairs, mirrors, cascode stacks and banks. These are not the legacy hints; the legacy
  hints remain only for replaying round-2 caches;
- the RoleMap rails;
- the rule hierarchy as a *draft*: "structural pre-partition; merge, split or reassign as a designer would". The draft
  costs ≈ 100–300 input tokens.

### 3.2 Budget

**Measured on the cached round-2 planner calls (Sonnet 5).**

| Tier | Median input tokens | Median output tokens | Median latency |
|---|---|---|---|
| S | — | 0.5k | 8.5 s |
| L | 1.2k | 1.4k | 20.2 s |
| XL | 1.7k | 1.4k | 19.6 s |

- Cache hits were 100%:

  | Set | Hits |
  |---|---|
  | AG-dev S–L | 90/90 |
  | AG-dev XL | 17/17 |
  | ALIGN | 33/33 |
  | LTspice | 54/54 |
  | no-caption AG ablation | 45/45 |

- Plans parse on 90/90 AG-dev and 52/54 LTspice.

**Planned calls.**

| Item | Calls | Tokens (in / out, median) | Cost (Sonnet 5, $3 / $15 per M) |
|---|---|---|---|
| Development, new prompt, C-raw: AG-dev S–L + XL (107), LTspice (54), ALIGN (37), NSX-dev cells with designer drawings (≈ 30) | ≈ 230 per prompt version, ≤ 2 versions → ≤ 460 | ≈ 1.4k / 0.9k | ≈ $8 |
| Confirmatory (AG-test C-raw; NSX C-raw/C-anon/C-desc × 3; ALIGN/LTspice C-raw) | 0 extra if the stage plan and the label decision share the planner call already budgeted in plan §5.2; ≈ 500 if separate | same | $0 shared / ≈ $9 separate |
| Chunked prompts above 60 devices (ALIGN VCOs, al_test_vga, NSX hierarchical) | ≈ 20 | ≈ 3k / 2k | < $1 |

**Constraints.**

- This fits within the $75 LLM cap together with the plan's ≈ $35–60.
- The development calls need the user's go. They were not made here.
- T = 0 and one sample per circuit; NSX uses 3 sample ids and the cell mean (plan §4.3).
- The prompt freezes with the method freeze (10-28). `topology_view` is frozen, and the R-4 guard checks cache hits on
  replays.

### 3.3 Large circuits

Above 60 devices the round-2 plans omit devices: ALIGN coverage is 0.81, and al_test_vga had 4 of 156 devices
covered. Method B therefore splits the call:

- one stage-plan call per genuine `.subckt` instance (C-hier);
- for flat inputs, one call over the rule hierarchy's top-level blocks. The LLM labels and orders the blocks and may
  move devices between adjacent blocks, so the output stays below ≈ 2k tokens.

---------------------------------------------------------------------------------------------------------------------

## 4. Integration with ROUND3_PLAN (IR §2.2, contract §2.4, work packages §3)

**IR.** No IR change. `Hierarchy` stays a derived analysis object (plan §2.2, "Derived analysis objects"). Additions:

- `Hierarchy.source ∈ {rule, llm, fallback}`;
- `Hierarchy.order`, the list of leaf ids;
- `Hierarchy.satellites`, giving (stage, host, side) for each satellite;
- `HNode.role` from the closed vocabulary of §3.1 (I6's bias/input/gain/output/other are a subset);
- `HNode.evidence['plan']`, the raw stage id;
- a validated `StagePlan` record in the agent log.

The ownership invariant, overlay relations and boundary nets are I6's.

**Contract.** Unchanged.

- The hierarchy never changes connectivity.
- Level 1 (`verified`) and level 2 (`quotient_ok`) apply to whichever hierarchy is emitted.

New result fields in the schema-3 registry (WP-K):

- `hier_source`, `plan_valid`, `plan_repairs{pairs_moved, uncovered, split, satellites}`;
- `n_blocks`, `ari_rule_llm`, `order_source`, `guard_pass`, `rows_mode`;
- `place_det_sum`, `place_det_max`, `route_s`, `route_intra_s`, `route_inter_s`;
- `t_first_verified`, `llm_latency`, `llm_overlap_s`;
- `tau_x`, `tau_y`, from WP-I `designer_metrics`.

**Work packages that change.**

| WP | Change for method B | Effort (agent-days) |
|---|---|---|
| WP-H (`hierarchy.py`) | `from_plan` (validation, repair, size split, satellites, roles); `signal_flow_order` for H_rule; `leaves_in_order`. Tests: one owner, atomic pairs, K_max, renaming invariance of H_rule | 0.75 |
| WP-P (`place.py`) | `place(..., blocks=, order=, prec=, mode='H', rows='global'\|'local')`: leaf models, parallel solves, composition with gaps and relation devices, `det_max`; `mode='FCo'` for small circuits; I6 lemma/witness per leaf | 1.0 |
| WP-F (`route.py`, `routers.py`) | `RouterConfig(hier=…)` behind a flag with a size gate; per-stage route timings; the D4 inter-first variant | 0.5 |
| WP-J (`agent.py`, `llm.py`) | prompt `r3-stageplan` (shared with labels); `validate_stage_plan`; async LLM + concurrent rule candidate; K = 2 pool; guarded selection; logging | 1.25 |
| WP-G (`realize.py`) | container titles from roles; relation-device insertion; `hierarchy=` argument (I6 Tier 2 is already planned) | 0.25 |
| WP-K (`pipeline.py`, scripts) | result fields; `run_scale.py` (45→160 curve incl. synthetic chains, per-stage timing, quiet window); `analyze_b.py` (§5 tables) | 0.75 |
| WP-I (`designer_metrics.py`) | τ-b on LTspice and NSX-dev drawings for the development protocol (already planned for G4) | 0.25 |
| **Total** | on top of I6 Tier 1/2, which are already in the plan | **≈ 4.75** |

**Dependencies.**

- I6 Tier 1 (roles, recognizer, `build_hierarchy`) by 10-22.
- WP-P lemma and witness by 10-22.
- WP-J prompt guard and `g_free`.
- WP-I designer metrics on LTspice development data by 10-20.
- NSX-dev cells with designer drawings (development pool) by 10-20.
- The label decision (I3 / method A) shares the call, so the prompt is frozen jointly.

**Unchanged.**

- I3's label families and C\*.
- The I5 factorial.
- The contract and its levels.
- The NSX protocol.

Method B adds one block to the I5 factorial: hierarchy ∈ {none (flat), rule, LLM} × composition. The attribution can
then price the hierarchy next to routing and placement.

---------------------------------------------------------------------------------------------------------------------

## 5. Outcomes, controls, ablations, acceptance

### 5.1 Primary outcomes (ROUND3_DECISIONS §2)

Per circuit, paired on common inputs:

- crossings X, and X + Lw;
- bends;
- designer agreement:
  - Kendall τ-b of device x- and y-order against designer drawings: LTspice and NSX-dev during development, NSX-v1
    for confirmation;
  - mirrored-pair F1 against ALIGN constraints;
- verified rate (and `quotient_ok`);
- runtime: det-s, per-stage wall time in a quiet window, and time to the first verified drawing.

Secondary outcomes: area per device, wirelength, label symbols.

### 5.2 Controls (zero-LLM, matched budget and label space)

| Id | Control | Why it is strong |
|---|---|---|
| Z0 | Flat model with the I6 fixes, 10 det-s | the round-2 engine; more placement effort than any block-wise variant |
| Z1 | Rule hierarchy (I6) + zero-LLM signal-flow order, block-wise, rows per the D1 size rule | the same engine with the LLM removed; at XL the probe's strongest variant was the role-order/local-rows one, so Z1 takes the better of the two per size |
| Z2 | Rule hierarchy + best of K partitions/orders, selected by the frozen score at the LLM's evaluation budget (I3 `E_cap`: 8 evaluations at L) | search that spends the LLM's latency. K candidates: role order, signal-flow order, reverse order, two random orders, and local-search merges/splits |
| Z3 | Flat model + ordered contiguity of the rule blocks (FC-o), 10 det-s | the best crossing variant in I6's own probe |
| Z4 | Round-2 use of the *same* LLM blocks as soft terms (`agent_seeds` / `agent_vis` replays) | shows that executing the plan, not having it, matters |
| Z5 | Label controls on the same hierarchy: `hier_boundary` vs the LLM's labels | separates the label decision (method A) from the stage plan |

All controls run through the same contract gate, router, pitch ladder and label policy.

### 5.3 Components, ablations and acceptance (development data, decided by 10-27)

A component is kept only if both hold:

- its ablation worsens at least one primary outcome, with a paired 95% CI that excludes zero;
- it improves no primary outcome beyond that outcome's margin.

Margins:

| Outcome | Margin |
|---|---|
| X | +0.5 per circuit, or GMR 1.05 |
| bends | +5% |
| τ-b | ±0.10 |
| verified | −0 |

"Probe" is today's status on development data (round-2 router, cached title/caption-era plans).

| # | Component | Ablation | Acceptance | Probe status |
|---|---|---|---|---|
| B1 | LLM stage plan, vs Z1 and Z2 | rule hierarchy + rule order | τ_x Δ ≥ +0.10 with LB > 0 (LTspice + NSX-dev, C-raw); X non-inferior; bends non-inferior | τ_x +0.51 [+0.34, +0.68] ✔. X: XL GMR 0.82 [0.66, 0.99] ✔; chains 2.5–3.5× fewer ✔; L 0.945 [0.82, 1.08] (local rows) and 1.075 [0.96, 1.21] (global rows), borderline. **Bends +9 (XL), +5 to +12 (L) ✘** → D1 |
| B2 | LLM stage **order** | shuffled order; rule role order on the LLM partition | τ_x and X worse | shuffle: τ_x −0.54, X +7.5 [+4.7, +10.7] (GMR 1.46). Role order: X +2.5 [+0.9, +4.4] ✔ |
| B3 | LLM stage **partition** | rule partition with the LLM's order | τ_x worse | τ_x 0.63 → 0.33 ✔; X at L ±0.5 n.s.; XL subset −9 vs the rule partition |
| B4 | Block-wise execution | Z4 (soft terms) and Z0 (flat) | X worse, τ_x worse | flat: X +5.3 [+2.5, +8.5] at L, +27 at XL. Soft-term round-2: τ_x 0.345 ✔ |
| B5 | Row mode (global / local, by size) | the other mode | τ_y, bends, X | LTspice global: τ_y +0.29, bends −2.2, area −32%. AG L global: LLM X +1.6. XL: rule X +6.6 → a size rule, decided in D1 |
| B6 | Atomic-structure repair | no repair | mirrored-pair F1 (ALIGN), `sym_relaxed`, X | 6 repairs in 28 L circuits; effect measured in D1 |
| B7 | Size split (K_max) | no split | leaf OPTIMAL rate, det_max | rare for LLM stages (8.5 blocks at L); K_max ∈ {12, 16, 24} sweep in D1 |
| B8 | Per-block routing (≥ 45 devices) | flat router | route time ≥ 20% lower with X ≤ GMR 1.05 | ✘ at L (no effect). XL: −23% to −35% route time at GMR 1.06–1.08 → size-gated runtime mode; D4 tries to remove the X cost |
| B9 | Satellite merge / `attach_to` | separate small stages | bends worse, τ kept | AG L: −2.8 [0.5, 5.1] bends and half the route time; LTspice τ kept (+0.02) ✔ (does not yet close the gap to Z1) |
| B10 | Guarded selection, K = 2 | always LLM; min-score pool | keeps ≥ 90% of the τ gain inside the X/bends margins | measured in D2 |
| B11 | Concurrency (rule candidate during the LLM call) | sequential | time to first verified, total wall | engineering; quiet-window measurement only |

**Removed on the probe evidence (U3):**

- the wrapped 2-D floorplan;
- I6-style merging and snapping of the LLM's stages;
- FC-o as the main composition at L.

### 5.4 Confirmatory comparisons (pre-registered with I8; run once after the freeze)

- **H-B1, designer agreement.** ANCHOR-B vs Z1 and vs Z2 on NSX-v1 C-raw flat cells:
  - mean τ_x and τ_y difference, with an author-clustered bootstrap CI;
  - TOST margin ±0.10 (I8);
  - C\*, Weave and ELK reported alongside.
- **H-B2, crossings and bends non-inferiority.** ANCHOR-B vs Z1 on AG-test S–L and NSX-v1:
  - mean ΔX ≤ +0.5 per circuit and GMR upper bound ≤ 1.05 (I6 E3 margin);
  - bends within +5%;
  - superiority on XL is reported as a secondary (direction pre-stated).
- **H-B3, hierarchy vs flat.** Block-wise vs Z0 on AG-test L and NSX-v1 L: GMR of X with CI, direction pre-stated.
- **Runtime (T1).** Quiet-window per-stage timings and the scale curve. Descriptive, with no parity claim.

---------------------------------------------------------------------------------------------------------------------

## 6. Development iteration protocol (10-15 → 10-28)

All steps use AG-dev S–L/XL, ALIGN, LTspice and the NSX-dev pool only. The locked NSX-v1 and AG-test are untouched.
Every decision rule is written into `refine-logs/round3/B_dev_log.md` before its step runs.

| Date | Step | Decision rule |
|---|---|---|
| 10-15/16 | **D0.** Port the probe code behind flags (WP-H `from_plan`, WP-P `mode='H'` with prec/rows, WP-F `hier`). Replay the cached round-2 plans and reproduce §7 within noise: 3 seeds, det-only budgets, wall cap off | regression: same verdicts and crossings as the probe on 10 circuits |
| 10-17/18 | **D1, bends.** On AG-dev L + XL + LTspice, with Z1 as the reference, test:<br>(a) boundary-pin row alignment: leaves solved in flow order, each with soft row targets for devices on a net shared with already-placed blocks;<br>(b) the satellite merge;<br>(c) global vs local rows by size;<br>(d) K_max ∈ {12, 16, 24} | keep the variant with the best τ_x whose X and bends are inside the margins vs Z1. If no variant reaches the bends margin at L → F1 at L |
| 10-19/20 | **D2.** Guard thresholds (B10) and the K = 2 pool on AG-dev. Implement Z2 and run it at matched `E_cap` | the guard keeps ≥ 90% of the τ_x gain inside the margins |
| 10-20/21 | **D3, C-raw re-test.** New prompt `r3-stageplan` on AG-dev + LTspice + ALIGN + NSX-dev (≈ 230 calls; needs the user's go). Compare with the cached-plan results | τ_x gain vs Z1 under C-raw ≥ +0.10 with LB > 0 → keep B1; else F1/F2 (§8) |
| 10-22/23 | **D4.** B8 redesign (inter-block nets first) on XL + ALIGN ≥ 50 devices + chains; label interplay (Z5) | B8 kept as the size-gated mode only if route time falls ≥ 20% at GMR ≤ 1.05 |
| 10-24/25 | **D5.** Integrated green run with I6 Tier 2 containers, the level-2 check, the contract gate and `profile='r3'` (amendment 6) | verified 100% and `quotient_ok` 100% on AG-dev + an ALIGN sample |
| 10-26/27 | **D6.** Component table §5.3 on development data with 3 seeds; quiet-window runtime of the frozen candidate; drop every failing component | the U3 rule applies; the table is attached to METHOD_V3.md |
| 10-28 | method freeze | prompt, guard thresholds, K_max, row rule and composition switch point are frozen |

---------------------------------------------------------------------------------------------------------------------

## 7. Probe evidence and expected effect sizes

### 7.1 Designer agreement (LTspice human drawings, development set)

The set has 51–53 paired circuits, median 6.5 devices. The table gives Kendall τ-b of device x- and y-order against
the human drawing (chance 0). Probes P3, P3b, P3c, P3d and P7.

| Drawing | τ_x | τ_y |
|---|---|---|
| ELK (saved round 2) | −0.04 | 0.27 |
| Weave (saved, n = 42) | 0.17 | 0.18 |
| ANCHOR round 2, `agent_labels` (saved) | 0.33 | 0.51 |
| ANCHOR round 2, `agent_vis` (LLM blocks as soft terms, saved) | 0.345 | 0.56 |
| Flat model (Z0) | 0.32 | 0.58 |
| Rule hierarchy, role order / signal-flow order (Z1) | 0.12 / 0.12 | 0.50 / 0.56 |
| Rule hierarchy + LLM order | 0.33 | 0.56 |
| LLM partition snapped to rule atoms / small stages merged | 0.29 / 0.30 | 0.56 / 0.55 |
| FC-o with LLM blocks / with rule blocks | 0.61 / 0.33 | 0.24 / 0.54 |
| **LLM stage plan, block-wise, global rows** | **0.63** | **0.60** |
| LLM plan, local rows | 0.62 | 0.30 |
| LLM plan, ordered satellite merge (20 applicable circuits) | 0.45 (plain plan on the same 20: 0.43) | 0.34 |
| LLM partition, shuffled order | 0.09 | 0.60 |

Paired, LLM plan vs Z1:

- τ_x +0.508 [+0.338, +0.680]: 34 higher, 6 lower, 11 ties;
- τ_y +0.02 [−0.02, +0.07];
- crossings 0.37 vs 0.31, both ≈ 0 on these small circuits.

Caveat: the round-2 LTspice prompts carried the circuit title, which I8 found echoed in 48/54 plans. Part of the
order knowledge may therefore come from the title. D3 re-tests under C-raw.

### 7.2 AG-dev L (26–43 devices; round-2 router, no labels)

| Variant | n | X | bends | area (k px²/dev) | placement det-s | route s (load ≈ 110) |
|---|---|---|---|---|---|---|
| Z0 flat, 10 det-s | 28 | 18.7 | 97.6 | 26.9 | 9.88 | 20.5 |
| Rule hierarchy, local rows (Hr) | 28 | 14.5 | 80.3 | 44.9 | 3.60 | 26.5 |
| Rule hierarchy, signal-flow order, global rows (Z1) | 28 | 13.6 | 82.7 | 38.2 | 2.68 | 37.4 |
| Rule stages snapped to LLM groups, global rows | 17 | 13.8 | 85.2 | 37.1 | 2.97 | 29.2 |
| LLM plan, local rows (Hl) | 28 | 13.4 | 92.0 | 56.2 | 1.64 | 41.4 |
| LLM plan, global rows (Hl_g) | 30 | 14.7 | 89.0 | 55.4 | 1.51 | 57.0 |
| LLM plan, satellite merge, global rows (Hsat_g) | 30 | 14.0 | 86.2 | 47.7 | 2.54 | 29.0 |
| LLM partition, rule role order | 28 | 15.9 | 95.6 | 56.1 | 1.63 | 51.8 |
| LLM partition, shuffled order | 28 | 20.9 | 101.4 | 55.3 | 1.60 | 82.8 |
| Rule partition, LLM order / shuffled | 28 | 14.0 / 14.5 | 78.9 / 81.3 | 44.7 / 45.1 | 3.7 / 3.5 | 28.8 / 35.6 |
| FC-o, rule blocks / snapped blocks, 10 det-s | 17 | 16.8 / 15.4 | 91.9 / 88.8 | 34.1 / 33.3 | 9.0 / 8.9 | 37.7 / 24.0 |

Paired results (bootstrap 95% CIs by circuit):

| Comparison | Result |
|---|---|
| Rule block-wise vs flat | GMR 0.754 [0.649, 0.876]; 21 lower / 5 higher; bends −17.3; area +18.0 |
| LLM block-wise vs flat | GMR 0.713 [0.611, 0.838]; 22 / 5 |
| Hl vs Hr | GMR 0.945 [0.820, 1.084]; −1.14 [−3.54, +1.11]; bends +11.7 [+6.7, +17.5]; area +11.3; placement det −1.96 [−2.60, −1.28]; route +14.9 s [+3.2, +28.7] |
| Hl_g vs Z1 (n = 28) | GMR 1.075 [0.964, 1.206]; +1.1 [−0.5, +2.9]; bends +7.8 [+2.9, +12.9] |
| Hl_g vs Hl | +1.4 [+0.4, +2.5] |
| Satellite merge vs Hl_g (n = 30) | bends −2.8 [−5.1, −0.5]; X −0.6 [−1.7, +0.4]; route time halved (29 vs 57 s) |
| Satellite merge vs Z1 (n = 28) | GMR 1.051 [0.941, 1.168]; X +0.7 [−1.0, +2.3]; bends +5.1 [+0.4, +9.9]; area +9.8 |
| LLM shuffled vs LLM order | +7.54 [+4.68, +10.71], GMR 1.46 |
| LLM partition, rule role order vs LLM order | +2.46 [+0.86, +4.43] |
| Rule partition, shuffled vs rule order | 0.00 [−1.54, +1.57] |
| No-caption plans (AG-abl L, n = 15), LLM vs rule | −1.8 [−4.4, +0.7]; bends +9.1 [+4.5, +13.1] |

### 7.3 Scale (AG-dev XL 46–72 + ALIGN 32–156 devices, n = 20–21)

| Variant | X | bends | area | det-s | route s | placement wall s (load ≈ 110) |
|---|---|---|---|---|---|---|
| Z0 flat | 56.1 | 177.1 | 30.6 | 9.71 | 82.9 | 66 |
| Rule hierarchy | 33.1 | 148.9 | 57.9 | 5.07 | 129.9 | 22 (sum of leaf solves) |
| LLM plan | 31.6 | 162.2 | 60.6 | 4.12 | 127.5 | 19 |
| Rule hierarchy + per-block routing | 35.4 | 151.5 | 57.9 | 4.75 | 100.0 | 22 |
| LLM plan + per-block routing | 33.1 | 165.6 | 60.7 | 4.04 | 116.1 | 19 |

Paired results:

| Comparison | Result |
|---|---|
| Rule vs flat | GMR 0.699 [0.586, 0.837]; −22.9 |
| LLM vs flat | GMR 0.564 [0.441, 0.722]; −27.3 |
| **LLM vs rule** | **GMR 0.821 [0.663, 0.986]**; −3.2 [−7.7, +1.6]; 13 / 7; bends +9.0 [+0.4, +17.9]; det −1.2 [−2.1, −0.1] |
| Per-block routing, rule | route −29.8 s [−45.5, −16.6]; X +2.3 [+0.9, +3.8] |
| Per-block routing, LLM | route −11.4 s [−28.9, +11.1]; X +1.5 [+0.1, +2.8] |
| Block-wise vs flat | route +47 s [+7, +83]; placement wall −45 s |

**al_test_vga (156 devices).**

| Variant | Crossings | Route time |
|---|---|---|
| flat | 142 | 119 s |
| rule | 51 | 156 s |
| LLM | 59 | 510 s |
| rule + per-block routing | 55 | 99 s |

The LLM plan covered only 4 of the 156 devices; the rest were attached by neighbourhood. This is the reason for §3.3.

**46-device XL subset with global rows and labels (n = 5).**

| Comparison | Result |
|---|---|
| LLM plan vs Z1 | 24.6 vs 40.2 crossings; −15.6 [−22.4, −8.2]; 5/5 better |
| LLM plan vs the rule hierarchy with local rows | 24.6 vs 33.6; −9.0 [−17.8, +1.6] |
| Per-block routing on the LLM plan | route −34 s [−53, −22]; +1.8 crossings |
| LLM labels | route −25 s; X + Lw +7.0 |
| `hier_boundary` labels | route −34 s; X + Lw +2.0 (n.s.) |

**Synthetic 79→153-device chains (P5b).** Each chain is a signal-chain composite of AG-dev L/XL circuits: rails are
shared by name, and the output port of stage k is joined to the first input port of stage k+1. The LLM partition is
the union of the cached per-component plans, in chain order. The rule hierarchy is computed on the composite from
scratch. The VF2 check was skipped above 75 devices; no net was unresolved in any LLM-plan drawing.

| Devices | flat X / route s / placement wall s | Z1 X / route s / placement wall s | LLM plan X / route s / placement wall s |
|---|---|---|---|
| 79 | 191 / 304 / 92 | 113 / 603 / 38 | **32 / 68 / 25** |
| 100 | 85 / 339 / 112 | 144 / 835 / 51 | **54 / 139 / 14** |
| 127 | 121 / 316 / 120 | 234 / 918 / 65 | **67 / 74 / 19** |
| 153 | 185 / 573 / 105 | 207 / 603 / 77 | **82 / 138 / 23** |

Load was ≈ 100. Placement det-s: flat ≈ 9; Z1 7–16; LLM plan 4.6–9.2.

Read with three caveats:

- The composite's LLM partition inherits the component boundaries. A flat prompt would not get them for free; a
  hierarchical C-hier prompt (§3.3) would.
- Z1 here uses global rows and the signal-flow order. That variant was worse than the local-row rule hierarchy on the
  46-device subset (+6.6 crossings).
- There is one chain per size.

What the chains do show: once the stage order is right at 80–150 devices, routing becomes 2.4–4.5× cheaper than for the
flat model and 4–12× cheaper than for a wrongly ordered rule hierarchy, with 2.5–3.5× fewer crossings than that hierarchy. This is the
mechanism by which a correct functional plan reduces runtime at scale. It is re-measured with genuine hierarchical
inputs (ALIGN VCOs, NSX hierarchical stratum) and real C-hier calls in WP-K's `run_scale.py` in the quiet window
(§6 D6).

### 7.4 Runtime decomposition and projection for the L tier

**Round 2, isolated** (I6 `t3_I6.out`):

| Method | Time |
|---|---|
| ANCHOR | 106.7 s = 4 candidates × 26.7 s, plus 20.5 s of replayed LLM latency. Per candidate, CP-SAT is 75–79% and routing 15–20% |
| Rules | 27.6 s |
| Weave | 3.3 s |
| ELK | 1.5 s |

**Method B at L tier.**

- Placement takes 1.5–3.6 det-s per candidate instead of 10, and leaf solves run in parallel (det_max ≈ 1).
- 2 candidates instead of 4.
- The rule candidate overlaps the ≈ 20 s LLM call.

Projection for an idle machine, to be measured in the T1 quiet window and never claimed before:

- first verified drawing ≈ 8–12 s;
- final drawing ≈ 30 s: ≈ 4× faster than round 2, still ≈ 10× slower than Weave/ELK.

**What the LLM contributes to runtime.**

- Against the rule stages it saves 1.2–2.0 det-s of placement effort.
- It adds ≈ 20 s of latency, mostly hidden behind the rule candidate.
- At L, its wider drawings cost routing time (+15 s under load).
- Above ≈ 80 devices, the synthetic chains show the opposite: a correctly ordered plan routes 4–12× faster than a
  wrongly ordered one. To be confirmed on genuine hierarchical inputs.

At L tier, the runtime gain over round 2 therefore comes from block-wise execution, the smaller pool and concurrency,
not from the LLM. At scale, the LLM's order is a runtime lever in its own right.

### 7.5 Expected confirmatory effect sizes (shrunk from the probes)

| Outcome | Expected (NSX-v1 / AG-test) | Basis |
|---|---|---|
| τ_x, ANCHOR-B − Z1 | +0.20 to +0.35 | LTspice development +0.51, roughly halved for title removal and new sources |
| τ_y, ANCHOR-B − Z1 | 0 ± 0.05 | LTspice +0.02 |
| X, ANCHOR-B vs Z1 | L: GMR 0.95–1.08 (non-inferiority at risk); XL: 0.80–0.95; ≥ 80 devices: below 0.8 on hierarchical inputs | development L 0.945 (local rows) / 1.075 (global rows); XL 0.82; chains 0.29–0.40 |
| bends | within +5% only if D1 succeeds; otherwise F1 at L | development: +8 to +12 at L |
| X, block-wise vs flat | GMR 0.70–0.80 at L, 0.55–0.75 at XL | development 0.71–0.75 and 0.56–0.70 |
| verified / quotient_ok | 100% / 100% | the contract is unchanged |
| L-tier wall time (idle) | ≈ 30 s, first verified ≈ 10 s, vs ≈ 127 s for round 2 | §7.4 |

---------------------------------------------------------------------------------------------------------------------

## 8. Risks and fallback

| Risk | Likelihood / impact | Mitigation and fallback |
|---|---|---|
| The τ gain was bought by titles/captions in the round-2 prompts | medium / high | D3 C-raw re-test before the freeze; NSX-dev designer cells as a development check. If the C-raw gain is < +0.10 → F1 |
| The LLM partition costs bends/area beyond the margins (already seen: +8 to +12 bends at L, +9 at XL) | high / medium | D1 candidates (pin-row alignment, `attach_to` satellites, row rule) and the guard (B10). If none passes at L → F1 at L, full plan at XL only |
| LLM coverage collapses above 60 devices (ALIGN 0.81; al_test_vga 4/156) | high / medium | chunked prompting (§3.3); repair attaches leftovers; counted as fallback in ITT |
| Block-wise drawings are wider, so routing time grows (+15 s at L, +47 s at XL) | high / medium | size-gated per-block routing (−23% to −35% at XL); boundary labels (I3/A); otherwise routing is reported as the scale bottleneck |
| Designer agreement measured only on small, single-author LTspice drawings during development | high / medium | add the NSX-dev cells (designer xschem drawings, including L-size cells) to the development protocol; report per source |
| Nondeterminism under load (the wall-clock safety cap on tiny leaf budgets) | high / low | det-only budgets in the frozen code; seeds; quiet window for timing |
| The shared prompt with the label decision couples methods A and B | medium / medium | one prompt freeze; ablate each output field separately (plan labels vs C\*; stages vs Z1) |
| Reviewer: "the LLM only orders blocks" | medium / medium | B2 and B3 are separate ablations and both are measured. The partition carries half of the τ gain and the XL crossing gain |

**Fallback ladder** (decided on development data before 10-28, in this order).

- **F1 — size-adaptive LLM use.** Where the LLM partition fails the bends/crossings margins (today: L tier):
  - keep the rule partition and let the LLM **order** the rule stages, label them and choose labels;
  - development evidence: τ_x 0.33 vs 0.12; X −0.5 n.s.; bends −1.4 n.s.;
  - keep the full plan where it wins (XL, GMR 0.82);
  - the LLM component at L is then "stage order", with B2 as its ablation.
- **F2 — the LLM ranks rule candidates.** If generation fails under C-raw, the LLM chooses among K rule-generated
  hierarchies/orders from a compact description (selection instead of generation). It is credited only if it beats Z2
  at matched evaluations.
- **F3 — zero-LLM hierarchy.** If neither F1 nor F2 beats Z1/Z2 on any primary outcome, method B's LLM part is removed
  (U3):
  - the block-wise rule hierarchy (Z1) stays as the engine; it beats the flat model on crossings at every size
    measured (GMR 0.70–0.75);
  - the LLM is credited only where method A shows an effect.

---------------------------------------------------------------------------------------------------------------------

## Appendix A. Probe files (`/media/lenovo/data2/netlist2schematic/r3/methodB/`, 1.9 MB)

| File | Content |
|---|---|
| `run.sh` | environment: round-2 `dev/src`, I6 prototype on the path, API keys disabled, `N2S_CACHE` pointed at a non-existent directory |
| `p0_plans.py` → `plans_r2.json` | recovery of the cached round-2 planner responses (blocks, functions, order, labels, usage, latency) |
| `p1_hier.py` (v1) → `p1_devL.jsonl` | AG-dev L: flat, rule/LLM block-wise, order controls, per-block routing |
| `p1_hier_v2..v6.py`, `b_place.py` | global rows, FC-o, signal-flow order, snapped/merged partitions, satellites with precedence, labels, wrapped floorplan |
| `p1c_devL`, `p1c2_devL`, `p1d_devL`, `p1e_devL`, `p1f_devL` (`.jsonl`) | AG-dev L: global rows, snapped/merged partitions, FC-o, satellite merge |
| `p2_xl.jsonl`, `p2_align.jsonl` | XL (46–72) and ALIGN (32–156) scale rows |
| `p3_lt`, `p3b_lt`, `p3c_lt`, `p3d_lt` (`.jsonl`) | LTspice designer agreement (τ_x, τ_y) |
| `p4_nocapL.jsonl` | AG-abl L with no-caption plans |
| `p5_chain.py` → `p5b_chain.jsonl` | synthetic signal-chain composites at 79, 100, 127 and 153 devices × {flat, Z1, LLM plan} (the first 10-chain run was aborted; see §7.3) |
| `p6_xl_lab.jsonl` | 46-device XL: global rows, label interplay, per-block routing |
| `p7_tau_saved.py` | τ of the saved round-2 LTspice drawings |
| `an.py`, `show.py`, `final_an.sh` | paired summaries (bootstrap 95% CIs, 4,000 resamples, by circuit) |
