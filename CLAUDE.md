# Project: Netlist2Schematic (SPICE netlist → analog schematic), target DAC

## Current task (round 6b, set 2026-11-08) - read `refine-logs/round6b/HANDOFF.md` first

Dev-only readability of complex drawings and the known defects first; PPT and paper only after framework and
experiments are complete; no subscription-vs-API comparison; the batch loop and the interactive Claude Code path are
ONE framework (workbench tools shared by the fixed loop, the API agent, the MCP server and the CLI). The request is
verbatim in the round-6b handoff §1; round 6 below still describes the overall goal.
Later direction (verbatim in the round-6b handoff §1b): the primary target is reproducing the OFFICIAL drawing behind
each netlist; be SOTA against EXTERNAL published frameworks (no internal baselines in the paper); add components when
not SOTA (a component weak on one class may stay if the overall result wins).

## Previous task (round 6, set 2026-11-07) - read `refine-logs/round6/HANDOFF.md` first

Refactor into model access layer / xschem editor layer / engineering layer; Claude Code (Opus 5.5, subscription) as
the development model, any API model through `configs/models.toml`; Claude operates xschem through the project's
commands; multi-dataset benchmark (`data/r6_bench`), component ablations, baselines, review deck by dataset and type,
DAC paper (`paper/r6`). The user's request is verbatim in the round-6 handoff §1. Round 5 (below) is superseded.

## Previous task (round 5, set 2026-10-31) — read `refine-logs/round5/HANDOFF.md` first

The user's current request (verbatim in the round-5 handoff) has three parts:
- Use the ALIGN dataset only: 39 "netlist + official schematic" pairs in `data/align_pairs/`.
- Generate every schematic with our framework, compare it with the official drawing, and fix the framework by cause,
  with a no-regression rule over all pairs.
- Deliver a plain PPT with one slide per pair (netlist | our drawing | official drawing). Iterate with the user's
  manual review until no problem remains.

No new baselines and no paper work for now. Experiments run on the server `n2s-seeta3` (`/root/autodl-tmp/n2s`), not
locally.

## Previous goal (round 4, set 2026-10-18)

The governing objective is the user's verbatim goal in `refine-logs/round4/GOAL.md`: understand the whole framework
and recent literature, diagnose why LLM-free ≈ LLM-intent, ablate every component, investigate human-drawn
ground truth and reference-based metrics, test expert knowledge / Designer–Reviewer feedback only where it gives a
verifiable gain, run a bounded ALIGN-public/examples experiment, keep strict electrical verification, and sync
local/server/GitHub. LLM calls in this round use `claude-opus-5-5`. Round-4 records live in `refine-logs/round4/`.
**Taking over? Read `refine-logs/round4/HANDOFF.md` first** (environment, server `n2s-seeta`, conventions, run state,
open tasks, changelog). Keep its §5/§6/§8 current after every step; LOG.md holds the dated facts.
Delivered drawings name their internal nodes (`src/n2s/net_annotations.py`, checked by `n2s.reverify`; a name with
no clear position is reported, not forced); keep this in every new output path (the production display copy
`junctions.write_presentation` and `scripts/r4_figures.py` already do it). Scored search candidates carry no names.
The section below is the previous (R3b) request and is retained as history.

## Previous work (2026-10-15)

Read `PROJECT_STATUS.md` first. The current request is to integrate and accept the framework, then test actual
DeepSeek calls on a representative subset of ALIGN-public/examples. The old schedules below are historical;
do not automatically launch NSX/AnalogGenie campaigns or assume that the LLM must win. All eight outstanding
implementation branches are now merged; full integration gates and the ALIGN pilot determine completion.
Use `scripts/run_align_deepseek.py` for the production r3 pilot and `n2s.search.run_arrangement` for its API.
Keep `scripts/run_bench.py` as the round-2 reproduction path. Never relabel round-2 topology checks as r3 fidelity.
Explicit source hierarchy and a portable Virtuoso backend prototype are included in this bounded iteration.
No lab Virtuoso/PDK environment is available yet; do not claim native Cadence validation or launch new-source
experiments until the user supplies the environment or data and asks for that work.

## Historical planning record (superseded by PROJECT_STATUS.md)

