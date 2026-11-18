# Engine readability spec, round 7 (30 dev pairs, dev split only)

**Read this first.**
- HEAD `b61583f9` added pinned placement (`plan["pin"]`, `src/n2s/pinplace.py`).
  - Pinned plans already skip island cuts and honour the two-terminal `axis` / `first` keys.
  - Everything else goes through the CP-SAT path in `place.py`: rules, prior, the run7 oracle (`plan_from_drawing(ref, c)` without pin), `brief.propose()` and unpinned drafts.
  - `tools.PLAN_KEYS` (tools.py L55) does not yet accept the pin keys.
- The spec therefore covers both paths.
- Line numbers below are at HEAD b61583f9. Other agents are editing place.py, realize.py and ops.py, so re-anchor the line numbers before changing anything.

## 0. Baseline and the checks I re-ran

**Harness.** `verify/vh.py` runs on a git-archive snapshot of HEAD. It uses the engine ladder only, no xschem round trip, CP-SAT with 1 worker and deterministic time. It reproduces the logged dev numbers:

| arm | logged DF-X / bends / crossings | my re-run |
|---|---|---|
| rules | 0.508 / 52.3 / 11.2 | 0.510 / 52.7 / 11.2 |
| prior | 0.592 / 48.2 / 9.6 | 0.594 / 48.7 / 9.6 |
| oracle | 0.732 / 31.9 / 3.2 | 0.735 / 32.1 / 3.3 |

Area is the ink box per device in units of s², where s is the median device size. The official drawings measure 6.9 (complex 7.3).

**Current state** (every row exact 30/30):

| arm | DF-X | bends | crossings | area | complex: bends / crossings / area | complex occupancy |
|---|---|---|---|---|---|---|
| official | – | 13.4 | 1.6 | 6.9 | 24.3 / 1.9 / 7.3 | – |
| oracle (soft) | 0.735 | 32.1 | 3.3 | 13.7 | 56.9 / 5.7 / 18.0 | 0.38 |
| oracle_pin (HEAD) | 0.941 | 25.7 | 2.7 | 16.4 | 44.7 / 4.4 / **21.9** | 0.32 |
| rules | 0.510 | 52.7 | 11.2 | 7.9 | 110.6 / 27.3 / 9.0 | 0.76 |
| prior | 0.594 | 48.7 | 9.6 | 9.0 | 98.4 / 22.6 / 10.6 | – |

**V1. Long nets labelled after placement, same placement — confirmed.**
- Rule: label a net when rate(class|fan-out) ≥ 0.2 and slot span ≥ 4.
- rules: bends −33%, crossings −63%; DF-X +0.023 [+0.010, +0.036], 12 wins / 1 loss.
  - Complex: bends 110.6 → 66.3, crossings 27.3 → 8.6, DF-X +0.047.
- prior: bends −35%, crossings −64%; DF-X +0.021 [+0.010, +0.033].
  - Complex: bends 98.4 → 55.3, crossings 22.6 → 6.4, DF-X +0.052.
- Wire per device falls about 42% on complex circuits.
- Only loss: i2n-1732, −0.042. The rule labels Vbat, a supply-like port that the official draws as a rail.

**V2. Oracle label nets no longer cut the circuit into islands (`N2S_ABL=noislands`) — confirmed.**
- DF-X +0.087 [+0.045, +0.134], 12 wins / 1 loss (worst: ag-2580, −0.024).
- Complex: DF-X +0.171 [+0.091, +0.253]; bends 56.9 → 51.1; crossings 5.7 → 5.4 (the claimed drop was −1.0; I measure −0.3); area −8%; wire −11%.
- The gain comes from the tau and ARI terms (+0.10 to +0.22).

**V3. Official two-terminal axis and `first` injected into the soft path — confirmed exactly.**
- DF-X +0.012 [+0.006, +0.019], 16 wins / 0 losses; bends −5%, crossings −12%.
- Complex: DF-X +0.021, crossings −16%.
- i2n-1347: bends 87 → 57, crossings 11 → 5.
- On top of V2: DF-X +0.016 [+0.007, +0.026].
- V2 and V3 together: DF-X +0.102; complex DF-X +0.205 (10 wins / 0 losses), bends −18%, crossings −25%.

