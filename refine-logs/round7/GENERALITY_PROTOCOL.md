# Round 7: generality test on unseen circuits (protocol, fixed before the sample exists)

The user's request (2026-11-01, `refine-logs/round7/HANDOFF.md` §1): after the layout fixes, test generality on a batch
of circuits the framework has never seen, and confirm that the framework is good enough.

## 1. The circuits: the NSX-v1 frame (locked in round 3)

- `data/locked/nsx_v1/candidates.json`, sha256 `d2f8706f5769dc4ee41f6cb7eafaed8f9b6f028623fac3c9665073dbb496da07`,
  committed in `65b62d4` on 2026-10-14 (before rounds 4-7). 274 human-drawn xschem cells (sky130 195, sg13g2 79) from
  61 projects / 49 author clusters of public open-licence repositories, each pinned at a commit, with the sha256 of
  every closure file and of xschem's own netlist (`prereg/NSX_v1.md` §3).
- Never used for development: rounds 4-7 tuned on ALIGN only; nobody opened a frame cell (`prereg/NSX_v1.md` §10 lists
  the only exposure: the masked token structure of a few netlist lines of three cells, in round 3).
- The pipeline (`scripts/r7_nsx/`) was built and tested on the NSX-dev pool P0 only (disjoint from the frame by
  repository and by exact / near duplicate keys); its scripts refuse frame cells until the draw.

## 2. The method under test (frozen before the draw)

- The round-7 framework at the commit tagged `r7-generality-freeze` (pushed before the sampling beacon round exists):
  `scripts/r4_run_designer.py --arms <ARM> --seeds 0`, LLM-free, the same arm as the final ALIGN run of round 7.
- Timeout 1800 s per cell; a timeout or an exception is a failure (intention to treat).
- Nothing in the framework is changed between the freeze and the end of the one-shot run. Any fix after it is a new,
  separately labelled run (§6); the one-shot numbers are never replaced.

## 3. The sample

The registered sampling rules of `scripts/nsx_tools/draw.py` (`prereg/NSX_v1.md` §3.4) are applied unchanged:
NSX-dev-B = the first 10 of 61 projects ordered by SHA256(project || rho_dev || "dev") (excluded from the sample); test
sample = one pass over the MVP-stratum cells of the other projects ordered by SHA256(seed || cell id), seed =
SHA256(candidates_sha256 || rho_test || "test"), quotas {sky130, sg13g2} x {S, M, L} flat x 8 + 4 hierarchical (<= 80
devices) per PDK, caps <= 2 cells per project and <= 4 per author, G-fill as registered. Randomness: drand quicknet
(chain `52db9ba7...e971`, genesis 1692803367, period 3 s).

Deviations from the round-3 registration, recorded here before the draw:
1. The v3 freeze tags (`v3-method-freeze`, `v3-io-freeze`, `v3-eval-freeze`) were never made: round 4 replaced the v3
   study. The freeze for this test is `r7-generality-freeze`; `draw.py`'s tag check is applied to that tag instead (a
   wrapper, `scripts/r7_nsx/draw_r7.py`, which imports `dev_split` and `draw_test` from the locked `draw.py`).
2. R_dev: T1 is taken as the committer time of `65b62d4` (2026-10-14T18:13:06Z; the push time is not recorded), so
   R_dev = round(T1 + 86400) = 33094874.
3. R_test: the registered round (33533812, 2026-10-31T00:00:00Z) is already public, so it cannot blind a freeze made
   on 2026-11-01 or later. R_test = the first quicknet round at or after the freeze push + 600 s (the registered rule
   moves R_test after a late freeze in the same way, with 24 h; 10 minutes is enough for a beacon that did not exist at
   the push). The push time and both rounds are written to `refine-logs/round7/GENERALITY_RESULTS.md`.
