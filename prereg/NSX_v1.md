# NSX-v1: a locked new-source evaluation of netlist-to-schematic generation (round 3)

**Status: DRAFT, 2026-10-14 (stage 2).** Adapted from `ROUND3_PLAN.md` §4.6 under `ROUND3_DECISIONS.md` (which wins)
and the NSX amendments of `METHOD_V3.md` §7.4. Items marked **[lead]** need the lead's confirmation before the
candidate hash is pushed (list at the end). Anonymized: no author, institution or repository owner of this project is
named.

**Commitments in this document**

| Item | Value |
|---|---|
| Candidate list | `data/locked/nsx_v1/candidates.json` |
| SHA-256 of the candidate list (draft; recomputed if a **[lead]** item changes the list) | `d2f8706f5769dc4ee41f6cb7eafaed8f9b6f028623fac3c9665073dbb496da07` |
| Rules as code | `scripts/nsx_tools/` (`netlist.py`, `count.py`, `dedup.py`, `draw.py`, `finalize.py`; their SHA-256 are inside `candidates.json` under `tool_sha256`) |
| Randomness | drand quicknet, chain `52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971`, genesis 1692803367, period 3 s; round(t) = ceil((t − 1692803367) / 3) + 1 |
| Dev-split round | R_dev = round(T1 + 86400), T1 = push time of the commit holding `candidates.sha256` |
| Test-sample round | R_test = round(2026-10-31T00:00:00Z) = **33533812**, after all three freezes (see §3.5) |

---------------------------------------------------------------------------------------------------------------------

## Registration

- **Hash-only commitment, no custodian, no encryption** (ROUND3_DECISIONS §3.1).
  - `candidates.json`, `candidates.sha256` and this document are committed and pushed to the project's GitHub
    repository before the method freeze; the push gives the timestamp T1.
  - The final version of this document is committed and pushed before R_test; the paper cites the SHA-256 of both
    files. A de-anonymized link follows acceptance.
- No OSF study registration (the human study is removed, ROUND3_DECISIONS U2).
- **Part A** (development-exposed analyses, fixed before the freeze) is summarized at the end.

## 1. Aims

Test once, on human-drawn open-PDK schematics that were never used in development:
1. whether the frozen framework ingests real PDK netlists, preserves them and verifies them independently;
2. whether its readability advantage over the strongest zero-LLM controls and over prior generators holds without
   title, description or meaningful names;
3. how its drawings agree with the designers' own drawings;
4. whether the component effects found on development data replicate.

No human-comprehension claim is made, and no human takes part in the evaluation (U2).

## 2. Frozen artefacts

- **`v3-method-freeze`** (2026-10-28), with its commit hash and tarball SHA-256 appended:
  - the method `anchor_v3` (METHOD_V3);
  - selection score `xl`: S = X + Lw + 0.2·B + hard terms, with no convention term;
  - prompt `PLAN_V3` (or the role chosen on split T) with its SHA-256;
  - twin mix, budgets and the ΔE / ΔK latency conversion;
  - model `claude-sonnet-5`, temperature 0, sample ids {0, 1, 2}, model fingerprint logged per call (a silent model
    change invalidates the run);
  - label space `eligible(c, roles, z)` / gate `g_free`; `canonical_order`; CP-SAT deterministic time and workers as
    frozen; `PYTHONHASHSEED=0`.
- **`v3-io-freeze`** (on or before the evaluation freeze, ROUND3_DECISIONS §3.1): the xschem writer, `reverify`,
  `simcheck` and the netgen setup.
- **`v3-eval-freeze`** (≤ 2026-10-30): the xschem reference reader, metrics, `make_condition`, `analyze_v3.py`.
- Both tarball hashes go into this document before R_test.
- **Timeout:** 1800 s per cell and method; a timeout is a failure.
- **Controls fixed on 2026-10-30, appended, dated, before R_test:**
  - **C\*** = the member of I3 Family P {topo_s, R3_s, cong_s, greedy_s_cap} with the lowest mean frozen selection
    score on the post-freeze AG-dev S–L run (ties: fewer evaluations, then this order);
  - **Z\*** = the member of {Z-twin, Z-twin-E, C_struct8, C_rand, C_beam, C_part, C_flat8} with the lowest mean S on
    the post-freeze AG-dev S–L run, three seed blocks (METHOD_V3 §5.2).
