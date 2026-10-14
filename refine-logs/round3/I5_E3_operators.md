# Frozen operator list for the validation experiments (V3 / I5 E3, I1 X1-X2, I2 E1, I7 E4a)

Status: **FROZEN 2026-10-14 (EVAL-A / WP-V), before any V3 run.** Changing an operator, an expected verdict or a corpus
after this commit is a protocol deviation and is reported as one. No expected rates are written (I5 §8.4): every
operator states only what the correct verdict is, so that each verifier (the r3 certificate, the round-2 contract,
unlabeled isomorphism, Weave `verify.js`, netgen) can be scored against it.

Governing documents: `refine-logs/ROUND3_DECISIONS.md` (amendment 2: "LVS-grade" only after netgen agreement is
measured), `refine-logs/round3/I5_design.md` §8.4, `I1_design.md` §7 X1/X2, `I2_design.md` §7 E1, `I7_design.md` E4a,
`ROUND3_PLAN.md` §4.4 V3/V4. Implementations: `scripts/i1_mutate.py` (drawing-side operators), `scripts/i1_oracle.py`
(raw-text operators, ngspice oracle), `scripts/mutation_verify.py` (E3 harness: operators x verifiers x oracle),
`scripts/oracles/` (ngspice, netgen, draw.io, Weave wrappers). Operator ids below are the ids those scripts emit.

## 0. Verdict vocabulary and declared semantics (fixed in advance)

- **S (semantic)**: the edited artifact is a different circuit; every verifier must reject it (a pass is a false
  accept).
- **B (benign)**: the edited artifact is the same circuit; every verifier must accept it (a reject is a false alarm).
- Levels of the r3 certificate (ROUND3_PLAN §2.4): `bound` requires the instance-name bijection and port binding;
  `electrical` is LVS with parallel merging (netgen `property parallel enable`).
- **m=2 vs two parallel devices** (H2): `bound` = S (different instance set), `electrical` = B. Both verdicts are
  reported; disagreements with netgen are categorised, never re-labelled.
- Truth is the operator's declared class, adjudicated where an independent oracle disagrees (netgen for netlists,
  ngspice dumps for raw decks, the draw.io editor-model oracle for E4a edits); adjudication records are kept.
- Corpus (I5 §8.4, ROUND3_PLAN V3): ANCHOR draw.io and I7 exports, Rules-BoN+L, ELK and Weave-adapted drawings on
  ALIGN 33 and LTspice core 46 (AG only for the name-fault classes N*); attribute operators only on circuits with real
  attributes (ALIGN, NSX, LTspice after I7). The 8 flagged LTspice circuits (K / `.function`) are reported separately.

## 1. LVS error classes (source: netgen and Calibre LVS documentation: "net short / open, device missing or extra,
##    device type mismatch, property mismatch, pin mismatch")

| Id | Operator (applied to the extracted netlist of a drawing, or as the equivalent drawing edit) | Class |
|---|---|---|
| L1 | net short: merge two distinct non-rail nets | S |
| L2 | net open: split one net into two (one pin moved to a fresh net) | S |
| L3 | device missing: delete one device | S |
| L4 | device extra: add one device (copy of an existing one on fresh nets, or across two existing nets) | S |
| L5 | device type mismatch: nmos<->pmos, npn<->pnp, R<->C | S |
| L6 | property mismatch: W, L, M, nf or value changed (x2, /10, or the next E12 value) | S |
| L7 | pin (port) swap: two named top-level ports exchanged | S |
| L8 | pin (port) mismatch: a named port renamed to a name absent from the reference | S |

## 2. Image-to-netlist error classes (sources: AMSnet, Masala-CHAI and Netlistify error analyses)

| Id | Operator (drawing-side) | Class |
|---|---|---|
| P1 | missed junction: a junction dot removed where three wires meet at a T (the stub end stays on the wire) | B (a T without a dot still connects in our convention) -- reported separately; dot removed at a 4-way crossing: S |
| P2 | phantom junction: a dot added at a proper crossing of two different nets | S |
| P3 | label typo: one net-label instance renamed by an edit distance of one (to a name not in the circuit) | S |
| P4 | wire end short of a pin: a wire end moved 4 px away from the pin it attaches to | S |