4. Conditions: C-raw only (no LLM in the method, so the LLM hypotheses of the v3 study do not apply).
5. (2026-11-02, before the draw) This session's git proxy refuses tag pushes (four attempts: "remote end hung
   up"; branch pushes work). The freeze is therefore published as a commit on the working branch
   `claude/stoic-goodall-lxvczv` that adds the marker file `data/locked/nsx_v1/r7_freeze.json` (naming the tag);
   the local annotated tag `r7-generality-freeze` points at that commit; T_push is the completion time of that
   branch push, checked against origin. `draw_r7.py` accepts this form (the tagged commit must be on origin's
   branch and carry the marker) and records it in the manifest (`freeze_pushed_via`).

## 4. Measures (all computed for every sampled cell)

1. Ingest: the cell's input is built (C-raw from the locked xschem netlist; the netlist re-made here must match the
   locked sha256, or the mismatch is reported and the cell is still run on the re-made netlist).
2. Certified: a drawing is produced and verified (the project certificate), re-verified from the saved file, and
   independently name-bound (xschem + Netgen against the input).
3. Electrical equivalence: `scripts/r6_ngspice_check.py` (DC + AC at every terminal, port currents, parameters,
   structure; mutation test: 12 terminal moves, a gate / drain swap, a value scaled, a size doubled, a model flavour
   swap must be detected; a drain / source swap and a reshuffled renamed netlist must not).
4. Layout agreement with the designer's own drawing: DF (the round-5 metric used for ALIGN; reference geometry read
   from the designer's .sch by the frozen reader, `scripts/r7_nsx/annotate_from_sch.py`), with its terms.
5. Visual defects: every drawing next to the designer's drawing in a plain review deck (netlist | ours | designer);
   two independent reviewers (agents) list defects a reader would notice (overlaps, unreadable text, wires through
   symbols, labels instead of short wires, confusing crossings), each defect checked against the image.
6. Runtime per cell.

## 5. What "good enough" means (fixed now)

- Hard requirements (a single failure is a framework flaw to fix): every sampled cell certified and ngspice-equivalent,
  every mutant as expected.
- Layout: the mean DF on the sample is reported next to the ALIGN mean of the same framework; no claim of "designer
  quality" unless the sample mean is within 0.10 of the ALIGN mean and fewer than 10% of the cells score below 0.30.
- Visual: no severe defect (overlap of symbols / text, a wire through a symbol, unreadable labels) in any drawing.

## 6. After the one-shot run

Failures and defects are diagnosed by cause and fixed by general rules (never per cell), with the no-regression gate
on all 55 ALIGN pairs AND the sampled cells. The fixed framework is then re-run on the sample (labelled "after fixes")
and confirmed on a second, fresh sample: the same rules applied to the remaining frame cells with a new beacon round
after the push of the fixed framework (`r7-generality-freeze-2`).

## 7. Implementation details fixed before the freeze (2026-11-02)

- One command runs §4.1-4.4 and 4.6 on the drawn sample: `scripts/r7_nsx/run_sample.sh <manifest> <dir> 3` (README
  "The one-shot run"), in the ALIGN gates' solver environment (refused otherwise), 3 runner processes on the
  container's 4 cores. The 1800 s timeout is enforced per cell (one runner per cell under `timeout`, exit codes in
  `logs/run_rc.txt`). The framework's own search budget is 900 s of wall time per cell
  (`results/round3b_final/formal_v4/manifest.json`); a cell that reaches it (`budget_status: time_limit`) returns the
  best verified drawing found so far, so its result can depend on machine load - such cells are listed.