**New: what is left in the pinned oracle** (wiring-lens classifier, per complex pair; official in parentheses):
- Port-tail bends 11.6 (0.1); detour bends 7.1 (1.3); structural bends 18.3 (11.1).
- Crossings: port 1.7, label-worthy nets drawn as wires 1.4, detour 0.8 (official total 1.9).
- Area is 3× the official.

## 1. Causes ranked by expected reduction on complex circuits

| # | cause | how often | complex effect of the fix | evidence |
|---|---|---|---|---|
| 1 | **No label policy for long multi-pin nets** in plan-free arms. `engine7.realize_plan` L65 labels only the plan's nets plus island-bridge auto-labels (`place.island_split` L520-530: in/bias/clk nets that bridge islands). | rules draws as wires 72 of the 78 nets the official labels. Complex: 47.3 bends per pair on such nets (official 7.8). | rules bends −40%, crossings −69%; prior −44% / −72%; area −8% | V1 |
| 2 | **Port tails.** `realize._place_port_side` L529-571 puts the port beyond the device extent with no cap. Placement ignores `port_side` (port cost L309-322 uses name classes only). | 25/30 oracle pairs. Complex: 14.2 bends (soft) / 11.6 (pinned) against 0.1 official; 1.8 / 1.7 crossings against 0. | Ceiling (drop `port_side`): −17% bends, −38% crossings over all tiers, but DF-X −0.034. Expect about half from cap plus placement term. | classifier re-run; fix reported |
| 3 | **One pitch for every slot, plus empty slots.** `realize` L120-121 (PX, PY = 160, 140). Placement only removes empty lines (L407-411). | Every drawing. Complex area 18.0 (soft) / 21.9 (pinned) against 7.3. | Grid-line removal (gl1): area ×0.74. Constraint compaction (cgb): ×0.51, wire ×0.80. Bends unchanged. | gap re-measured; fix reported (xschem passed all compacted drawings) |
| 4 | **Plan label nets used as island cuts before placement.** `place.place` L544-547, `island_split` L518; islands laid out as a strip, L585-597. | 13/30 oracle pairs; 9/10 complex, 9.4 islands on average. Also hits `propose()` and unpinned drafts. | bends −10%, crossings −5%, area −8%, DF-X +0.171 | V2 |
| 5 | **Two-terminal axis and polarity.** `place.analyze_devices` L128-142 levels passives only through channel levels (`_net_levels` L65-90). The soft path has no plan key for it. | oracle: 46/114 official-vertical parts drawn horizontal (15 pairs, medium/complex only); 10/88 upside down. i2n-1347 R13/R17/R9: the zener sets VIN's level. | bends −5%, crossings −16%, DF-X +0.021; with #4: −18% / −25% | V3 |
| 6 | **Supply-like ports not treated as rails** (VIN, Vbat). Rails by name only (engine7 L59); `netlist.rail_context` L124 is unused. | 6/30 pairs, 5/10 complex | rules: crossings −34% (complex −41%), DF-X +0.017. A heuristic on the oracle: DF-X −0.011. | reported |
| 7 | **Tree topology and detours.** `route._route_net` L235-256 starts at the centroid terminal and grows nearest-first. | Complex structural bend excess +10.4 (soft) / +7.2 (pinned); rules detours 20.9 even after #1 | Extreme-first growth: −1.0 bends (oracle), −4.4 (rules) | reported |
| 8 | **Text reservation does not match the house symbols.** `realize._label_box` L396-433; value text is never reserved. | Wires through text in 8/30 oracle and 9/30 rules drawings | Prerequisite for #3 | reported |
| 9 | **One label or marker per pin.** realize L195-228, L272-295 | 31.4 labels per complex drawing against 15.3 official | label_f1 ceiling: DF-X +0.02 to +0.03 | reported |
| 10 | **Sideways transistor drawn upside down.** `draft.plan_from_drawing` L50-55 sets `flip_v` whenever the drain points sideways. | 17 transistors in 6 pairs; 5.2% dev-wide; affects pinned plans too | Appearance only (no score change) | reported |