## 3. I1 drawing-side semantic mutants M1-M10 (I1 §7 X1)

| Id | Operator | Expected failing check | Class |
|---|---|---|---|
| M1 | swap the complete device texts and data between two same-kind devices | exact_full = False (B) | S (B when the devices are attribute-identical automorphs: then excluded) |
| M2a | visible value edited | S==D | S |
| M2b | stored value edited (n2s data only) | A fails, or S==D (literal label) | S |
| M2c | visible and stored value edited consistently | A | S |
| M3 | attribute text moved next to the neighbouring symbol (offset) | visible_full = False (G4) | S |
| M4 | hidden style: noLabel, fontColor=none, textOpacity=0, fontSize <= 5, visible=0, hidden layer, contrast < 3:1 | G1/G2 | S |
| M5 | object data differs from the visible text (literal label) | S==D | S |
| M6 | wire end re-attached to another pin | T | S |
| M7 | header edit: .param value, .model parameter, K coefficient, an analysis line deleted | C1/C2 | S |
| M8 | n2s_ref_ctrl retargeted together with its visible text | R | S |
| M9 | device duplicated by copy/paste | B, lint | S |
| M10 | n2s_v cache edited without its expression | StaleValue | S |

## 4. I1 benign edits B1-B9 (I1 §7 X1; every verifier must keep its verdict)

| Id | Edit | Class |
|---|---|---|
| B1 | draw.io desktop re-save, headless (`scripts/oracles/drawio_runner.py resave`) | B |
| B2 | Edit-Data wrap of a cell into `<UserObject>` / `<object>` | B |
| B3 | label HTML rewritten as `<div>` / `<br>` / `&nbsp;` / `<span style>` | B |
| B4 | text box moved by less than the G4 margin | B |
| B5 | font family change; size >= 6 px | B |
| B6 | whole-drawing translation | B |
| B7 | layer reorder | B |
| B8 | compressed save (deflate + base64 diagram) | B |
| B9 | symbol moved together with its wire endpoints | B |

## 5. I2 name faults (I2 §7 E1(b); applied to the drawing's visible names; AG included)

| Id | Operator | Class |
|---|---|---|
| N1 | port swap (two port names exchanged) | S |
| N2 | port renamed to an unknown name | S |
| N3 | internal label-net swap (two label nets exchange names everywhere) | S |
| N4 | rail swap (two named rails exchange names) | S |
| N5 | ground text erased (a named ground such as VSS becomes node 0) | S when the reference has a named ground distinct from 0 |
| N6 | device swap (two same-kind device names exchanged) | S, except anchor-preserving automorphisms (reported) |
| N7 | device renamed to an unknown name | S |
| N8 | device name erased | S |
| N9 | device name duplicated | S |
| N10 | connectivity control: two nets merged | S |
| N11 | benign: translate, mirror (attachments mirrored), HTML markup around names, a free note naming a net far away, reference-side MOS d/s swap, R/C/L p/n flip, device order reversed, invisible reference nets renamed, names upper-cased (SPICE) | B |

## 6. I7 editor actions (I7 E4a; applied with draw.io's own editor code where the harness exists, else as the
##    equivalent file edit, which is reported as such)

| Id | Action | Class |
|---|---|---|
| E1 | move a symbol (wires follow; leftover waypoints) | B |
| E2 | reroute a wire (same endpoints) | B |
| E3 | flip / rotate a symbol with its wires re-attached | B |
| E4 | add a free note | B |
| E5 | compressed save | B |
| E6 | delete a wire | S |
| E7 | re-attach a wire end to another pin | S |
| E8 | swap two port labels | S |
| E9 | value typed into the visible label | S |
| E10 | Edit-Data value / model change | S |
| E11 | add a part from the electrical palette | S |
| E12 | delete a part | S |
| E13 | copy/paste a duplicate device | S |
| E14 | rename a label consistently (internal nets: B; onto another existing net name = merge: S) | B / S as stated |
| E15 | rename a controlling source (dangling F/H reference) | S |
| E16 | flip a coupled winding (K dot side) | S |
| E17 | drag a label onto the adjacent wire (I2 E1(d)) | S |

