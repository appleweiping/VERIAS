# All final experiment outputs

Everything the paper's numbers are computed from. Input netlists are in `netlists/<set>/<id>.sp`;
each run folder holds `artifacts/` (one file per circuit × method), `results.jsonl` (metrics as logged),
`results_rescored.jsonl` (metrics recomputed with the final extractor; used for all tables) and, for the
main run, `evals.jsonl` (visual round-trip and blind pairwise preference by VLM judges).

Artifact names: `<circuit id>__<method>__<model>.<ext>`.
- `.drawio` — the schematic (editable; open at https://app.diagrams.net → File → Open from → Device)
- `.png` — rendering of the same file
- `.json` — the LLM's validated Schematic Intent (ANCHOR) or raw LLM output
- `.asc` — Weave's native LTspice output

Exactness of every drawing was checked by re-reading the file and testing graph isomorphism with the netlist.
Aggregate tables: [`results/RESULTS.md`](../../results/RESULTS.md).

## Runs

| folder | content | artifact files |
|---|---|---|
| [`A2_ag_main`](A2_ag_main/) | Main benchmark: 107 AnalogGenie circuits (30 S, 30 M, 30 L, 17 XL); all methods | 1819 |
| [`A2_align`](A2_align/) | 33 real ALIGN designs (flattened, up to 156 devices); all methods | 561 |
| [`D_lt`](D_lt/) | 52 Circuits-LTSpice circuits with the human drawing as reference | 728 |
| [`E2_anon`](E2_anon/) | 45 AnalogGenie circuits with anonymized net names (n1, n2, ...) | 315 |
| [`B2_backbones`](B2_backbones/) | LLM backbones (GPT-6-astra, Claude Haiku 4.5, DeepSeek) on the 45-circuit ablation subset | 900 |
| [`C2_abl_sonnet`](C2_abl_sonnet/) | Ablations: no structure hints / text-only critic (Claude Sonnet 5) | 270 |
| [`C2_abl_norails`](C2_abl_norails/) | Ablation: no LLM rail roles | 90 |
| [`C2_abl_noblocks`](C2_abl_noblocks/) | Ablation: no LLM block constraints | 90 |
| [`C2_abl_nosym`](C2_abl_nosym/) | Ablation (rules): no symmetry constraints | 45 |
| [`C2_abl_norrr`](C2_abl_norrr/) | Ablation (rules): no rip-up & reroute | 45 |
| [`C2_abl_noflip`](C2_abl_noflip/) | Ablation (rules): no gate-side search | 45 |
| [`C2_abl_noislands`](C2_abl_noislands/) | Ablation (rules): no island decomposition | 45 |
| [`F_eesch`](F_eesch/) | EEschematic baseline (re-implementation) on 15 S + 15 M circuits | 60 |

## Input netlists

| folder | set | circuits |
|---|---|---|
| [`netlists/ag_main`](netlists/ag_main/) | AnalogGenie main benchmark | 107 |
| [`netlists/align_main`](netlists/align_main/) | ALIGN real designs | 33 |
| [`netlists/align_xxl`](netlists/align_xxl/) | ALIGN 978-device stress case | 1 |
| [`netlists/ltspice`](netlists/ltspice/) | Circuits-LTSpice (netlists extracted from the human drawings) | 54 |
| [`netlists/anon`](netlists/anon/) | anonymized AnalogGenie circuits | 45 |

## Methods

| method tag | meaning |
|---|---|
| `agent_vis` | ANCHOR (ours, full: LLM intent + VLM critique) |
| `agent_plan` | ANCHOR without critique (plan only) |
| `agent_novis` | ANCHOR with text-only critic |
| `agent_nohint` | ANCHOR without structure hints |
| `rules` | deterministic flow, no LLM |
| `rules_bon` | deterministic flow, best of N candidates (same budget as ANCHOR) |
| `weave` | Weave baseline (LTspice .asc, converted to .drawio for rendering) |
| `elk` | ELK layered-layout baseline |
| `direct` | LLM draws the schematic end to end |
| `eeschematic` | EEschematic baseline |
| `human` | human drawing (LTspice) |

Superseded runs (made with earlier code versions before bug fixes) and smoke/pilot runs are not included;
their numbers are not valid and are not used anywhere.
