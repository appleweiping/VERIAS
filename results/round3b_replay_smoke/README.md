# Saved-plan entry-point acceptance

This is one separate reproduction check, excluded from the formal result table. It follows the single-case instructions in `results/round3b_final/RUN.md` using newly created runtime and replay directories. The runtime was extracted from the delivered `formal_v4/frozen_runtime.tar.gz`; no repository checkout or edited engine file was substituted.

The replay copied only the original manifest, requests and inputs, then ran `plans --reuse-plans ... --no-new-calls`. All twelve saved responses matched their frozen request hashes. Newly incurred HTTP attempts and successful calls were both **0**, and neither an API-attempt nor a usage-ledger row was written. The shell supplied empty `DEEPSEEK_API_KEY` and `OPENAI_API_KEY` values and sourced no credential file; the empty values also prevent the frozen client's optional `setdefault` loader from adding usable keys.

The single job was `al_five_transistor_ota / anchor_v3 / seed 0 / primary / target 24`, using one layout job and two deterministic CP-SAT workers. It reached **24 distinct drawings** in 78 attempted evaluations. The actual saved raw and display files both passed electrical verification and full visibility, with zero severe defects and warnings. J=0, X=0 and Lw=0. `commands.sh` preserves the exact invocation; `evidence/` contains the logs, row, candidate/attempt traces, drawings, saved-file certificates, twelve-plan reuse accounting and source/output hashes.

The raw and display SHA-256 values differ from the original formal files because the five device `n2s_src` attributes now point to the new replay input directory. All XML geometry elements, visible labels and styles are identical. `evidence/summary.json` records the exact hashes and every changed attribute; the comparison does not claim byte-identical files across different absolute source paths.

The frozen runtime hash is `0719b85597baf9f76fb988e0628bff091b7aab4d3203bba03d6ee026882e1a0f`, and every extracted runtime file matches the frozen manifest. No command correction or engine change was needed. Full runtime and twelve full plans are intentionally not duplicated in this small evidence package; use the original formal archive and plans referenced by `RUN.md`.

The server replay remains in `/media/lenovo/data2/netlist2schematic/r3/codex_20261015b/experiment/formal_v4_replay_smoke`. `summarize.py` reads existing files and constructs the acceptance summary without making requests or running search. Re-executing `commands.sh` requires a new directory name because it refuses to overwrite the existing replay.