**Do not do** (measured):
- Router cost tuning: bend cost 8 or 12 removes only 3–4% of oracle bends and adds crossings.
- A smaller rung-0 pitch: bends 32 → 46.6, crossings 3.3 → 7.1.
- Shelf-packing islands for plan-free arms: DF-X −0.015 / −0.009.
- No island split for rules without labels: +3.1 bends, +2.8 crossings.
- Rail heuristic on plan arms.
- A router rule that forbids wrap-arounds.

## 2. Changes

The same rule holds for every change:
- **Exactness.** Change geometry, labels or placement only. The `realize_plan` ladder (L75-96: equivalent + unbound_ports) re-verifies every candidate. The xschem gate (`Session.stage`: save, reopen, netlist twice) stays the judge.
- **Plan exposure.** Every new key goes into `tools.PLAN_KEYS` / `PLAN_SCHEMA`, `draft.sanitize_plan`, the `ops.py` edit ops, the adherence readback and the house-rules text. That way Claude's draft, the oracle and `propose()` can all request it.

**C1. Plan label nets stop cutting islands.**
- *What:* when the plan has rows or cols, call `island_split(c, (), auto_bridges=False)`, giving one placement. Label nets are still drawn by realize via engine7 `lnets`.
- *Default:* plans with only relations (prior) and empty plans keep today's auto-bridges. Add an optional key `islands: bool` that overrides the default.
- *Where:* `place.place` L544-551.
- *Tests:*
  - oracle-style plan with label_nets → `n_islands == 1` and the nets are still drawn as labels;
  - an empty plan gives a placement identical to today's (golden).

**C2. Label policy after placement.**
- *What:* after `place`, before the ladder, add to the label set every non-rail net that meets all of:
  - at least 2 devices;
  - conventions rate(class|fan-out) ≥ 0.2, read from `learned_conventions.json` with n ≥ 5 (helper `brief.net_class`);
  - slot span (Δcol + Δrow) ≥ 4;
  - not in the plan's wire_nets or port_side;
  - not supply-like (C6; until C6 lands, use a short name list: VBAT, VIN* on regulators, V+/V−).
- *When:* only if the plan has no `label_nets` key. A plan's own label list stays authoritative.
- *Where:* `engine7.realize_plan` L65.
- *Exactness:* reuses the all-or-nothing label path with rollback (5–7 rollbacks per 30 pairs, all still exact).
- *Plan:* new key `label_policy: {"rate": 0.2, "span": 4} | "none"`. The house rules state the rule so Claude's drafts apply it too.
- *Tests:*
  - deterministic label set on fixtures;
  - rails and wire_nets are never labelled;
  - an explicit `label_nets` turns the policy off;
  - i2n-1732 Vbat is not labelled.

**C3. Two-terminal orientation in the soft path, and the sideways fix.**
- *Pull out a shared helper from `pinplace.pin_place` L267-301:*
  - before placement: set `vertical`, `upper` and `lower` in the infos from `analyze_devices`, so vertical parts join the current-flow rows and stacks (the row count R at place.py L228 follows);
  - after placement: a horizontal part with `first` gets `flipH` and `fixed`, so the realize "p toward its connections" heuristic (L149-157) no longer overrides it.
- *Use it in:* `_place_single` (place.py L211) and in `pinplace`.
- *Plan:*
  - promote `axis` / `first` from `PIN_KEYS` to `PLAN_KEYS`;
  - `plan_from_drawing` emits them always, not only with `pin=True`;
  - `_sanitize_pin_keys` validates them;
  - `first` also accepts a net name (sanitize maps it to the role), so an LLM can write it;
  - add an ops op `axis {dev, axis, first}`;
  - house rule: "parts in a branch stand vertical, the supply end on top".
- *Sideways fix:* at draft.py L55, emit no `orient` entry when the drain points left or right.
- *Tests:*
  - `analyze_devices` honours axis/first;
  - a sideways PMOS fixture gives no `flip_v`;
  - sanitize accepts axis/first without `pin`;
  - ops round trip.

