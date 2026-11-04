# Netlist2Schematic continuation

Read `CLAUDE.md`, `refine-logs/round5/CODEX_TAKEOVER.md`, and the current
`implement-stage/{SPEC,ASSUMPTIONS,BUILD_NOTE}.md` before changing the framework.
Older handoffs describe historical states; use actual saved artifacts and reports
to determine what has already been completed. Paper writing is paused.

The user requests sol for routine execution/review and astra for major direction
and design. ARIS is pinned in `.aris/aris-version.json`; read the actual pinned
README, installation guide, applicable complete stage skills and shared contracts.
Project-local skill links are machine-local; restoration is documented in
`docs/cloud-environment.md`. Same-family semantic reviews remain provisional.

Initialize Bash from the checkout:

```bash
source scripts/cloud/env.sh
source scripts/cloud/eda-env.sh
source scripts/cloud/pdk-env.sh
```

Use fresh external run directories. The original 93 ALIGN files and 39-case
manifest are immutable source evidence. Do not guess missing PDK bindings,
primitive roles or numerical models. Preserve source pin order, model identity,
attributes, scope and declared boundaries. Keep frozen R2 behavior intact.

Saved-file structure, actual native extraction, original-image correspondence,
human readability and numerical simulation are separate obligations. Keep source
blockers and exhausted candidate budgets visible. A generic diagnostic model is
not an original foundry model. Validate the actual final saved artifact, not an
earlier candidate or a newly reconstructed schematic.

Relevant verification commands are in `docs/cloud-environment.md` and the build
note. Inspect exit status and exact report contents. Do not modify assertions or
reclassify failures to force a green result. The review deck and evidence package
are under `results/round5_review/`; use their case IDs when addressing manual
comparison feedback.