```yaml
stage: idea-discovery   # round 3 (re-design after the user's 8-point critique of 2026-10-13); idle | idea-discovery | implementation | training | review | paper
idea: "ANCHOR: verified, convention-aware netlist→schematic; the LLM decides which nets become labels (inverse of Masala-CHAI)"
contract: "DAC 2027 research track: abstract 2026-11-11, paper 2026-11-18; IEEE 6+1 pages, double-blind"
current_branch: main
baseline: "Weave (fair rendering), ELK, EEschematic (re-impl.), LLM-direct, Rules, Rules-BoN, Rules-BoN+L"
training_status: idle   # round-2 runs complete on code tags freeze-v2 / freeze-v2.1 (stage 1-3 + resume after server crash)
language: en
active_tasks: [round-3 diagnosis & design workflow (8 issues -> refine-logs/round3/I*_design.md, refine-logs/ROUND3_PLAN.md)]
next: "Round 3: parameter-aware + port-bound verification, input audit, native EDA output/re-netlist/ECO, strong non-LLM label selectors, comprehension tasks, factorial attribution, functional hierarchy + scaling, locked new-source test set"
last_updated: "2026-10-13"
```

Key artifacts (round 2, final): `paper/main.pdf`, `results/RESULTS_v2.md` (scripts/analyze_v2.py; tables from
scripts/make_tables_v2.py), `refine-logs/SELECTION.md` (pre-registered choice: FINAL = agent_labels),
`examples/` (round-2 gallery; `all_outputs_round2/` = every final output; round 1 kept in `all_outputs/`, `round1_gallery/`),
`human_study/` (study.html = rater page; study_key.json must not reach raters; README has the protocol).
Repository documentation: README.md (formal overview), THIRD_PARTY.md (pins/licenses), data/, cache/, results/logs/,
scripts/server/ READMEs.
Round 1 (superseded): results/RESULTS.md, results/PAPER_STATS.txt.
Round-2 ARIS review (Opus 5.5 panel) was stopped on 2026-10-05 and is superseded by the user's 8-point critique of
2026-10-13 (round 3). `paper/ANCHOR_DAC2027_Revised.pdf` = the user's cautious ChatGPT/Codex-assisted text revision of the
round-2 paper (PDF only, no LaTeX sources); use its wording as the baseline for honest claims.
Round-3 critique, verbatim: parameter-aware equivalence; fixed port bindings; strong non-LLM label selectors; task-based
comprehension evidence; sharpened contribution + factorial attribution; functional hierarchy + conflict-resolved
recognition + scaling; input completeness audit + native EDA output/re-netlist/ECO; locked new-source test set and
non-circular readability evaluation.
Server helper scripts live in /media/lenovo/data2/netlist2schematic/ (not /tmp: the server crashed and rebooted on
2026-10-05 00:26 and /tmp was wiped). Long jobs: start with `setsid nohup ... < /dev/null &`.

## Three-way sync
- Local (hub): `E:\DAC_ANCHOR\Netlist2Schematic` (moved from `E:\DAC` by the user, 2026-10) — remotes: `origin` (GitHub,
  private), `server` (ssh pw-server). Sibling folders: `E:\DAC_ANCHOR\{refs,tools,scratch,local_archive,slides}`.
- Server: `/media/lenovo/data2/netlist2schematic/repo` (push with `git push server main`; receive.denyCurrentBranch=updateInstead).
  Server has NO GitHub/HF access; PyPI/conda through tuna mirrors. Conda env: `n2s` (python 3.11).
- Dev sync without commit: `scripts/sync.sh` (or scp single files) → server `dev/`.
- Raw runs live under `/media/lenovo/data2/netlist2schematic/{data,runs}`; the final runs' outputs are mirrored in
  `examples/all_outputs_round2/` (round 2) and `examples/all_outputs/` (round 1).
- Tracked since 2026-10-05: `data/raw/` (benchmark sources), `cache/` (LLM cache archive + ledger), `results/logs/`
  (round-2 run logs only), `scripts/server/` (round-2 helper scripts), `human_study/study.html`.
- User policy (2026-10-05): upload everything meaningful; trivial material stays local only. Local-only (not in git):
  `E:\DAC_ANCHOR\local_archive\` (superseded/pilot/smoke runs and stale dev copies fetched from the server, round-1/
  pilot/setup logs, transfer bundles, one-off scripts; README inside), `E:\DAC_ANCHOR\scratch\`, `E:\DAC_ANCHOR\refs\`
  (third-party clones, pinned in THIRD_PARTY.md), `E:\DAC_ANCHOR\tools\` (draw.io AppImage), `E:\DAC_ANCHOR\slides\`
  (user's slide deck), `scripts/_api_probe*.py` (gitignored).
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