- **Pinned toolchain** (refine-logs/round3/TOOLCHAIN.md):
  - xschem `3.4.4_558_g6405ac4c` (prints "XSCHEM V3.4.5");
  - netgen 1.5.272; ngspice 41;
  - sky130A open_pdks 1.0.471;
  - IHP-Open-PDK v0.3.0, commit `5cccb161f7492697cfa52eb14dc03beb00bdca9e`.

## 3. Population, frame and sampling

### 3.1 Stage 1: enumeration (2026-10-14, text only)

- **Candidates:** non-testbench xschem `.sch` cells in public repositories with an open licence, each pinned at the
  last first-parent commit before 2026-10-14T00:00Z. Licence SPDX ids are recorded; repositories without a licence
  file are excluded.
- **Cells:**
  - cells with standard cells, digital blocks, pads, sources, simulator code or unresolved symbols anywhere in their
    closure are excluded;
  - eligible cells have 4–150 primitive symbol instances and ≥ 2 MOS.
- **Counting:** the toolchain-free scripts `mirror.py` and `enumerate.py`, which import nothing from the method code.
- **Dedup:** exact and near duplicates and forks within each pool; disjointness from the NSX-dev pool P0 (PDK
  collateral, PDK example libraries, templates, course material, vendor examples) by exact/near key.
- **Result:** 534 candidates from 69 projects; `candidates_stage1.json`, SHA-256 `66d1eb4e…3e077`. It is an input to
  stage 2 and is superseded by `candidates.json`.

### 3.2 Stage 2: netlisting, counting, isomorphism (2026-10-14/15; pinned toolchain, no method code)

- **Netlisting** (`netlist.py`):
  - xschem's own netlister runs headless on every candidate, P0 and stage-1 ceiling cell, in simulation mode and in
    LVS mode, against the pinned PDK;
  - the library path is the PDK `xschemrc`, the PDK primitive library, the directories that resolve the cell's own
    closure, then xschem's `devices`;
  - a run fails on a non-zero exit, a missing netlist, or an unresolved symbol or schematic;
  - **a cell whose netlist fails leaves the frame.**
  - gf180mcu cells are **out of frame**: the PDK is not installed (U1).
  - sg13cmos5l cells use the pinned `sg13g2_pr` symbols through a recorded alias **[lead]**.
- **Counting** (`count.py`):
  - an independent reader counts the flattened primitive devices of the simulation-mode netlist;
  - eligibility is re-checked on this count (4–150 devices, ≥ 2 MOS);
  - **the stratum uses this count:** S 4–10, M 11–25, L 26–45, XL 46–150; flat or hierarchical from the netlist.
- **Isomorphism** (`dedup.py`):
  - graph = devices labelled by kind, terminals labelled by role (MOS D/S symmetric), nets; parallel twins merged;
    exact isomorphism test;
  - candidates isomorphic to a P0 cell are **flagged** (`iso_P0`, novelty stratum), not excluded;
  - up to 10 cross-author isomorphic pairs (flat, 6–45 devices; P0 drawings allowed as partners; not copies) form the
    **ceiling pool**, and their candidate cells leave the frame;
  - in every isomorphism class one representative stays and the other members leave (`iso_dup`).
- **Result:** every disposition is listed in `candidates.json` (`candidates`, `excluded`, `out_of_frame`,
  `ceiling_pool`). Every frame cell carries the SHA-256 of both netlists, which locks the inputs.

### 3.3 The frame (draft hash above)

**274 cells, 61 projects, 49 author clusters** (sky130 195, sg13g2 79; flat 155, hierarchical 119).

