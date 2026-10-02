# Project: Netlist2Schematic (SPICE netlist → analog schematic), target DAC

## Pipeline Status

```yaml
stage: idea-discovery   # idle | idea-discovery | implementation | training | review | paper
idea: "Netlist→analog schematic generation (inverse of Masala-CHAI)"
contract: ""
current_branch: main
baseline: ""
training_status: idle
language: en
active_tasks: [literature survey A-D]
next: "Fold literature into idea-stage/IDEA_REPORT.md; novelty check; refine method"
last_updated: "2026-10-02"
```

## Three-way sync
- Local (hub): `E:\DAC\Netlist2Schematic` — remotes: `origin` (GitHub), `server` (ssh pw-server).
- Server: `/media/lenovo/data2/netlist2schematic/repo` (push with `git push server main`; receive.denyCurrentBranch=updateInstead).
  Server has NO GitHub/HF access; PyPI/conda through tuna mirrors. Conda env: `n2s` (python 3.11).
- Large artifacts (datasets, renders, runs) live under `/media/lenovo/data2/netlist2schematic/{data,runs}` and are NOT committed;
  small result tables/JSON summaries are committed under `results/`.

## Project Constraints
- Server root disk is full; never write to `~` on the server beyond tiny files. data2 has ~27 GB free (shared!) — keep footprint < 5 GB.
- GPUs are shared (2× A6000, partly used by others) — use ≤1 GPU, small batch.
- API keys only in `.env` (gitignored) / server `~/.n2s_env` (chmod 600). Never commit keys.
- ARIS roles: executor = Claude Opus 5.5 (this session); reviewer = Claude Fable 5.1 subagent, fed file paths only.

## Non-Goals
- Circuit sizing, layout generation, digital schematics.

## Compute Budget
- LLM API: OpenAI-compatible proxy (Claude/GPT/Grok) + DeepSeek. Track tokens per run in results.