**C4. Ports.**
- (a) **Placement term.** For each `port_side` net, add a CP-SAT cost `W_PORT` × the distance of its devices to that side (L → x, R → width − x, T → r, B → R − 1 − r). Place it next to the cost at L309-322.
- (b) **Tail cap.** In `_place_port_side`, if the tail would exceed 3 pitches, use `_place_port` at the anchor's free exit and record `port_side_unmet`.
- (c) **Re-hang instead of float.** If the route to a requested-side port fails, re-hang the port on a straight stub off the routed tree (as `_place_label_near` does) instead of joining it by name.
- (d) **Labelled port nets.** Put the port at the outermost label stub, not in the corner column of `ensure_ports` (L156-163, L182-185).
- (e) **Corner column.** Move it from x0 − 8g to x0 − 3g, with a free-space check.
- *Exactness:* ports are already checked by name by `unbound_ports` and by the xschem interface check.
- *Plan:* `port_side` is unchanged.
- *Tests:*
  - maximum tail ≤ 3 pitches;
  - no floating port glyph on the 30 pairs;
  - the `port_side` term falls by no more than 0.02 per arm.

**C5. Compaction after routing** (do C8, the `_label_box` fix, first).
- *Text boxes:* `_label_box` must model the house-symbol name and value positions (`io/xschem.py` L350-398).
- *Where and when:* `engine7.realize_plan`, after the ladder succeeds and before `from_schematic` (L97). Run `ok(sch)` again and keep the uncompacted drawing if it fails.
- *Stage 1 (gl1):* remove every whole grid line that touches nothing (no device, text, wire vertex or perpendicular wire), keeping one free line per gap.
- *Stage 2:* 1-D x/y constraint compaction solved as minimum wire length in CP-SAT, not as greedy left/up shifting (greedy shifting made ports drift: i2n-1732 port_side 1.0 → 0.5). Constraints:
  - slot columns and rows stay glued together;
  - device centres at least 80 px apart;
  - ports stay outside the device extent;
  - real text boxes are obstacles;
  - junction dots at least 20 px apart;
  - a minimum length for a run between two bends (no tiny jogs).
- *Plan:* `compact: "off" | "lines" | "full"`.
- *Who gains most:* pinned plans.
- *Tests:*
  - every fixture is still exact after compaction;
  - no new text–wire overlaps;
  - close_dots findings rise by no more than 10% in the xschem gate;
  - area never grows.

**C6. Supply-like rails.**
- *Detector*, a net that meets all of:
  - a declared port;
  - never a gate or base;
  - every transistor terminal on it is an upper terminal;
  - no passive ties it to a named rail;
  - not an 'out'-class name;
  - the deck has no named supply on a non-bulk pin.
- *Plan key:* `rails: {supply: [...], ground: [...]}`; `plan_from_drawing` fills it from the official power/ground markers on non-rail-named nets.
- *Where:* `realize_plan` wraps `place` and `realize` in `rail_context`. The detector is the default only for plan-free arms. When the plan has rows, the rail placement costs (W_RAIL, L255-261) are off.
- *Later:* draw a supply whose pins share a row as one rail segment reserved before routing (`realize._place_rail` L448).
- *Expected* (reported, 22 supply-like pairs, rules): bends 70.7 → 56.0, crossings 18.4 → 10.5. i2n-1347 oracle with rails: bends 87 → 74.
- *Tests:* negative fixtures for false positives (IO_PIN dropped i2n-1232 by −0.22 in the report, PWROK, X/Y); VIN of an LDO is positive.

**C7. Default two-terminal rule when the plan is silent.**
- Give levels to nets reached through R/L chains; a diode whose cathode sits on a supply-like port is not a level edge.
- "bridge2": a non-rail part is horizontal only when it bridges two columns at its own row; otherwise vertical with the higher-attaching net on top. Re-solve placement; apply only above 10 devices.
- *Expected* (reported, rules complex): DF-X +0.035, bends −10%, crossings −18%. Prior crossings stay flat.
- *Where:* `_net_levels` / `analyze_devices`.

