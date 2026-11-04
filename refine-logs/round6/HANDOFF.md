# Round 6 handoff: easier ALIGN pairs, fixes by cause, ngspice verification (read this first)

Continues round 5 (`refine-logs/round5/HANDOFF.md`, same environment §4b: cloud container, `/tmp/claude-0/env.sh`).
Keep §4 and §5 current after every step.

## 1. The user's request (verbatim, 2026-11-01; governs round 6)

> align里面除了这39个，有没有小难度的图和中等难度的网表和正确对应图加进去，让我们的framework来测试一下，他是否过关。也放进ppt。因为目前的39个，虽然ppt要保留，但是因为复杂，很难人工比对。做完改进framework，令所有的电路图都能够通，也就是你之后要做的是先针对framework进行修复和改进，然后让我们这个framework根据网表生成出来的电路图，跟真实他数据库里整理出来的网表所对应的对的官方电路图相同，除非他本身有问题，做到校对和修正，然后同时，你把每一个整理好，分别是网表，我们的framework产生的电路图，他的对的官方的电路图，这样作为ppt的一页。之前的那些ppt你不用管，我们重新弄一个ppt，不用花里胡哨的，就按我需求去做即可，然后我希望你能做到就是说彻底的改好，而不是说改了这个另外一个错了，或者改了这个错了那个错了，我会在你自己改好framework之后，交付ppt（网表，我们framework产生的图，他们对应网表官方正确的图）后，我会自己进行人工比对，然后告诉你哪里有问题，你再做好所有的对应修改framework，然后再看，直到没有任何问题。做完这些后，我们之前提到virtuoso做验证，但是我们现在没有，但是ngspice是我们可以用的，用这个来做验证，确保我们的framework没有任何瑕疵。

In plain terms: add simple drawings / medium netlists with their correct official drawings from ALIGN beside the 39
(the 39 stay in the deck, they are hard to check by hand); improve the framework so that every drawing agrees with its
official drawing (unless the official one is wrong), thoroughly, never fixing one pair by breaking another; a new plain
deck, one slide per pair (netlist | ours | official); the user then checks by hand and we iterate until no problem
remains; finally verify with ngspice (no Virtuoso available) that the framework has no flaw.

## 2. Dataset additions (done): 16 pairs

`refine-logs/round6/PAIRS.md`: 13 simple pairs (the ALIGN primitives table: `prim_*`), 3 medium pairs
(`cdb_lfa_comparator_clocked_alt`, `a2019_telescopic_ota_visio`, `a2019_telescopic_ota_virtuoso`). Built by
`scripts/r6_build_pairs.py --align <ALIGN-public clone> --align2019 <2019-01-ALIGN clone>` (byte copies from git, blob ids
checked) and `scripts/align_pairs_inputs.py` (new recipe kinds `template`, `verilog_module`; the 39 earlier inputs are
byte-identical). Annotations of the 16 new official drawings: `data/align_pairs/annotations/` (two agents each).

## 3. Framework changes (REVIEW_3.md, causes C34-C40)

xschem passive model words (C34), primitive-cell template + vertical pins + body-tied MOS glyph (C35-C37), logic block
beside a transistor core with split nets (C38), output pins tapped mid-wire between stacked devices (C39); series-column
stacking tried and not kept (C40). ngspice equivalence check `scripts/r6_ngspice_check.py`.

## 4. State

- Final run `results/round6/run_r6c_s0/`, deliverables `results/round6/deliverables_r6c_s0/` (55/55 certified,
  re-verified, name-bound; ngspice 55/55 equivalent, 973/973 mutants as expected), deck
  `results/round6/ALIGN_review_round6.pptx` (59 slides: title, three part dividers, 55 pairs). REVIEW_3.md has the gate,
  the one recorded exception (adder) and the known remaining differences.
- Waiting for the user's manual review of the round-6 deck.

## 5. Log (newest last)

- 2026-11-01: discovery (workflow r6-discover-easy-pairs), 16 pairs added; ngspice harness written and validated on the
  39 round-5 drawings (found C34: two drawings whose own xschem netlist lacked passive model words; after the fix 39/39
  equivalent, every mutant as expected).
- 2026-11-01: final run r6c (55 pairs) on C34-C39; gate vs round 5: 39-pair mean DF 0.630 -> 0.637, one recorded
  exception (adder); ngspice check hardened after a code review (models, every parameter, multipliers, globals,
  canonical order): 55/55 equivalent, 973/973 mutants as expected. Deck `results/round6/ALIGN_review_round6.pptx`.
  Not added: Website-repository OTA screenshots (exact, but the repository has no license; user to decide), the 2021
  testbench drawings (next iteration).
- 2026-11-01: annotations of all 16 new official drawings finished (each re-traced by a second agent; DF in
  `results/round6/layout_fidelity_r6c.md`); deck rebuilt with them. Acceptance suite (`scripts/server/verify_round3b.sh`):
  the same 3 pre-existing failures as before (PDK symbol tests for sky130 / IHP without the PDK libraries, the extractor
  differential test), 996 passed; tests/round4 + round5 + round6 pass.
