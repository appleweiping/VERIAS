# Server helper scripts (round 2)

These shell scripts were used on the experiment server during the second development round, in addition to the
launch scripts in `scripts/` (`launch_v2_stage1.sh`, `launch_v2_stage2.sh`, `launch_v2_stage2b.sh`,
`launch_v2_stage3.sh`, `launch_v2_resume.sh`). They record how the runs were sequenced and how the analysis, the
example gallery, the full output export and the paper were produced. Paths refer to the server workspace
`/media/lenovo/data2/netlist2schematic/`. Long jobs were started with `setsid nohup … < /dev/null &`.

| Script | Purpose |
|---|---|
| `queue_stage2.sh` | Waits until stage 1 has finished (`STAGE1_DONE` in `logs/stage1.log`), then starts stage 2 with `FINAL=agent_labels`, the configuration chosen by the pre-registered rule |
| `queue_stage3.sh` | Waits for stage 2 (`STAGE2_DONE`), then starts the VLM evaluations of stage 3 |
| `t3_now.sh` | Isolated runtime measurement (`runs/T3_time`): selects the first 10 circuits per tier S–L of AG-dev (`runs/T3_ids.txt`) and runs Weave, ELK, Rules, Rules-BoN and ANCHOR one job at a time, without PNG export |
| `analyze_now.sh` | Runs `scripts/analyze_v2.py` over all runs and writes `results_v2/RESULTS_v2.md`; optionally re-scores the EEschematic run first (`RESCORE_EESCH=1`) |
| `export_v2.sh` | Exports every round-2 output with `scripts/export_outputs_v2.py`; the result is `examples/all_outputs_round2/` |
| `gallery_run.sh` | Builds the example gallery with `scripts/make_gallery.py` and exports its PNGs with draw.io (`scripts/drawio_export.sh`); the result is `examples/` |
| `build.sh` | Builds the paper with `latexmk` in `paper_build/`; `REGEN=1` regenerates the figures first |