| PDK | S flat | M flat | L flat | XL flat | S hier | M hier | L hier | XL hier | MVP H (≤ 80 devices) |
|---|---|---|---|---|---|---|---|---|---|
| sky130 | 57 | 40 | 15 | 5 | 4 | 21 | 23 | 30 | 71 |
| sg13g2 | 18 | 14 | 4 | 2 | 5 | 9 | 10 | 17 | 35 |

Supply per MVP stratum under the caps, without randomness (`draw.py --capacity`):

| Stratum | Cells | Projects | Authors | Cap-limited maximum | Quota |
|---|---|---|---|---|---|
| sky130/S | 57 | 23 | 19 | 35 | 8 |
| sky130/M | 40 | 26 | 22 | 34 | 8 |
| sky130/L | 15 | 13 | 11 | 15 | 8 |
| sg13g2/S | 18 | 9 | 9 | 14 | 8 |
| sg13g2/M | 14 | 8 | 8 | 11 | 8 |
| sg13g2/L | 4 | 4 | 4 | 4 | 8 |
| sky130/H | 71 | 17 | 13 | 25 | 4 |
| sg13g2/H | 35 | 7 | 7 | 11 | 4 |

- **sg13g2/L cannot be filled** (4 cells), and sg13g2/M and S are thin after the dev split. G-fill (§3.4) will move
  sg13g2 deficits to sky130.
- In 2,000 simulated draws with **synthetic** seeds (not beacon values; aggregate output only; `draw.py --simulate`):
  - the sample had 56 cells in 86% of draws and 49–52 otherwise;
  - mean fills were sg13g2/L 3.3, sg13g2/M 5.4 and sg13g2/S 6.8.

### 3.4 Sampling rules (`draw.py`, RULES; fixed now)

- **Dev split.** Projects of the frame are ordered by SHA256(project ‖ ρ_dev ‖ "dev"). The first ⌈0.15 · |projects|⌉
  (10 of 61) form **NSX-dev-B**: whole projects, development data from then on.
- **Test sample**, from the MVP-stratum cells of the other projects:
  - seed = SHA256(candidates_sha256 ‖ ρ_test ‖ "test");
  - one permutation of the cells by SHA256(seed ‖ cell id);
  - a single pass accepts a cell when its stratum has quota left and the caps hold: **≤ 2 cells per project and ≤ 4
    per author** over the whole sample.
- **Quotas.** {sky130, sg13g2} × {S, M, L} flat × 8 = 48, plus 4 hierarchical cells (≤ 80 devices) per PDK = 8;
  ≤ 56 in all.
- **G-fill.** The deficit of an under-filled stratum moves, in the fixed stratum order, to:
  1. the same tier of the other PDK;
  2. the adjacent tier of the same PDK (S→M, L→M, M→L then S);
  3. the adjacent tier of the other PDK.

  Each move is followed by another pass under the same caps. Every move is reported. The sample may hold fewer than
  56 cells.
- **Out of the sample:** the ceiling pool, NSX-dev-B, out-of-frame cells, and XL cells or hierarchical cells over 80
  devices.

### 3.5 Timeline and blinding

| Step | When | What becomes known |
|---|---|---|
| T1: `candidates.json` + `candidates.sha256` pushed | before 10-17 | the frame |
| R_dev = round(T1 + 24 h): dev split | ≈ T1 + 1 day | NSX-dev-B projects (development may use them) |
| `v3-method-freeze` | 10-28 | |
| `v3-io-freeze`, `v3-eval-freeze`; C\*, Z\* appended | ≤ 10-30 | |
| R_test = 33533812 (2026-10-31T00:00:00Z) | 10-31 | ρ_test; the sample can now be computed |
| `draw.py` (refuses to run without the three freeze tags and the matching hash); manifest and its SHA-256 pushed | 10-31 | the sample |
| One-shot runs | from 10-31 | results |

- **Blinding.** Before R_test nobody can know the sample, the user included: it depends on ρ_test, which does not
  exist yet. Method developers do not open frame cells outside NSX-dev-B before the draw.
- **Freeze slip.** If a freeze tag is pushed later than 2026-10-30T00:00Z, R_test moves to the first round at or after
  24 h after the last freeze push. The move is reported.