- §4.5, visual review: `scripts/r7_nsx/review_tiles.py` renders every drawing (full view plus overlapping zoom tiles
  at 1.6 px per drawing unit) and the designer's drawing. Two reviewer agents (A, B; separate workflows, neither sees
  the other's output; cells in batches of 5, B in reverse order) open every image of every cell and list the
  defects of OUR drawing. Severe: two symbols overlap; text overlaps text, a symbol or a wire so that it cannot be
  read; a wire runs through a symbol body; text cut off or unreadable in the zoom tiles; a pin or wire end visibly
  left unconnected, or a floating rail / ground glyph. Minor: a net drawn as labels where a short wire would be
  clearer; crossings that make a path hard to follow; long detours or crowding; odd orientation; internal-looking
  text (e.g. `n2s_b=...`, a PDK resistor's body net). Arrangement differences from the designer's drawing are not
  defects (one sentence per cell). Every severe claim is then checked against its image by a verifier agent
  (confirmed / refuted, or downgraded to minor). Reported: per cell the confirmed severe defects, the minor ones,
  and the two reviewers' readability grades (1-5).
- Development on NSX-dev P0 only, before the freeze: the generality fixes P1-P8 and the follow-up (REVIEW_4 G1-G7),
  and the hierarchical-cell fixes found on the four hierarchical P0 cells (bootstrap switch, inverter_top, switch
  array, bandgap): pragma-restored hierarchical paths (reader), sub-cell pin comments read as ports, defined
  subcircuit names that read like expressions, PDK passive body nets through sub-cell pins (framework, commits
  3788988 and 1294768, ALIGN gate g7), and the evaluation scripts' sub-cell handling (C-raw check, rename map,
  reference annotation, ngspice name match, BJT lines); BJT and diode support in the ngspice check (the bandgap:
  UNSUPPORTED -> equivalent); the search's 900 s budget also bounds a drawing in progress (a 42-transistor switch array timed
  out at 1800 s: one candidate's ten failing routed rungs; past the budget the remaining routed rungs and rip-up
  rounds are skipped and the all-label fallback is drawn; no ALIGN job reaches the budget). An input-side check of
  all 101 usable P0 cells (mirror, netlist, ingest, reference, C-raw) ran before the freeze: 97 ingested, all 97
  C-raw checks pass, 95 references accepted.

## 8. Freeze 2 (protocol §6; written before the second sample is drawn, 2026-11-02)

- Method under test: the framework at the commit that adds `data/locked/nsx_v1/r7_freeze2.json` (local tag
  `r7-generality-freeze-2`, published like freeze 1 by deviation 5), production arm `rules+r5+r7`, seed 0,
  LLM-free. It differs from freeze 1 by the fixes of `GENERALITY_RESULTS.md` §5.1 and §5.3: F1 (per-terminal MOS
  parameters travel with a drain / source exchange), F2 (unresolved multiplicity), F3 / F3b / F4 (ports: bus lists,
  repeated pins), F5 (IHP RF devices), V1 (preview renderer: net-label side), L1 (transmission gates and
  channel-free MOS are never inverter-column halves or seed members), L2 (LC-tank supply). V4 and V5 were tried and
  reverted (gate g10). Gate before the freeze: all 55 ALIGN pairs (g11).
- Measures as in §4, with the checker changes made before the draw: F3' / F6 (name binding reads continued
  `.subckt` lines; C-raw check: sub-cell expressions, the loader's port rule, xschem spelling), F7 (ngspice: per-
  terminal parameters compared by terminal; each side simulated in the original's device order and orientation, so
  a multistable cell cannot flip state between equivalent decks), F8 (Netgen: the original deck's ports in xschem's
  pin spelling).
- The second sample: `scripts/r7_nsx/draw_r7.py --freeze-tag r7-generality-freeze-2 --marker
  data/locked/nsx_v1/r7_freeze2.json --exclude-sample data/locked/nsx_v1/r7_sample.json`: the locked rules of §3
  applied to the frame without the first sample's 51 cells, R_dev as before (the dev split depends only on T1),
  R_test = the first quicknet round at or after T_push(freeze 2) + 600 s. One run (`run_sample.sh`, 3 workers),
  the visual review of §7 on its drawings, all numbers reported as the second sample's one-shot result. The first
  sample is re-run on the same code afterwards (labelled "after fixes, freeze 2").
