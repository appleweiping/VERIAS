# All round-2 experiment outputs (final paper)

Code: tags `freeze-v2` / `freeze-v2.1`. Configuration choice: `refine-logs/SELECTION.md` (pre-registered).
Each run folder holds `artifacts/` (`<circuit>__<method>__<model>[__s<k>].{drawio,png,intent.json,cands.json}`;
`.asc` = Weave's native output), `results.jsonl` (one row per circuit x method) and, where VLM evaluations ran,
`evals.jsonl`. Aggregates: `RESULTS_v2.md` (copied here). ALIGN core list: `align_core.json`.

Open any `.drawio` at https://app.diagrams.net (File -> Open from -> Device). Every ANCHOR drawing was re-read from
the file and checked for graph isomorphism with its netlist.

## Runs

| folder | content | artifact files |
|---|---|---|
| [`A3_dev`](A3_dev/) | AG-dev tiers S-L (90 circuits): all configurations (selection set), controls and baselines | 2700 |
| [`A3_devxl`](A3_devxl/) | AG-dev tier XL (17 circuits): controls and baselines | 255 |
| [`A3_devxl_final`](A3_devxl_final/) | AG-dev tier XL: ANCHOR (agent_labels) and the roles variant | 102 |
| [`A3_test`](A3_test/) | AG-test, held out (90 circuits, S-L): ANCHOR, variants, controls, baselines; evals.jsonl = VLM round trip + preference | 2160 |
| [`A3_align`](A3_align/) | ALIGN (33 designs; 21 core): all configurations, controls, baselines; evals.jsonl = VLM evaluations on the core | 990 |
| [`D3_lt`](D3_lt/) | Circuits-LTSpice (52): human drawings, ANCHOR, controls, baselines; evals.jsonl = judge validation (human vs tools) | 1092 |
| [`E3_anon`](E3_anon/) | anonymized AG-dev (45): rules, Rules-BoN, ANCHOR (default label rule) | 360 |
| [`E3_anon_test`](E3_anon_test/) | anonymized AG-test (45): rules, Rules-BoN, ANCHOR (default label rule) | 360 |
| [`E3_anon_decl`](E3_anon_decl/) | anonymized AG-dev: ANCHOR with the declared-port label rule | 135 |
| [`E3_anon_test_decl`](E3_anon_test_decl/) | anonymized AG-test: ANCHOR with the declared-port label rule | 135 |
| [`C3_abl_nosym`](C3_abl_nosym/) | ablation: no symmetry constraints (Rules, ANCHOR; 45 circuits) | 135 |
| [`C3_abl_norrr`](C3_abl_norrr/) | ablation: no rip-up & reroute | 135 |
| [`C3_abl_noflip`](C3_abl_noflip/) | ablation: no gate-side search | 135 |
| [`C3_abl_noislands`](C3_abl_noislands/) | ablation: no island decomposition | 135 |
| [`C3_abl_nocap`](C3_abl_nocap/) | ablation: no textual description in the LLM prompt | 90 |
| [`C3_abl_nohint`](C3_abl_nohint/) | ablation: no structure hints in the LLM prompt | 90 |
| [`B3_backbones`](B3_backbones/) | backbone GPT-6-astra (ANCHOR + LLM-direct) | 225 |
| [`B3_backbones_haiku`](B3_backbones_haiku/) | backbone Claude Haiku 4.5 | 135 |
| [`B3_backbones_ds`](B3_backbones_ds/) | backbone DeepSeek-Chat | 135 |
| [`R3_align_s1`](R3_align_s1/) | independent repeat, seed/sample block 1, ALIGN | 132 |
| [`R3_align_s2`](R3_align_s2/) | independent repeat, block 2, ALIGN | 132 |
| [`R3_abl_s1`](R3_abl_s1/) | independent repeat, block 1, 45 circuits | 180 |
| [`R3_abl_s2`](R3_abl_s2/) | independent repeat, block 2, 45 circuits | 180 |
| [`T3_time`](T3_time/) | isolated runtime (one job at a time, no PNG; 30 AG-dev circuits) | 240 |

## Input netlists

| folder | set | circuits |
|---|---|---|
| [`netlists/ag_main`](netlists/ag_main/) | AnalogGenie development set | 107 |
| [`netlists/ag_test`](netlists/ag_test/) | AnalogGenie held-out set | 90 |
| [`netlists/align_main`](netlists/align_main/) | ALIGN designs | 33 |
| [`netlists/ltspice`](netlists/ltspice/) | Circuits-LTSpice (netlists extracted from the human drawings) | 54 |
| [`netlists/anon`](netlists/anon/) | anonymized AG-dev | 45 |
| [`netlists/anon_test`](netlists/anon_test/) | anonymized AG-test | 45 |

## Method tags

| tag | meaning |
|---|---|
| `agent_labels` | ANCHOR (final): the LLM decides the label nets; rules-based placement/routing; 4 verified candidates |
| `agent_roles` | variant: roles + labels + symmetry from the LLM |
| `agent_seeds` | variant: full LLM intent |
| `agent_vis` | variant (round-1 method): plan + default + 2 VLM critique revisions |
| `agent_plan` | variant: plan + default (2 candidates) |
| `rules` | engine only, 1 candidate |
| `rules_bon` | engine only, 4 seeds (same budget) |
| `rules_bonl` | engine + name-based label heuristic, 4 seeds |
| `weave` | Weave (LTspice .asc; drawio with LTspice junction dots and port-name labels) |
| `elk` | ELK layered layout |
| `direct` | LLM draws end to end |
| `human` | human LTspice drawing |
