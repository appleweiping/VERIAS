# M3 development log (METHOD_V3 §6.1: every decision rule is written here before its run, with the date)

Owner: WP-M3 (method agent). Engine: the probe engine `probe/m3` (branch `r3/M3`), deployed read-only to
`pw-server:/media/lenovo/data2/netlist2schematic/r3/m3/engine` with `GIT_HEAD` and `MANIFEST.sha256`.

## 2026-10-14 (written before any run below)

### Splits (§4.4)
- `data/splits/dev_splits_r3.json`, sha256 `fb36c4dd389f6279566c6feb7a9d71ef56cbc11889cc604b725292910c384710`
  (also in `data/splits/dev_splits_r3.sha256`). AG-fresh equals the 10-15 dry run id for id (`dryrun_ids_equal`).
- WL hash: the dry-run WL of `r3/m3v3rev/fresh.py` (production `canon` WL did not exist; WP-K re-derives, production
  list wins, any difference to be logged here).
- NSX-dev-B: pending the G1 beacon draw. ALIGN VCOs (4): descriptive, not loadable by the round-2 loader.
- LTspice: 54 files = 52 circuits; two ids occur twice (the same .asc in two folders, strictly equivalent netlists);
  one id each (first by path). Found while checking F5 (the first F5 T draw contained one id twice); the split file
  was regenerated (the earlier hash ca55d1da...41c6 is superseded; nothing had been run on it).
- Transfer set: 40 lowest sha256("m3-transfer|" + id) among AG-fresh-C M/L and flat P0-C M/L cells; a P0-C cell that
  has not joined C's G panel by 10-22 18:00 is replaced by the next lowest eligible circuit; frozen with C.

### Probe-engine choices recorded before F5 / iteration 0 (implementation choices, not tuned on outcomes)
- Gate: round-2 `strict` equivalence on the emitted draw.io file, inside the RoleMap rail context, through the
  round-2 pitch ladder and all-label fallbacks. `strict` implies `exact_nobulk`, the §6.1 fallback gate. Switch:
  `ProbeConfig.gate`.
- `hard` in K = symbol body overlaps + wires through symbol bodies (round-2 collision counters) until WP-K's
  ownership/collision terms (I1 D5) exist.
- Relation devices (I6 'loose': capacitors bridging stages) are owned by the design level and placed by `compose`
  in the gap column after the leftmost main-band block they join (§2.8); they are not blocks of any stage-union
  partition. ZL/ZLM use level units that cover every device.
- part (i): the single best merge of two ZS-adjacent stages (most shared non-rail nets, union <= K_max); the I6
  prototype records no merge/split margins. part (ii): target block count ceil(k/2) of the k ZS blocks until the
  LLM's median block count on T exists (10-17 onward).
- beam: neighbours are not re-decorated (decorate would undo band moves); a neighbour whose placement is already in
  the pool is skipped at no cost.
- Twin latency bonus: the per-tier constant dE (S 73, M 11, L 4) with t_prox net of the *recorded tier median*
  (0 in iteration 0); the circuit's own measured t_prox is logged only (runs stay load-independent).
- Twin mix used where one mix is needed before 10-23 (F5): `prox+beam+part` (provisional; the choice is made on
  10-23 on T by the §2.4 rule).
- ANCHOR arm: no LLM call exists in this package; the arm runs on cached PLAN_V3 answers only (none exist before
  10-17), so every ANCHOR row before then is an ITT cache-miss row (= twin mix slots).

### F5 go/no-go (§6.6), run on the deployed engine
- Circuits: the 12 smoke circuits + 20 T circuits = the lowest sha256("m3-f5|" + id) among T's G-panel circuits
  (AG-dev S-L, ALIGN <= 45 devices, LTspice) that are not smoke circuits.
- Two complete runs (A, B), `anchor_v3_twin`, seed block 0; byte identity = every row field except wall-clock
  timings (incl. the draw.io sha256 of the selected drawing).
- Effort: R_eff = det_sum + n_eval * t_eval(tier, E23 constants) + t_prox, and the measured effort
  (det_sum + measured evaluation seconds + t_prox); gate: M tier <= 400 s per row-block.

### Iteration 0 (§6.2 10-16 row): zero-LLM, T, seed block 0 -- no decision (T is tuning)
- Rows per circuit: the Z-twin for each of the 8 twin-mix candidates (bonus dE; Z-twin-E from the 12-move snapshot),
  C_level, C_proxy, C_struct8 (extra pre-read for M8); backbone rows at single-candidate level (decorated ZS at seed 0,
  default pairs, no moves, no labels): M2 flat, M3 local rows, M4a, M4b, M5, M6, M7 off / soft-all, M11, M14, M16,
  M17; tie frequency (S1) and bonus utilization (S8).
- Circuits: T's G panel (AG-dev S-L 90, ALIGN <= 45 devices, LTspice 54) + ALIGN 46-100 devices (descriptive).
  Not run: AG-dev XL (descriptive, later), AG anon_raw (C-anon checks need LLM rows), P0-T (needs WP-I's
  PDK-to-primitive converter).
