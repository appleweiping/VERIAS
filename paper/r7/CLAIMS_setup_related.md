# Claims and numbers in `paper/r7/sections/related.tex`, `sections/setup.tex` and `tables/tab_bench.tex`

Each row is a factual claim or number in the round-7 paper text and the file (line or key) it comes from. Line
numbers refer to the working tree of branch `claude/netlist2schematic-refactor-ibuvmv` on 2026-11-18, after the
fact-check revision (last section). Paths are relative to the repository root.

No result number of any arm appears in these sections. No val or test file was opened. The counts by split, source
and complexity come from `data/r7_bench/manifest.json` (`summary`, and the `pairs` metadata fields `split`, `source`,
`complexity`, `n_dev`, `reference` and `dataset_verdict`, aggregated only) and from the id lists in
`DEV_SUBSETS.json` / `TEST_SUBSETS.json`.

The test_llm column of Table I was computed with:

```python
import json; from collections import Counter
m = json.load(open("data/r7_bench/manifest.json")); P = {p["id"]: p for p in m["pairs"]}
t = json.load(open("data/r7_bench/TEST_SUBSETS.json"))
Counter(P[i]["source"] for i in t["test_llm"]); Counter(P[i]["complexity"] for i in t["test_llm"])
```

The verdict count (B21) and the tier check (T11) were computed with:

```python
from collections import Counter
Counter(p["dataset_verdict"] for p in m["pairs"] if p["reference"] == "exact")   # error 1830 of 6020
tier = lambda n: "simple" if n <= 10 else ("medium" if n <= 25 else "complex")  # n2s.bench7.TIERS
Counter((p["split"], p["complexity"], p["n_dev"]) for p in m["pairs"]
        if p["source"].startswith("r6_") and tier(p["n_dev"]) != p["complexity"])
```

## Benchmark (setup.tex, Benchmark; Table I)