## 4. Conditions

- **C-raw (primary).** Built from the simulation-mode netlist whose SHA-256 is in `candidates.json`; a mismatch is a
  protocol deviation.
  - Removed: title, comments, paths and PININFO (directions become structured top ports).
  - Renamed: top cell to `top`, subckts to `cell_<k>`.
  - Device lines are shuffled, and auto-numbered instance names are renumbered within their letter class.
- **C-anon.** C-raw, plus:
  - every non-rail net, ports included → `n<k>`;
  - devices → `<letter><k>`;
  - typed rails kept.
- **C-hier (descriptive).** Hierarchical cells with per-instance parameter binding.
- **C-desc: dropped [lead].** It needed a README sentence written blind by a person before any run; there is no human
  writer and no custodian (U2, ROUND3_DECISIONS §3.1).

## 5. Methods

- **ANCHOR-v3**, 3 sample ids, cell mean.
- **Zero-LLM controls:** Z\*, Z-twin, Z-twin-E, C_struct8, C_rand, C_beam, C_part, C_flat8, and the label-stage
  controls including C\* (I3 Family P).
- **Continuity rows:** ANCHOR-r2 (C-raw, 1 sample, optional); Rules-BoN and Rules-BoN+L (legacy pool).
- **Trivial label policies:** none; all admissible nets; admissible nets with ≥ 3 pins; all name-admissible nets
  (C-raw only).
- **External generators:**
  - Weave: polarity-safe input for readability, true input for fidelity;
  - ELK: RIGHT, K = 1 and K = 4.
- **Factorial cells for §6.4:**
  - placement {r3 block-wise, elk_slot};
  - orientation {none, heuristic+local};
  - router {anchor, external = libavoid if certified on ≥ 90% of AG-dev by 2026-10-24, else ELK interactive}.

## 6. Hypotheses and outcomes

**Primary outcomes** (METHOD_V3 §4.1):
- X: crossings;
- **J = X + Lw** (headline; a label symbol counts as one crossing);
- B: bends;
- τ: Kendall τ-b against the designer drawing; MP: mirrored-pair F1 (pairs drawn mirror-symmetric by pin geometry,
  against the pairs the designer drew mirrored in the accepted reference);
- V: `verified` rate (ITT);
- runtime.

**6.1 R1 ingest coverage (primary).**
- Accepted / attempted cells per PDK × tier, by intent-to-treat.
- "ANCHOR ingests real open-PDK netlists" is claimed only if the author-clustered lower 95% bound is ≥ 0.85.
- The frame includes two cells whose netlists have known text defects (`malformed_lines`, `unbalanced_quotes`). If
  sampled, they count like any other cell.

**6.2 LLM credit (C-raw, primary; METHOD_V3 §5.3, §7.4).**
- **H-LLM-J:** mean per-cell J, ANCHOR-v3 < Z\*.
- **H-LLM-τ:** τ, ANCHOR-v3 > Z\*, with J non-inferior at 0.27. Computed on cells with accepted references; TOST
  ±0.10 is kept as a secondary reading.
- **Test:** one-sided α = 0.05, author-clustered sign-flip permutation (10,000 draws), Holm over the two routes,
  two-sided 95% CIs reported. X and Lw are also reported separately.
- **The paper's LLM claim** is only the route credited on development split C, confirmed or not here as it comes out.
- **Non-inferiority of V** at δ = 0.03.

**6.3 H3 (C-anon).**
- The H-LLM-J contrast and the C-raw − C-anon interaction.
- Tested only if ≥ 25% of cells have a selected ANCHOR drawing that differs from Z\*'s (placement hash, arrangement or
  label set).
- Otherwise reported as "not testable: the LLM channel is inactive without names". If H3 is null while 6.2 is
  positive, the paper states that the contribution depends on meaningful names.

**6.4 Attribution (primary family, Holm over 3).**
- H1: router anchor vs external.
- H2′: placement r3 block-wise vs elk_slot.
- H3′: orientation heuristic+local vs none.
- Outcome log((1 + X_a) / (1 + X_b)) by ITT with bounds.

