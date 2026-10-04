# Run logs (round 2)

These are the console logs of the second-round runs behind the paper's numbers, copied from `logs/` of the experiment
server. Each `run_bench.py` log lists the pending jobs and one line per finished job (circuit, method, exactness,
crossings, error). Each `run_evals.py` log lists the evaluation jobs and their outcomes. The run directories named
here are exported in `examples/all_outputs_round2/`.

| Log file(s) | Run directory | Content |
|---|---|---|
| `stage1.log`, `stage2.log`, `stage3.log`, `resume.log` | — | stage launchers and the resume after the server restart (2026-10-05) |
| `A3_dev.log`, `A3_dev_xl.log`, `S2_xl.log`, `S2_xl_resume.log` | `A3_dev`, `A3_devxl`, `A3_devxl_final` | AG-dev: all configurations, controls and baselines; ANCHOR on tier XL |
| `A3_test.log`, `S2_test.log` | `A3_test` | AG-test (held out) |
| `A3_align.log` | `A3_align` | ALIGN |
| `D3_lt.log`, `S2_lt.log` | `D3_lt` | Circuits-LTSpice |
| `E3_anon.log`, `E3_anon_test.log`, `S2_anon*.log` | `E3_anon`, `E3_anon_test`, `E3_anon_decl`, `E3_anon_test_decl` | anonymized netlists (both label rules) |
| `C3_*.log` | `C3_abl_*` | component and prompt ablations |
| `B3_gpt.log`, `B3_haiku.log`, `B3_ds.log` | `B3_backbones*` | LLM backbones |
| `R3_*.log` | `R3_align_s1/s2`, `R3_abl_s1/s2` | independent repeats (including resumed parts) |
| `T3_time.log`, `T3_note.log` | `T3_time` | isolated runtime (start/end times and concurrent jobs) |
| `V3_test_vrt.log`, `V3_test_pref.log`, `V3_align_vrt.log`, `V3_align_pref.log`, `V3_lt_pref.log` | `A3_test`, `A3_align`, `D3_lt` (`evals.jsonl`) | VLM round trip, blind preference and judge validation |
| `analyze_v2.log` | — | output of `scripts/analyze_v2.py` |

Logs of round 1, of pilot and smoke runs, and of the environment setup are not included (see `README.md`, Section 15).
Timestamps written by `date` on the server are in Chinese locale (UTF-8).