## 7. Hard semantics-preserving cases (I5 §8.4)

| Id | Case | Class |
|---|---|---|
| H1 | MOS source/drain permutation (with pin-attached areas swapped together) | B |
| H2 | m=2 vs two parallel devices | bound: S; electrical: B (declared in §0) |
| H3 | resistor (R/C/L without K or ic=) terminal swap | B |
| H4 | consistent renaming of anonymous (internal, unlabelled) nets | B |
| H5 | unit spellings: 1k / 1000 / 1e3; 1Meg / 1e6 (and Spectre 1M = SPICE 1Meg) | B |

## 8. I1 raw-text operators (I1 §7 X2; applied to the input deck text, never through our IR; oracle = ngspice-41
##    `listing e` + `show` dumps, `scripts/oracles/ngspice_dump.py`; reported as parser sensitivity, not verifier
##    soundness)

| Id | Mutant | Class |
|---|---|---|
| X2-1 | numeric value x2 | S |
| X2-2 | numeric value x10 | S |
| X2-3 | numeric value /10 | S |
| X2-4 | `Meg` <-> `M` (SPICE: mega vs milli) | S |
| X2-5 | Spectre `M` <-> `m` | S |
| X2-6 | model name swapped with another model of the deck | S |
| X2-7 | delete one `k=v` instance parameter | S unless it equals the default (then B; reported) |
| X2-8 | add `m=2` | S |
| X2-9 | X-instance parameter or scoped `.param` changed | S |
| X2-10 | `.model` parameter changed | S |
| X2-11 | F/H control source retargeted | S |
| X2-12 | K member or coefficient changed | S |
| X2-13 | independent source value changed | S |
| X2-14 | MOS D<->S swap without swapping the areas | S when ad/as or pd/ps differ, else B |
| X2-15 | E/G control-pin swap | S |
| X2-B1 | `1k` <-> `1000` <-> `1e3` | B |
| X2-B2 | key and name case in case-insensitive dialects | B |
| X2-B3 | `k=v` order permuted | B |
| X2-B4 | explicit default added | B |
| X2-B5 | `.param` indirection (value replaced by a new parameter) | B |
| X2-B6 | MOS D<->S with areas swapped | B |
| X2-B7 | R/C/L end swap | B |
| X2-B8 | Spectre `r=1M` <-> SPICE `1Meg` | B |
| X2-B9 | nfin edits are reported separately (rejected by BSIM4 in ngspice, I1 decision 11) | -- |

## 9. User counterexamples (I5 §8.4 (d); ROUND3_PLAN §4.1; used as given, named cases in V3/V4)

| Id | Case | Class of the reported failure |
|---|---|---|
| U1 | divider values (the drawing must keep R values; a value change must be caught) | S |
| U2 | MOS model / W (model or width changed must be caught) | S |
| U3 | CCCS control (the controlling source reference must be kept and checked) | S |
| U4 | vinp / vinn swap (port binding) | S |
| U5 | six-statement B/S/K deck (`silently lost ['B1', 'S1', 'K1']`): every statement accounted for, none dropped | S (loss) |

## 10. Reporting (no expected rates)

Per operator and verifier: n, false accepts (S passed) with the Clopper-Pearson upper bound, false alarms (B
rejected); confusion matrices of every verifier against the oracle; Cohen's kappa vs netgen; McNemar exact between
paired verifiers; every oracle/verifier disagreement root-caused and listed. The r3 certificate is called
"LVS-grade (agrees with netgen)" only if it agrees with netgen on the frozen corpus; the comparison itself claims no
novelty (I5 §8.4 rule; go/no-go 2026-11-01).
