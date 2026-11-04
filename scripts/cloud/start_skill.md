# Netlist2Schematic cloud startup

Use the existing checkout on `gpt/align-review-open-pdk-20261104`. Read `AGENTS.md`,
`CLAUDE.md`, `refine-logs/continuation-20261104/README.md`, the round-7 handoff and
frozen generality protocol, and current `implement-stage` records before edits.
This branch combines GPT 09d4ca21 and Claude 65009295. Never move or push main or
Claude's branch. Preserve the original 39 records and 93 source files; the current
review includes 55 records (13 primitive additions and three alternate views).
Current work is schematic generation, regression fixes, actual native verification,
the plain three-column review PPT and the separately labelled reconstruction of
Claude's existing frozen second sample. Writing and new baseline campaigns are
paused. Historical server paths are not this cloud environment's paths.
This cloud task is already isolated; do not create an extra Git worktree for
onboarding unless the user explicitly requests one. The detached frozen-sample
replay directory is a retained experiment fixture, not an active development checkout.
The review package is `results/align_review_20261104`; charge-pump source,
layout, invocation-category checks and regression evidence are in
`results/charge_pump_review_20261104`. The previous gate-driver checkpoint is
preserved in `results/gate_driver_review_20261104`. Strict admission remains47/8;
four explicit structural supplements give51 drawings,50 native passes,
1 external-context block and4 RF cases without admitted drawings.
Do not reinterpret those supplements or the separate SKY130 witness as recovered
original ALIGN PDK validation. All source/reference ambiguities remain recorded.
The charge-pump root was continued from its exact third selected drawing, with
no new root search; four child pages each used their first candidate. Keep its
failed predecessors and source hashes. Its functional layout is readable with
the supplied PU/PD detail pages, but mirror spacing differs from the reference.

ARIS is pinned by `.aris/aris-version.json` to commit
`f76ec8d6b77792e2242cca049e08d0cbb7d54e19`. The current source checkout is
`/workspace/refs/ARIS`; verify that commit before using it. Read its actual
README, SETUP_GUIDE, AGENT_GUIDE and each applicable complete Codex stage skill
and shared contracts. Follow literature, novelty, pre-experiment, implementation,
experiment and review stages; paper writing is paused. Reuse the stage records
and existing evidence rather than repeating completed campaigns. Routine executor
and reviewer use sol; major direction/design uses astra. Same-family reviews
remain provisional. Project-local skill links are machine-local; reinstall from
the pinned source if absent (see docs/cloud-environment.md).

Initialize every Bash shell (replace the checkout/prefix if configured differently):

```bash
cd /workspace/Netlist2Schematic
source scripts/cloud/env.sh
source scripts/cloud/eda-env.sh
source scripts/cloud/pdk-env.sh
```

Python is `.venv/bin/python` 3.11.17. The complete installer is
`bash scripts/cloud/install.sh`; it installs the maintained
`requirements-review.txt` under the checked-in transitive constraints, 55 locked
real EDA packages, and the official symbol subset. Run it only to create or repair
the environment. Set `N2S_CLOUD_PREFIX` before installation/sourcing to override
the default `/workspace/n2s-cloud`. The checkout is detected from the script path.

Native tools are real Xschem 3.4.5, ngspice 41, and EDA Netgen 1.5.272; Magic is
also in the original EDA lock. Wrappers, shims, caches, Python distribution and
the symbol subset live in the external prefix. `PDK_ROOT` points only to pinned,
unmodified SKY130/IHP Xschem symbols/configuration and their small Tcl dependencies;
the default startup PDK contains symbols only. The separately pinned, licensed
SKY130 numerical witness and its required model subset are portable under
`results/open_pdk_review_20261104`; see `docs/open-pdk-review.md`. It does not provide
missing original ALIGN foundry models. There is no full physical-signoff PDK or
Cadence installation. Optional LTspice dataset reading uses the checksum-locked
Weave pin table (`scripts/cloud/install-weave-pin-table.py`); it is not the Weave
CLI baseline installation. Do not equate symbol loading, geometric readback, native pin fidelity, and numerical
simulation. Simulation requires an explicit complete testbench and suitable models.

No daemon, browser server, GPU, API key, or credential changes are needed.
`OPENAI_OFFLINE=1` is a historical variable, not a network guard: use the rules arm
and mocked tests to avoid model requests. Preserve platform proxy/CA trust, TLS
verification, package checksums, and credentials without printing them.

Cheap readiness check (no search or test suite):

```bash
bash scripts/cloud/verify-startup.sh
```

When the task requires deeper validation, use a fresh external output directory:

```bash
# Actual flat/hierarchical Xschem -> Netgen/ngspice plus official-symbol tests:
bash scripts/cloud/verify-startup.sh --native
# 24-candidate five-transistor rules search, presentation/readback and PNG:
bash scripts/cloud/verify-startup.sh --generation
```

For curated regression, source all three environments first, then use
`bash scripts/server/verify_round3b.sh "$N2S_REPO" "$N2S_CLOUD_PREFIX/acceptance"`
and the task's relevant round4/round5/round6/round7 tests. The native environment explicitly
sets the executable paths, so the unchanged server wrapper uses the actual tools.
Inspect command status, JSON assertions and exact fail/skip/XPASS counts; an output
file or a zero-status runner alone is not a verification result. Use modest search
parallelism: one or two jobs, each with two solver workers. Do not rerun expensive
campaigns simply to initialize a restored shell.

See `docs/cloud-environment.md` for locks, source provenance, scope, install
prerequisites, and the distinction between earlier validation and this helper
revision's syntax-only checks. The environment draft is not published by these
files; saving/publishing settings is a separate explicit action.