| # | Claim / number in the paper | Source |
|---|---|---|
| B1 | 6,295 pairs in total (Table I: 2,681 + 1,418 + 2,196) | `data/r7_bench/README.md:3`; `manifest.json` `summary.pairs` = 6295 |
| B2 | 6,020 pairs are exact-geometry redraws of the published figures of five corpora (AnalogGenie, AnalogRetriever, Image2Net, AMSNet, CircuitThink), from the public gallery of the analog-canvas editor (setup.tex:6-8; cited as `acgallery`) | `data/r7_bench/README.md:9`; `THIRD_PARTY.md:15-20` (Gallery site API, harvested 2026-11-17); `scripts/r7/build_benchmark.py:3-5`; `data/gallery_manifest.json` (`base`, `harvested_at`). Check: 2,178 + 2,183 + 929 + 630 + 100 = 6,020 (`summary.by_source_split`) |
| B3 | "exact-geometry" (the redraws) | `data/r7_bench/README.md:9` ("transcribed 'number for number' from the official figure") |
| B4 | 62 human LTspice drawings (Circuits-LTSpice) | `data/r7_bench/README.md:10`; `summary.by_source_split` ltspice dev 38 + val 24 |
| B5 | 213 approximate agent transcriptions of official figures (ALIGN, AnalogGenie, AMSbench, Image2Net) | `data/r7_bench/README.md:11`; `scripts/r7/build_benchmark.py:114`; `summary.by_source_split` r6_*: 24+15, 87+39, 7+1, 26+14 = 213 |
| B6 | Footnote a: ALIGN 24/15, AnalogGenie 87/39, AMSbench 7/1, Image2Net 26/14 (dev/val) | `manifest.json` `summary.by_source_split` keys `r6_align|*`, `r6_analoggenie|*`, `r6_amsbench_topology|*`, `r6_image2net|*` |
| B7 | Drawings are read into an editor-neutral drawing IR | `scripts/r7/build_gallery_ir.py:1-5`; `src/n2s/io/gallery.py`; `data/r7_bench/README.md:18` |
| B8 | Read into the IR, a redraw must reproduce its own netlist | `scripts/r7/build_benchmark.py:20` ("a drawing whose geometry reproduces its own netlist (reader check ok)"), `:67-71` |
| B9 | Each redraw or LTspice drawing needs a netlist card per drawn device and at least three devices | `scripts/r7/build_benchmark.py:45` (`MIN_DEV = 3`), `:78-85` (Gallery), `:163-170` (LTspice). The transcribed pairs have no such check (`:113-147`) |
| B10 | 192 rejected | `manifest.json` `summary.rejected` = 192; `summary.reject_reasons` (124 fewer than 3 devices, 63 drawn devices without a netlist card, 5 reader check failed) |
| B11 | Redraw and LTspice inputs keep models, parameters and hierarchy, with top-level cards shuffled and auto-generated nets renamed (setup.tex:13-14, "Both keep ...") | `data/r7_bench/README.md:15-17`; `scripts/r7/build_benchmark.py:9-11` (`canonical_deck`), `:75`, `:166` (LTspice: `canonical_input`) |
| B12 | Each reference takes its input's names and is read only by the evaluation | `data/r7_bench/README.md:18-19`; `scripts/r7/build_benchmark.py:11-12` |
| B13 | Hash proportions 40/20/40 dev/val/test by a stable hash of the family; realised split 2,681/1,418/2,196 (42.6/22.5/34.9%) | `data/r7_bench/README.md:27-28`; `src/n2s/bench7.py:319-345` (`assign_splits_stable`: fractions 0.4/0.2/0.4; restricted families re-drawn into the allowed splits by the same hash); `summary.by_split` |
| B14 | Family = topology of the active devices when there are at least four (skeleton hash), else the exact topology | `data/r7_bench/README.md:23-26`; `src/n2s/bench7.py:310-316` (`family_key`) |
| B15 | No family or exact topology spans two splits | `data/r7_bench/README.md:30`; `summary.leak_families` = 0, `summary.leak_topologies` = 0 |
| B16 | Families with a circuit used during development are restricted to dev or val by the same hash; Table I footnote "seen circuits in dev/val only" | `data/r7_bench/README.md:29`; `src/n2s/bench7.py:322-336`; `summary.seen_before` = 648, `summary.seen_in_test` = 0. The paper says "used during development" (not "rounds 2-6") for double-blind |
| B17 | In dev runs, the learned layout prior, the learned drawing conventions and the exemplar pool leave out the dev evaluation families and their near duplicates (similarity >= 0.99; 139 pairs) | `refine-logs/round7/EXPERIMENT_PROTOCOL.md:183-193` (118 family pairs + 21 near duplicates = 139; prior `layout_prior_devholdout.pkl`, 2,542 circuits; conventions `learn_conventions.py`; exemplars `topo_sim.exemplars(exclude_holdout)` for held-out dev queries); `refine-logs/round7/DEV_LOG.md:1458-1466`. Restricted to these three: the protocol's own "Anything fitted ..." (`:183`) is contradicted by `:212-235` (B23) |
| B18 | Deterministic arms also run on the whole test split | `refine-logs/round7/EXPERIMENT_PROTOCOL.md:10`, `:201` |
| B19 | Test is hash-locked and read only at the frozen tag | `data/r7_bench/TEST_LOCK.json` (`n` 2196, `sha256` per pair); `scripts/r7/build_benchmark.py:17`; `data/r7_bench/README.md:34`; `EXPERIMENT_PROTOCOL.md:6` |
| B20 | A redraw's input is the netlist that the gallery extracts from the redraw itself, so input and drawing agree by construction; the corpus's own netlist is not used | `scripts/r7/harvest_gallery.py:6` ("the redrawn project with its extracted SPICE netlist", `GET /api/gallery/<id>?netlist=spice`), `:7` (the dataset's own netlist, a separate request); `scripts/r7/build_benchmark.py:74-75` (input = `entry["netlist"]["text"]`, canonicalised); `refine-logs/round7/REFERENCE_COVERAGE.md:66` ("server-extracted SPICE netlist") |
| B21 | The gallery's comparison marks the corpus netlist as wrong for 1,830 of the 6,020 figures | `manifest.json` pair field `dataset_verdict` over the 6,020 exact redraws (all splits, aggregate only; snippet above): error 1,830, none 1,169 (AnalogGenie redraws without a comparison), notation 1,140, match 979, figure-only 892, unclear 10. Meaning of `error` = "dataset netlist wrong": `refine-logs/round7/REFERENCE_STUDY.md:852`. Cross-check over the whole Gallery: 1,881 errors in 5,038 comparisons (`data/gallery_manifest.json` `sources.*.verdicts`) |
| B22 | An LTspice pair's input is its drawing's connectivity; the transcribed pairs keep their source decks (converted to SPICE), neither shuffled nor renamed | `scripts/r7/build_benchmark.py:150-152` ("Input = the drawing's own connectivity as SPICE, canonicalised"), `:118-129` (round-6 `input.sp` written unchanged); `data/r6_bench/README.md:10-12`, `:34-50` (faithful conversion: Spectre translated, testbench removed, device renames forced by SPICE element letters) |
| B23 | A few constants and prompt texts (house-rule edits, a quoted hint precision) were chosen or measured on the dev evaluation pairs' own official drawings; reported as dev-tuned and confirmed on val, without re-tuning, before any test read | `refine-logs/round7/EXPERIMENT_PROTOCOL.md:212-235` (table "Constants chosen on dev_confirm90 / probe30 official drawings (in-sample)"; R6 house-rule edits measured on probe30 drafts against probe30 official drawings; `prompts.HINT_PRECISION` "95%" measured on the dev_confirm90 official drawings, `:229-235`); `src/n2s/studio/drivers.py:202-206` (`HINT_MIN_CONF`, "Dev-tuned on the dev_confirm90 pairs; confirmed on val"). The undecided constants of that table (W_ARRANGEMENT, C_MIN_SIM, C_POLICY) are not named |
| T1 | Table I per-source dev/val/test counts (AnalogGenie 933/486/759, AnalogRetriever 897/458/828, Image2Net 367/179/383, AMSNet 270/160/200, CircuitThink 32/42/26, Circuits-LTSpice 38/24/–, transcribed 144/69/–) | `manifest.json` `summary.by_source_split` |
| T2 | Table I totals 2,681 / 1,418 / 2,196 | `manifest.json` `summary.by_split`; `data/r7_bench/README.md:39`; `EXPERIMENT_PROTOCOL.md:4` |
| T3 | Table I tier rows: simple (3-10) 1,784/949/1,460; medium (11-25) 664/343/550; complex (>25) 233/126/186 | `manifest.json` `summary.by_complexity_split`; `data/r7_bench/README.md:41-43`; `src/n2s/bench7.py:59` (`TIERS`). The ranges hold for redraws and LTspice pairs (`complexity(len(drawn))`, `build_benchmark.py:101`; `complexity(len(c2.devices))`, `:183`), not for every transcribed pair (T11) |
| T4 | Table I test_llm column: 194, 211, 97, 56, 15 (sources); 573 (all); 371 / 152 / 50 (tiers) | computed (snippet above) from `TEST_SUBSETS.json:test_llm` + manifest fields `source`, `complexity`; `TEST_SUBSETS.json:n_test_llm` = 573 |
| T5 | Reference kinds: exact redraw / human drawing / approximate | `data/r7_bench/README.md:9-11`; manifest pair field `reference` (`exact` 6,020, `exact-human` 62, `approximate` 213) |
| T6 | dev_probe30: 30 pairs, dev, 10 per tier by hashed id; design iterations | `DEV_SUBSETS.json` `rule`, list `dev_probe30` (30); `EXPERIMENT_PROTOCOL.md:177-178` |
| T7 | dev_confirm90: probe + 20 per tier, round-robin over types; 13 types, 21 hierarchical; method and ablation decisions | `DEV_SUBSETS.json` `rule`, list `dev_confirm90` (90); `EXPERIMENT_PROTOCOL.md:179-182` |
| T8 | val: 60 pairs, 20 per tier; go/no-go and confirmation of dev-tuned constants; red TODO "rule and ids to pre-register" | `EXPERIMENT_PROTOCOL.md:197`, `:213-215`. No rule or id list exists: `DEV_SUBSETS.json` and `TEST_SUBSETS.json` have no val list, and no script under `scripts/r7/` defines one (grep for val60 / "60 val") |
| T9 | test_llm: 573 pairs, 25% of each source x tier stratum by hashed id (at least 8, or all), types topped up to 10; model arms | `TEST_SUBSETS.json` `rule`, `n_test_llm`; `data/r7_bench/README.md:46-47`; `EXPERIMENT_PROTOCOL.md:9` |
| T10 | test_ablation: 150 from test_llm, 50 per tier, round-robin over types; ablations and matched controls | `TEST_SUBSETS.json` `rule_ablation`, `n_test_ablation` = 150; `EXPERIMENT_PROTOCOL.md:202-203` |
| T11 | Footnote b: tiers count drawn top-level devices (a sub-circuit instance counts as one); the transcribed pairs keep the tiers of their annotation; by flattened device count 34 of them (dev 23, val 11) lie outside the ranges | Gallery: `build_benchmark.py:76-85`, `:100-101` (`n_dev = len(drawn)` on `load_design(flatten=False)`); transcribed: `:124` (`flatten=True`), `:136` (`n_dev = len(circ.devices)`, `complexity = m.get("complexity")`). Recomputed from manifest `n_dev` / `complexity` (snippet above): medium with 9 devices dev 6 / val 1, medium with 10 devices dev 17 / val 6, simple with 11 devices val 1, simple with 2 devices val 3; dev 23, val 11, total 34 |

## Metric (setup.tex, Metric)

| # | Claim / number | Source |
|---|---|---|
| M1 | Endpoint DF-X_all, version 2, against the official drawing under the name-bound device map | `EXPERIMENT_PROTOCOL.md:54-56`; `src/n2s/fidelity.py:92` (`DFX_VERSION = 2`); `refine-logs/round7/BASELINES.md:42` |
| M2 | Drawings normalised by their device pitch; rows/columns clustered at a 0.35-pitch gap | `src/n2s/fidelity.py:19-20`, `:82` (`TIE = 0.35`) |
| M3 | Terms: abs(tau_x), max(tau_y, 0) (Kendall tau-b of cluster ranks), ARI of rows and of columns, mirror-invariant orientation agreement, mirror-pair recall, port-side agreement, F1 of label nets | `src/n2s/fidelity.py:21-40`, `:42-43`, `:87` (`DF_TERMS`); `EXPERIMENT_PROTOCOL.md:55-56` |
| M4 | Every undefined term leaves the mean (setup.tex:37-41): tau_x (tau_y) when the reference puts all shared devices in one column (row); tau and the Rand indices with fewer than two shared devices; orientation when no shared reference device has a defined orientation; mirror-pair recall without a reference mirror pair; port side without a reference port or rail marker on a side; label F1 without a reference label net or when a wire group in either drawing touches several nets | From the code, not the docstring (`fidelity.py:42-45` lists only three cases): `kendall_tau_b` returns None when the reference list has no untied pair (`fidelity.py:106-141`); `_score` sets tau / ARI to None with fewer than 2 shared devices (`:942-949`); `adjusted_rand_index` None for < 2 items (`:148-152`); `orient_inv` None when no shared reference device has a descriptor (`:838-843`); `pair_recall` None without reference pairs (`:850`); `port_side` None without reference marker sides (`:868-877`; sides from labels of kind port / power / ground, `:739-747`); `label_f1` None when either drawing's net resolution is incomplete (`:737`, `:881-886`; `:7`) or, in version 2, the reference has no label net (`:889-892`); the mean over the defined terms (`EXPERIMENT_PROTOCOL.md:56-57`) |
| M5 | A pair without a deliverable drawing counts 0 | `EXPERIMENT_PROTOCOL.md:57-58`; `scripts/r7/analyze7.py:4-5` |
| M6 | Version 2 fixed before any val or test read; version 1 stays a column | `EXPERIMENT_PROTOCOL.md:54`, `:59-60`, `:71`, `:83` |
| M7 | Change 1: orientation ignores the control pins of switches and voltage-controlled sources | `EXPERIMENT_PROTOCOL.md:61-64`; `src/n2s/fidelity.py:50-53`, `:95` (`CONTROL_PINS`) |
| M8 | Official drawings draw them with 2 pins; dev: 230 of 232 switches, 176 of 177 vccs / vcvs; our symbols have 4 pins, so v1 never agreed | `EXPERIMENT_PROTOCOL.md:65-68`; `src/n2s/fidelity.py:51-53` |
| M9 | Change 2: label F1 without a reference label net is now undefined; one drawn label scored 0, the same as getting every label wrong | `EXPERIMENT_PROTOCOL.md:75-78`; `src/n2s/fidelity.py:54` |
| M10 | Secondary columns: success rate, the terms, crossings, bends, utilisation, cost | `EXPERIMENT_PROTOCOL.md:96-101`; `scripts/r7/analyze7.py:444`; `src/n2s/fidelity.py:1068-1092` |
| M11 | Kendall tau-b and adjusted Rand index citations | bib `kendall45`, `hubert85` (fields match their DOIs at doi.org, checked 2026-11-18) |
| M12 | Reference-noise ceiling: DF-X between two independent transcriptions of the same official figure (a gallery redraw and an agent transcription, dev) bounds attainable fidelity; reported next to every headline number (no number in the text yet) | `EXPERIMENT_PROTOCOL.md:115-117`; `scripts/r7/validate_metrics.py:6-8` (round-6 agent annotation vs Gallery redraw of the same figure), `:85` (r6_analoggenie / r6_image2net, dev only) |

## Gate (setup.tex, Gate)

| # | Claim | Source |
|---|---|---|
| G1 | One gate serves all arms | `EXPERIMENT_PROTOCOL.md:44`; `refine-logs/round7/BASELINES.md:3-6`, `:39`; `src/n2s/baselines/llm_direct7.py:4-6` |
| G2 | xschem saves each version, reopens it, netlists the saved file; twice; same file hash and verdict | `src/n2s/studio/session.py:6-12` |
| G3 | Netlist matched to the input by name (devices, models, parameters, ports, and all connections under one net map) and by graph isomorphism | `src/n2s/studio/session.py:10-11`; `src/n2s/verify.py:12-25` (`compare_named`: one injective net map shared by all devices, no extra device, no drawn net joining two source nets, visible labels must not name another net, K couplings) and `:30-41` (`iso`) |
| G4 | Deliverable only then and without a blocking drawing-checker error | `src/n2s/studio/session.py:24-25`; `EXPERIMENT_PROTOCOL.md:97-98` |
| G5 | Pictures and scores use the saved file | `src/n2s/studio/session.py:3-4`, `:13`; `refine-logs/round7/BASELINES.md:42` |
| G6 | xschem version cited: 3.4.4, Stefan Schippers | `xschem --version` on this machine ("XSCHEM V3.4.4", "Copyright (C) 1998-2023 Stefan Schippers") |

## Arms and baselines (setup.tex, Arms and Baselines)

| # | Claim | Source |
|---|---|---|
| A1 | Method compared with one-component ablations | `EXPERIMENT_PROTOCOL.md:15-24`. The optional components (candidate C, B', R4, W_ARRANGEMENT) are not named (undecided: `EXPERIMENT_PROTOCOL.md:256-263`) |
| A2 | Matched-budget controls: best-of-k engine search, random edits | `EXPERIMENT_PROTOCOL.md:36-38` |
| A3 | LLM-direct: the model writes the xschem file itself under the same gate, house rules, symbols and model; at most two repairs from the gate's findings and the rendered picture; stops at its first deliverable file unless that file joins most (more than half) of its devices only by net labels; no look-fix rounds (setup.tex:60-63) | `src/n2s/baselines/llm_direct7.py:257-301` (`for k in range(rounds + 1)`, `:266`; `lo = label_only_finding(...)`, `:287`; `if (v.deliverable and lo is None) or k == rounds: break`, `:288`; repair messages carry the gate JSON and the picture, `:289-301`), `:50-57` (R3 comment, "more than half of its wireable devices", `:50-53`; `LABEL_ONLY_REPAIR`, `:54-57`); `scripts/r7/run_direct.py:117` (`--rounds` default 2). Not "the same fix rounds": `EXPERIMENT_PROTOCOL.md:47-48` and the `llm_direct7.py:6` docstring say so, but the method has 2 repairs + 2 look-fix rounds (`drivers.py:212`, `:237`) and LLM-direct only the 2 repairs |
| A4 | EEschematic re-implemented from its released code with its own prompts and call structure | `refine-logs/round7/BASELINES.md:10-15`, `:65-69`; `THIRD_PARTY.md:28` |
| A5 | EEschematic sees the flattened netlist | `refine-logs/round7/BASELINES.md:33`, `:181-183` |
| A6 | Inexpressible netlists fail | `refine-logs/round7/BASELINES.md:228-233`, `:247-252` |
| A7 | Published round caps and a 150-call guard; second row stops after 5 calls | `refine-logs/round7/BASELINES.md:270-292`; `EXPERIMENT_PROTOCOL.md:124-129` |
| A8 | ELK: layered layout with our symbols | `src/n2s/baselines/elk.py:1-3`; `THIRD_PARTY.md:27` |
| A9 | VB planner: placement rules re-implemented, given the differential pairs our recogniser finds; terminals joined by net labels as in the original. AC shelf: import grid re-implemented without its port-side rule; the import draws no wires, so we join terminals by net labels | `src/n2s/baselines/vb_planner.py:1-13` (pairs from `recognize`, `:8-9`; "no wires", `:11`); `src/n2s/baselines/ac_shelf.py:1-8` (grid rules; "the importer draws no wires ... we connect every terminal by a net label", `:6-7`); `src/n2s/baselines/label_grid.py:1-10`; AC's cell-pin side rule (`refine-logs/round7/REFERENCE_STUDY.md:866-871`) is not in `ac_shelf.py` |
| A10 | Rules: our engine's default rules, no model | `src/n2s/studio/drivers.py:7`; `EXPERIMENT_PROTOCOL.md:49` |
| A11 | Oracle plan: official arrangement realised by our engine, a ceiling diagnostic | `EXPERIMENT_PROTOCOL.md:40-41` |
| A12 | Weave: not run (TODO for the lead) | `EXPERIMENT_PROTOCOL.md:50-51`; `refine-logs/round7/REFERENCE_STUDY.md:366` |
| A13 | EEschematic test subset open (TODO) | no pre-registration in `EXPERIMENT_PROTOCOL.md` or `TEST_SUBSETS.json` |
| A14 | EEschematic: the released code models only MOSFETs and voltage sources; R, C, L, D and BJT are drawn by our extension, which 49 of the 58 expressible dev_confirm90 pairs need | `refine-logs/round7/BASELINES.md:235-245` ("Release kinds only: ... 9 of the 58 expressible dev_confirm90 pairs. All other expressible pairs need the extension": 58 - 9 = 49). Dataset coverage, not a result |
| A15 | EEschematic: ports placed by our heuristic, so its port-side and label terms measure that heuristic | `refine-logs/round7/BASELINES.md:144-155` |
| A16 | EEschematic: hierarchical decks drawn flat and scored on their top-level devices; these pairs reported apart | `refine-logs/round7/BASELINES.md:42`, `:181-183`, `:197-225` ("Report these pairs apart", `:222`) |

## Budget (setup.tex, Budget)

| # | Claim / number | Source |
|---|---|---|
| U1 | Claude Opus 5.5 through Claude Code on a subscription for every model arm | `EXPERIMENT_PROTOCOL.md:120`; `refine-logs/round7/BASELINES.md:34` |
| U2 | The method and its ablations: at most 5 answered calls per pair (a draft, up to 2 repairs, up to 2 look-fix rounds) | `EXPERIMENT_PROTOCOL.md:121-123`; `src/n2s/studio/drivers.py:192` (`MAX_MODEL_CALLS = 5`), `:212`, `:237` |
| U3 | EEschematic: its own call structure | `EXPERIMENT_PROTOCOL.md:124-129`; `refine-logs/round7/BASELINES.md:270-275` |
| U4 | Identical requests replay from a cache | `EXPERIMENT_PROTOCOL.md:134-136` |
| U5 | Infrastructure failures retried; a pair that still fails is re-run and left out of every arm's table | `EXPERIMENT_PROTOCOL.md:130-132`; `scripts/r7/analyze7.py:25-28` |
| U6 | LLM-direct: at most 3 answered calls | `src/n2s/baselines/llm_direct7.py:266` (`rounds + 1` calls, `rounds` = 2 by default, `scripts/r7/run_direct.py:117`) |
| U7 | Format retries count | `EXPERIMENT_PROTOCOL.md:122`; `llm_direct7.py:276-278` (a reply without a file spends a round) |

## Statistics (setup.tex, Statistics)

| # | Claim / number | Source |
|---|---|---|
| S1 | Paired differences: mean, 95% bootstrap interval, 2,000 resamples, W/T/L | `EXPERIMENT_PROTOCOL.md:107` |
| S2 | Exact sign test and Wilcoxon signed-rank test, Holm-corrected within each family (external baselines; ablations) | `EXPERIMENT_PROTOCOL.md:107-109`; `scripts/r7/analyze7.py:42-44` |
| S3 | Significant only if at least 6 pairs differ and Wilcoxon p < 0.05; red TODO "raw or Holm-adjusted p" | `EXPERIMENT_PROTOCOL.md:110-112` (does not say which p); `scripts/r7/analyze7.py:513-522` prints both raw and Holm p |
| S4 | The DF-X gain of an LLM-free component counts only if readability is non-inferior: paired 95% bounds <= +0.5 crossings and <= +2.0 bends per drawing, >= -0.02 utilisation; otherwise a trade-off | `EXPERIMENT_PROTOCOL.md:244-251` (scope: "C, B', R4 and W_ARRANGEMENT, and any later LLM-free DF-X gain"; the paper uses the general clause and names none of the four) |
| S5 | Tables split by source, type, tier and hierarchy | `EXPERIMENT_PROTOCOL.md:103`; `scripts/r7/analyze7.py:29-31` |
| S6 | Citations for the bootstrap, Wilcoxon and Holm | bib `efron93`, `wilcoxon45`, `holm79` |

## Related work (related.tex)

| # | Claim | Source |
|---|---|---|
| R1 | Early aesthetic routing of transistor schematics; analog circuit visualisation; commercial tools import netlists as schematics; template- and grid-based patents | `paper/sections/related.tex:10-14` (round-2 text, rewritten); bib `leeschem`, `arsintescu`, `virtuososch` (an editor), `spicevision` (a netlist visualiser, hence "tools"), `patcadence`, `patmentor` |
| R2 | Layered graph drawing with port constraints places nodes in layers along the edge direction, routes orthogonally, no analog conventions | bib `elk` (title "Drawing Layered Graphs with Port Constraints"); `src/n2s/baselines/elk.py:1-3` |
| R3 | Hsu and Lin: building-block classification + reinforcement-learning placement | `paper/sections/related.tex:14-15`; bib `hsulin` |
| R4 | Weave: layered layout with placement patterns, connectivity checked by a round trip of its LTspice output | `paper/sections/related.tex:18-19`; `src/n2s/baselines/weave.py:1-2` |
| R5 | Schemato fine-tunes an LLM to emit LTspice files | `paper/sections/related.tex:15-16`; bib `schemato` |
| R6 | CircuitLM: schematics from natural-language prompts with several agents | `paper/sections/related.tex:17-18`; bib `circuitlm` |
| R7 | EEschematic: multimodal LLM places devices from substructure examples, fixed code wires them, corrections from rendered pictures | `refine-logs/round7/BASELINES.md:10-12`; `paper/sections/related.tex:16-17` |
| R8 | virtuoso-bridge-lite connects agents to a commercial schematic editor (Cadence Virtuoso) | `refine-logs/round7/REFERENCE_STUDY.md:1356-1378`; `docs/VIRTUOSO_HANDOFF.md:4-6`; `THIRD_PARTY.md:31` |
| R9 | Its planner: rows by device polarity, columns in name order, declared differential pairs; net labels instead of wires; reports relaxed soft rules | `refine-logs/round7/REFERENCE_STUDY.md:1145`, `:1166`, `:1171-1181`, `:1194`; `src/n2s/baselines/vb_planner.py:5-12` |
| R10 | analog-canvas: LLM agent on a schematic canvas with transactional placement and wiring and review of rendered pictures | `refine-logs/round7/REFERENCE_STUDY.md:658-700`, `:695`, `:721`, `:849`. Our own words (AGPL-3.0; no text copied) |
| R11 | Unless the source carries layout records, its netlist import puts devices on a plain grid in source order and port pins on sides chosen by name and connectivity, draws no wires (missing connections shown as guides) and leaves the layout to the agent | `refine-logs/round7/REFERENCE_STUDY.md:856-878` (grid in source order; cell-pin side by name, then connectivity, `:866-871`; no wires, MST guides, `:873-876`; RNL records used as written, `:877`; the rest is the agent's job, `:878`). Own words; the quoted importer phrase is not reused |
| R12 | Gap: no comparison of such generators accepts a drawing from any method only after the target editor itself has saved, reopened and netlisted it and the netlist matches the input by name (models and parameters included) and by graph isomorphism, and then measures fidelity to official drawings (hedged "to our knowledge") | Narrowed after the fact check: analog-canvas's batch harness already grades by isomorphism and by name, but with parameters off (R18); virtuoso-bridge-lite already checks twice and requires the same result (R19); Weave checks only its own output's round trip (R4). No source reports one gate applied to every compared method inside the target editor together with fidelity to official drawings. A claim of absence, kept hedged |
| R13 | Image-to-netlist readers: AMSNet (and 2.0), Masala-CHAI, Netlistify, Image2Net, SINA | `paper/sections/related.tex:4-7`; bib entries; `THIRD_PARTY.md:12`, `:18`, `:20` |
| R14 | AMSNet and Image2Net release their circuit figures with netlists, as do the corpora AnalogGenie, AnalogRetriever and CircuitThink | bib `amsnet` ("Netlist Dataset for AMS Circuits"), `image2net` ("Datasets, Benchmark ..."); `THIRD_PARTY.md:15-20` ("dataset netlists and original figures"); `data/r6_bench/README.md:13-16` (AnalogGenie Book figures) |
| R15 | We reuse the figures of these five corpora through exact-geometry redraws | `data/r7_bench/README.md:9`; `THIRD_PARTY.md:15-20` |
| R16 | "No evaluation has measured fidelity to official drawings across sources, types and sizes" (hedged) | Claim of absence; `refine-logs/round7/REFERENCE_STUDY.md:380`, `:813-830` |
| R17 | LLMs generate topologies / netlists and size circuits | `paper/sections/related.tex:23-25`; bib entries |
| R18 | analog-canvas's batch harness grades the netlist exported from a drawing against a reference by name-insensitive graph isomorphism and by device name | `refine-logs/round7/REFERENCE_STUDY.md:743-790` (`gradeNetlists`, name-insensitive; `compareNetlists` recorded as `byName`, with port order, parameters, bindings and declarations off, `:790`) |
| R19 | virtuoso-bridge-lite's import checks and verifies a schematic twice, requires identical results and verifies the installed cell again | `refine-logs/round7/REFERENCE_STUDY.md:1259-1266`; `refine-logs/round7/REFERENCE_COVERAGE.md:163` |

## Bibliography in `paper/r7/refs.bib` (byte-identical copy of `paper/refs.bib` lines 1-336, CRLF kept, plus these)

| key | status | source of what is known |
|---|---|---|
| `analogcanvas` | TODO-BIB (first names, title, venue) | `THIRD_PARTY.md:32` ("Chen, Zhang, *Analog Canvas*, 2026"; commit ab2b0ea). GitHub API not reachable from this session |
| `acgallery` (new) | TODO-BIB (the site's own title) | `THIRD_PARTY.md:15` (site API, harvested 2026-11-17); `data/gallery_manifest.json` (`base` https://analog-canvas.tokenzhang.com, `harvested_at` 2026-11-17T22:24:16Z). The site answered HTTP 200 on 2026-11-18. Cited in setup.tex:7 and Table I footnote a |
| `vbridge` | TODO-BIB (venue; whether a "Virtuoso-Bridge" write-up exists) | Title now the repository name the text uses (`virtuoso-bridge-lite`), year 2026 and note "Commit c07f3e4, Nov. 2026" (commit date 2026-11-16, `THIRD_PARTY.md:31`; copyright 2025-2026). Authors from the MIT copyright line |
| `analogretriever` | TODO-BIB (authors, title) | `THIRD_PARTY.md:19` |
| `circuitthink` | TODO-BIB (no paper known) | `THIRD_PARTY.md:17` |
| `circuitsltspice` | TODO-BIB (author = GitHub account) | `THIRD_PARTY.md:14` |
| `amsbench` | TODO-BIB (authors) | `idea-stage/lit/D_method_foundations_tooling.md:53` |
| `xschem` | TODO-BIB (URL and preferred title) | Author, name and version from `xschem --version`. Title now just "XSCHEM"; URL changed to the one the repository records, `.../stefan/xschem_man/xschem_man.html` (`idea-stage/lit/D_method_foundations_tooling.md:464`); both xschem URLs answered HTTP 403 through this session's proxy |
| `wilcoxon45`, `kendall45`, `hubert85` | checked | doi.org (Crossref metadata) on 2026-11-18: title, journal, volume, number, pages and year match |
| `holm79`, `efron93` | standard references, not checked online | no DOI in the entries; verify before submission |

Inherited entries (unchanged, in the byte-identical prefix), checked on 2026-11-18 against doi.org:
- `eeschematic` (ISCAS 2026, pp. 822-826, DOI 10.1109/ISCAS66217.2026.11562002): the DOI resolves to "EEschematic:
  Multimodal-LLM Based AI Agent for Schematic Generation of Analog Circuit", Liu and Chitnis, 2026 IEEE ISCAS,
  pp. 822-826. Confirmed (the repository files cite only arXiv 2510.17002).
- `image2net` (ISEDA 2025, pp. 807-816, DOI 10.1109/ISEDA65950.2025.11100581): the DOI resolves to the same title,
  authors and pages. arXiv:2508.13157 (`THIRD_PARTY.md:20`) carries the same title and the same 13 authors (arXiv
  export API), so the two are the same work. Open item closed.

## Fact-check revision (2026-11-18): findings and what was done

Each finding was checked against its primary source before it was applied.

| # | Finding | Verified? | Change |
|---|---|---|---|
| 1 | "everything fitted on dev drawings leaves out ..." is false | Yes: `EXPERIMENT_PROTOCOL.md:212-235` lists in-sample constants, R6 house-rule edits on probe30 and the 95% hint precision on dev_confirm90 | setup.tex:21-25 restricted to prior, conventions and exemplar pool; in-sample constants and texts stated without naming undecided ones (B17, B23) |
| 2 | Undefined-term list incomplete | Yes: `fidelity.py:826-858`, `:868-872`, `:838-849`, `:870-893`, `:948-954`, `:737` | setup.tex:37-41 "Every undefined term leaves the mean" with all cases (M4). `fidelity.py` docstring (`:42-45`) left unchanged: outside paper/r7 |
| 3 | LLM-direct does not get the same rounds / budget | Yes: `llm_direct7.py:257-301`, `run_direct.py:117`, `drivers.py:192` | setup.tex:60-63 and :85-87 state its structure and its cap of 3 calls (A3, U6). `EXPERIMENT_PROTOCOL.md:47-48` and the `llm_direct7.py:6` docstring still say "same fix rounds": for the lead |
| 4 | Input source of the exact pairs | Yes: `harvest_gallery.py:6-7`, `build_benchmark.py:74-75`, `:118-129`, `:150-152`; verdict counts recomputed | setup.tex:10-14 (B20, B21, B22) |
| 5 | Non-inferiority rule widened | Yes: `EXPERIMENT_PROTOCOL.md:244` | setup.tex:95-97 "The DF-X gain of an LLM-free component" (S4) |
| 6 | analog-canvas / virtuoso-bridge-lite checking understated | Yes: `REFERENCE_STUDY.md:743-790`, `:1259-1266`; `REFERENCE_COVERAGE.md:163` | related.tex:14-26 credits both and narrows the gap (R12, R18, R19) |
| 7 | EEschematic deviations omitted | Yes: `BASELINES.md:144-155`, `:197-225`, `:235-245` | setup.tex:69-72 (A14-A16) |
| 8 | val subset of 60 undefined | Yes: no rule or id list in any file | Table I val row carries a red TODO (T8). The lead must pre-register the rule and ids before any val read |
| 9 | Raw or Holm-adjusted p | Yes: protocol silent, `analyze7.py` prints both | Red TODO after "Wilcoxon p<0.05" (S3). The lead decides and records it in the protocol |
| 10 | Tier labels of the transcribed pairs | Yes: 34 pairs (dev 23, val 11) recomputed | Footnote b in Table I (T11); tier row labels shortened to fit the column |
| 11 | "split 40/20/40" | Yes: 42.6/22.5/34.9% | setup.tex:19-21 hash proportions and realised split (B13). The paper does not attribute the gap to one cause: family sizes also vary |
| 12 | VB / AC details | Yes: `ac_shelf.py:6-7`, `label_grid.py:6-7`, `vb_planner.py:8-9`, `REFERENCE_STUDY.md:866-871` | setup.tex:74-77 (A9) |
| 13 | "only shelves the devices on a grid" | Yes: `REFERENCE_STUDY.md:860-878` | related.tex:20-23 (R11) |
| 14 | Wording (ELK, "commercial editors", readers vs corpora, lower-case sentence starts) | Yes | related.tex:5, :7-8, :14, :18, :28-32 (R1, R2, R14) |
| 15 | LLM-direct attribution | Yes: `llm_direct7.py:3`, `EXPERIMENT_PROTOCOL.md:47` | Comment kept and a red TODO added at setup.tex:66; the lead decides (double-blind: the protocol calls the write-up "the mentor's") |
| 16 | Reference-noise ceiling not defined | Yes: `EXPERIMENT_PROTOCOL.md:115-117` | setup.tex:45-47 defines it, no number (M12) |
| 17 | Gate omits the shared net map | Yes: `verify.py:12-25` | setup.tex:53-54 (G3) |
| 18 | Bibliography | Partly: see the bibliography section above (eeschematic and image2net confirmed online; arXiv:2508.13157 is the same work as the ISEDA paper) | `acgallery` added; `vbridge` title / year; `xschem` title / URL; checked standard references annotated in refs.bib |
| 19 | LaTeX comments with repository paths and TODO(lead) notes | Yes: not in the PDF | Left in the sources for the lead; open item 6 below |

## Open items (in the text as red `\todo{}` / `\tbd{}` or `% TODO(lead)` comments)

1. Title (`\tbd{[Title to be decided]}`, main.tex).
2. EEschematic test subset: not pre-registered (`\todo{EEschematic test subset open.}`).
3. Weave: run its Node.js CLI (needs the user's permission) or state why not (`\todo{Weave: run or justify.}`).
4. LLM-direct source write-up: cite in third person or not (`\todo{LLM-direct source write-up: cite or not.}`; the
   protocol's wording "the mentor's" must not reach the paper).
5. val subset (60 pairs, 20 per tier): rule and ids to pre-register before any val read (`\todo` in Table I).
6. Raw or Holm-adjusted Wilcoxon p for the significance rule (`\todo` in Statistics); record it in the protocol.
7. Protocol and code docstrings to align with the paper: `EXPERIMENT_PROTOCOL.md:47-48` and `llm_direct7.py:6`
   ("same fix rounds"), `EXPERIMENT_PROTOCOL.md:183` ("Anything fitted ..."), `fidelity.py:42-45` (undefined terms).
8. Bibliography: eight entries marked TODO-BIB (above).
9. Before any source upload: strip the LaTeX comments that carry repository paths and `TODO(lead)` notes
   (tab_bench.tex:1-5, setup.tex:64-65, :80; refs.bib comments). They do not reach the PDF.
10. `Section~\ref{sec:method}` is undefined until the method section is written.