**6.5 Designer agreement.**
- Mean τ-b (mean of axes; exact chance 0 under own-slot permutation) against the accepted designer drawing; τ_x and
  τ_y are reported separately. Device names of a drawing made from the C-raw input are mapped back to the designer's
  through the condition's rename map (renumbered auto-numbered names).
- Contrasts: ANCHOR-v3 vs Z\*; ANCHOR-v3 vs Weave and vs ELK (Holm over 2).
- Each method's own-slot permutation p-value.
- **Ceiling:** the human-human value on the ceiling pool, with CI and the ratio to the ceiling, only if ≥ 6 ceiling
  pairs are *verified* (both references pass §7). Otherwise designer agreement is reported as between-method
  contrasts only, with no "close to designers" language.
- The ceiling pool holds **7 isomorphic cross-author pairs**:
  - all MOS-only cells of 6–8 devices (logic-gate-like);
  - 4 of them pair a candidate with a P0 drawing;
  - 4 pairs mix PDKs (sky130 with sg13g2).

  The paper states this composition next to any ceiling number. The redraw task is removed (U2).

**6.6 Secondary.**
- Fidelity among accepted cells (`exact_topo`, `exact_bound`, `exact_attr`, `verified` at L2 for every method).
- Independent L1 for ANCHOR via xschem's netlister and netgen.
- J and X vs Weave/ELK.
- ARI, pin-geometry MP F1 and terminal-order agreement.
- Label-style F1 on C-anon, next to every trivial policy and the designers' own density. It is computed only with ≥ 20
  designer label nets in ≥ 10 cells; "designer-like" only if ΔF1 ≥ 0.05 over the best trivial policy and the best
  zero-LLM control, with a bootstrap lower bound > 0.
- Per-rule designer compliance (≥ 0.90 and lower bound ≥ 0.80).
- Strata, all descriptive: PDK, tier, novelty (`iso_P0` flag; isomorphic / near / novel against development sets),
  class seen/unseen, post-cutoff.

**6.7 Component replication (descriptive).**
- The METHOD_V3 §3 drop-one matrix on NSX-v1 C-raw for the components frozen in.
- Reported as it comes out, with no decision attached.

**H-core (secondary).** J, ANCHOR-v3 vs Rules-BoN+L, one-sided.

## 7. References and quality screen (no human raters, U2)

**References:**
- (a) the repository's committed netlist, where one exists (packed in stage 1);
- (c) the stage-2 xschem re-netlist under the pinned PDK, hash-locked in `candidates.json`.
- Layout-extracted netlists (b) are not available: the pinned sky130 subset has no layout or magic tech files.

If (a) and (c) disagree under the frozen netgen setup, the cell is `ref_inconsistent` and is not used as exactness
evidence.

**A reference drawing is accepted** (mechanical screen only) if:
- the frozen reader's extraction equals xschem's on topology, device class, W, L, nf and m/mult;
- its pin coordinates match xschem's: every device pin's coordinate, as read, lies on a wire (end point or segment), a
  junction, a label or another pin of the net that xschem's netlister assigns to that pin (METHOD_V3 §4.4);
- `wired_pin_share` ≥ 0.5 (share of device pins attached to at least one wire segment).

Rejected references form their own stratum. Hierarchical cells are excluded from §6.5.

## 8. Analysis rules

- **Statistics:** author-clustered bootstrap (10,000) and sign-flip permutation; Holm within each family.
- **Failures:** rejects, timeouts and undecided verifications are failures under ITT, with denominators per stratum.
- **Paired geometric tests** use cells where both methods drew; excluded counts are reported.
- **No equivalence claim** from a non-significant difference.
- NSX is too small for non-inferiority at the AG label margin; the label-stage comparison on NSX is reported with CIs
  only.

## 9. Deviations

- Any fix after the draw is reported as a separately labelled re-run, never a replacement.
- A leak of the sample to method developers before R_test is impossible by construction. Opening a frame cell outside
  NSX-dev-B before the draw is recorded as a protocol deviation.