**C8. Router tree.**
- Grow from the extreme terminal first, or lay a straight trunk first (`_route_net` L235-256).
- *Expected* (reported): −1 to −4 bends per pair.

**C9. Labels per cluster** (medium risk): join adjacent pins of a label net with one short wire and one label (realize L272-295).

## 3. Evaluation gate (30 dev pairs)

**Setup.**
- Arms: rules, prior, oracle (run7 `make_plan`), and oracle_pin (`plan_from_drawing(ref, c, pin=True)`) once pinned placement is adopted.
- Pair list: `runs/r7/dev/llm_direct.jsonl` was truncated. Use `_superseded_r6rules/llm_direct.jsonl` or `readability/pairs.txt` (10 pairs per tier).
- Run `scripts/r7/run7.py` into a new run root. Never write over `runs/r7/dev`.
- Apply changes cumulatively and run the gate after each one.

**Pass criteria, per arm:**
1. xschem-deliverable 30/30. Report rung changes, `label_rollbacks` and `port_labelled`.
2. No circuit type loses more than 0.02 mean DF-X. The 30 pairs cover 10 types (power 12, amplifier 7, reference_bias 4, 7 singletons), so for the singletons this is a per-pair limit. Any pair below −0.05 goes to visual review.
3. Mean bends and mean crossings fall overall and in the complex tier.
   - Area per device may rise by at most 10% in any tier before C5 lands (C3 alone raised medium area by 9%), and must fall after C5.
4. Report the paired bootstrap CI, wins and losses, the worst pair, and the label_f1, port_side and orient_inv terms.

**Targets after C1–C5 on complex circuits:**
- oracle: about 45 bends, about 4 crossings, area ≤ 10.
- rules and prior: about 60 bends, about 7 crossings.

**Visual check** (side by side with the official drawing): i2n-1347, ag-2455, ag-1324, ag-2456, ag-1077, amsnet-642, i2n-1732, ag-1446, ar-2393, plus every pair below −0.03.
1. i2n-1347: R13, R17 and R9 vertical with VIN on top; VIN as a rail or markers; no wires leaving and re-entering around a part; Q8's diode connection is a short stub.
2. Complex drawings are not a one-row strip (aspect ≤ about 2): ag-1324, ag-2455, ag-2456.
3. Every port glyph is within 3 pitches of its net. No floating ports and no corner column: ag-2456 VB1/VB3/VOUT/VIN, ag-2455 VB2, ag-2533 VREF.
4. Long nets are labelled, once per cluster (ag-2455 VT and VIN, ag-1077 fp/fn). Short adjacent nets stay wired. Vbat stays a rail.
5. No wire passes through a device name or value.
6. No upside-down PMOS: ag-1446, ag-1077, ar-2393, ct-013, ag-1211, ag-1324.
7. Feedback RF1, CF1 and Cm1 sit beside their amplifier (ag-2455, ag-2456, ag-2460, ag-2484, ag-2533).
8. After compaction: no jog shorter than 2 grid steps, no junction dots closer than 20 px, no overlapping symbols or labels.

## 4. Order of implementation
1. **C3's sideways fix, then C1.** Trivial and verified: oracle DF-X +0.087. Gate.
2. **C3, axis/first in the soft path**, sharing pinplace's helper. Verified: +0.016 on top of C1. Gate.
3. **C2, the label policy**, with the supply-like exclusion. Verified: rules and prior bends about −34%, crossings about −63%. Gate.
4. **C4, ports.** These are the largest remaining cause in pinned plans, and ports must stop drifting before compaction. Gate.
5. **`_label_box` fix, then C5 gl1, then C5 CP-SAT compaction.** Gate, including the xschem findings.
6. **C6, rails**: the detector for plan-free arms and the `rails` key for plans. Gate.
7. **C7, then C8, then C9**, each gated on its own.

**Files:** `<session scratch>/readability/verify/`
- `vh.py` — harness; `snap/` is a HEAD snapshot
- `ana.py` — paired summaries
- `residual.py` — the cause classifier applied to the re-runs
- `out/{oracle,rules,prior,official}.jsonl`, `out/residual.json`, `out/dr/*.json`

Nothing in the repo was edited; `git status` is clean.