# Project: Netlist2Schematic (SPICE netlist → analog schematic), target DAC

## Pipeline Status

```yaml
stage: paper            # idle | idea-discovery | implementation | training | review | paper
idea: "ANCHOR: verified, convention-aware netlist→schematic with LLM semantic intent (inverse of Masala-CHAI)"
contract: "DAC 2027 research track: abstract 2026-11-11, paper 2026-11-18; IEEE 6+1 pages, double-blind"
current_branch: main
baseline: "Weave, ELK, EEschematic (re-impl.), LLM-direct, Rules, Rules-BoN"
training_status: idle   # all final runs done on code tag freeze-v1.1
language: en
active_tasks: [ARIS review round 1 (Opus 5.5 reviewer panel + claim audit + compliance), paper revision]
next: "Apply review fixes; report net-label effect and LLM-intent usage honestly; human study (needs raters)"
last_updated: "2026-10-04"
```

Key artifacts: `paper/main.pdf`, `results/RESULTS.md`, `results/PAPER_STATS.txt` (scripts/analyze.py, scripts/paper_stats.py),
`examples/` (gallery + all final outputs), `human_study/` (study.html is gitignored; study_key.json must not reach raters).

## Three-way sync
- Local (hub): `E:\DAC\Netlist2Schematic` — remotes: `origin` (GitHub, private), `server` (ssh pw-server).
- Server: `/media/lenovo/data2/netlist2schematic/repo` (push with `git push server main`; receive.denyCurrentBranch=updateInstead).
  Server has NO GitHub/HF access; PyPI/conda through tuna mirrors. Conda env: `n2s` (python 3.11).
- Dev sync without commit: `scripts/sync.sh` (or scp single files) → server `dev/`.
- Raw runs live under `/media/lenovo/data2/netlist2schematic/{data,runs}`; the final runs' outputs are mirrored in
  `examples/all_outputs/` (superseded runs A_*, B_backbones, C_abl_*, E_anon, D_lt_stale_* are not).
- Paper builds on the server: `paper_build/` via `latexmk` (TeX Live); local MiKTeX is not used (it pops up installers).

## Project Constraints
- Server root disk is full; never write to `~` on the server beyond tiny files. data2 is shared — keep footprint < 5 GB.
- GPUs are shared (2× A6000, partly used by others) — use ≤1 GPU, small batch.
- API keys only in `.env` (gitignored) / server `~/.n2s_env` (chmod 600). Never commit keys.
- ARIS roles: executor = Claude Opus 5.5 (this session); reviewer = Claude Opus 5.5 subagents (user preference since
  2026-10-04; round 0 idea review used Fable 5.1), fed file paths only.
- On this Windows host the Bash tool can stall (many plugin hook processes); prefer PowerShell + ssh/scp.

## Non-Goals
- Circuit sizing, layout generation, digital schematics.

## Compute Budget
- LLM API: OpenAI-compatible proxy (Claude/GPT/Grok) + DeepSeek. Track tokens per run in results.