- **Recorded rule history (stage 2, before any sample, run or result existed):** the first isomorphism rule excluded
  every candidate isomorphic to a P0 cell and paired candidates only. It gave 3 ceiling pairs and removed 41
  candidates, mostly small logic gates isomorphic to IHP standard cells. It was replaced by §3.2's rule because I8
  treats novelty against development as a reported stratum, not an exclusion.

## 10. Exposure statement

**Stage 1:**
- The team saw repository and directory names, symbol names and per-cell device counts.
- It saw no drawings and no results.

**Stage 2:** the toolchain processed every cell. The person running it saw:
- aggregate counts;
- the unresolved symbol paths of the 15 cells whose netlisting failed (all out of the frame);
- isomorphism-class summaries (sizes and device-kind counts);
- for three frame cells, the masked token structure of a few netlist lines, while fixing the counter (identifiers
  hidden; parameter keys and symbol names visible): `c_337a95e4165d`, `c_78541b2770e9` and `c_e248e6ad8c40`
  **[lead]**.

**No drawing was opened, rendered or read by a person, and no method was run.** The sample is drawn mechanically, from
a hashed list, with public beacon values that did not exist when the list was published.

---------------------------------------------------------------------------------------------------------------------

## Part A (development-exposed; fixed before the freeze)

- **Development splits** T (tuning) and C (decisions), rule `sha256("m3-split|" + id)`, as in METHOD_V3 §4.4.
  NSX-dev-B cells are in C.
- **Component acceptance:** activity, effect, no harm and robustness on C (METHOD_V3 §4.5). A failing component gets
  one pre-declared redesign, then it is removed.
- **LLM credit routes** H-LLM-J / H-LLM-τ on C against Z\*_dev, Holm over the two (METHOD_V3 §5.3). The C-anon
  activity check is on AG `anon_raw`.
- **Round-2 label picker** (I3 L1/L2): analysis on cached replays, Part A as registered on 2026-10-14. λ sweep (L3) on
  v3 pools. Drop-one ablations only on circuits that contain the structure.
- **Reporting.** Factorial results on AG-dev, AG-test and ALIGN core are labelled exploratory.

---------------------------------------------------------------------------------------------------------------------

## Items for the lead before T1 (each changes `candidates.json`, its hash, or this text)

1. **sg13cmos5l alias.**
   - The cells reference `sg13cmos5l_pr`, which IHP-Open-PDK v0.3.0 does not contain. They are netlisted with the
     pinned `sg13g2_pr` symbols and flagged `pdk_alias`.
   - 2 frame cells (sg13g2/M, sg13g2/H) and 4 P0 cells use the alias; 3 more alias candidates failed anyway
     (`cap_cmomf` is not in v0.3.0). The alternative is to exclude the 2 frame cells.
2. **Ceiling pool with P0 partners** (§3.2, §6.5).
   - Default: on; it gives 7 pairs.
   - Candidate-only pairing gives 3 pairs, below the gate of 6.
   - Either way the pairs are small MOS-only gates, so the ceiling is weak evidence for analog cells.
3. **Within-project isomorphic duplicates are collapsed** (51 cells), in addition to the cross-project ones (15). The
   task named cross-project dedup; collapsing within projects keeps the same circuit from entering the sample twice
   under the 2-per-project cap.
4. **Two-round beacon.**
   - R_dev ≈ T1 + 1 day gives NSX-dev-B in time for the G3 ingest gate (10-27) and METHOD_V3's split C.
   - R_test after all freezes keeps the test sample unknowable before the freeze.
   - The plan's single round at T1 + 24 h would reveal the sample before the freeze, which ROUND3_DECISIONS §3.1
     forbids.
5. **C-desc dropped** (no blind human writer).
6. **The three exposed frame cells** in §10: disclose and keep (default), or exclude before T1.
7. **Push the full `candidates.json`** (cell paths) to the repository, or only its hash. The draw needs the file.
