# ANCHOR integration status — 2026-10-15

The current user request takes priority over the older research schedule: finish and verify the framework, test
DeepSeek on a practical representative subset of ALIGN-public/examples, and synchronize local/GitHub/server.
Do not automatically expand this effort to NSX or AnalogGenie experiments or optimize on test results.

## Starting state

Local main, origin/main and the server checkout all started at `1880d4c`. Main had merged FE1, DATA and EVAL-A;
eight substantial implementation branches were still separate. The old main pipeline therefore still used the
round-2 topology/name-presence test. Skeleton test passes were not evidence of completed implementation.

## Integration in this session

Merged without conflicts: FE2 `94ddd23`, VERG `8e41e45`, VERC `7ee15ff`, VERD `d41f221`, EDA `18f3d23`,
ENG1 `923bf13`, ENG2 `5afbc9f`, M3 `65f2a15`. Original worktrees and their uncommitted edits are preserved.
Reviewed pending fixes are copied into main explicitly; no worktree is reset or cleaned.

The integration joins strict parsing/input accounting, parameter/reference/card preservation, name-bound
file verification, visible attribute rendering, conflict-resolved recognition, hierarchy/block placement,
xschem/SPICE export and edit/reverify utilities. A production arrangement-search bridge replaces the probe's
topology-only acceptance with the full r3 contract. Round-2 reproduction remains explicitly separate.

## Verified implementation

The production path is `scripts/run_align_deepseek.py` -> `n2s.search.run_arrangement` -> the arrangement engine
with `production=True` -> round-3 drawing and saved-file verification. This is distinct from the old round-2
runner and retired label-search skeletons. The implementation branches are now called from this path.

The consolidated acceptance suite passed **865 tests, with 2 explicit legacy/probe skips and 1 XPASS**.
It covers strict input accounting, parameter scopes, bound device/port/power identities, reference validation,
saved-file edits, the integrated arrangement engine and native EDA adapters. A later reader fix preserves the
original XML while processing free annotations; its focused regression passed separately. The frozen benchmark
source is archived, and the final reader is checked against its saved output separately.

All 39 available ALIGN decks pass strict parsing; the fixed 12-case sample passes semantic SPICE preflight.
This does not assert support for all SPICE dialects: unsupported elements, unresolved references and unsupported
rendering cases fail explicitly. The complete certificate is stronger than legacy `exact_strict` topology.
Geometric visibility remains a separately reported level; semantic preservation does not mean every label is
comfortably readable.

The actual xschem -> native netlist round trip passes the full preservation check. Netgen reports MATCH. A small
explicit level-1 MOS model circuit agrees at 639 DC/AC/transient values in ngspice; a changed resistor is detected.
This is model-limited independent EDA evidence, not real-PDK validation. See `results/round3_native`.

## Explicit hierarchy and native backend

`n2s.design_hierarchy` preserves original definitions, ordered interfaces, paths, local/global nets, defaults and
instance overrides independently from inferred functional groups. Nested/repeated scope and controlled expansion
tests pass. The small five-page hierarchy passes actual saved-page extraction and reconstructed whole-circuit
verification. ALIGN VCO preserves 4 definitions, 26 child instances and 144 flattened devices; its source-scope
audit passes, while its full drawing remains unverified because 3 of 27 macro/leaf pages fail routing/binding.
The other 24 pages pass. This limitation is retained in `results/round3_hierarchy`, not hidden by a partial score.

`n2s.eda.virtuoso` and `scripts/export_virtuoso.py` deliver portable electrical/geometry data, explicit mapping
templates, native SKILL generation, hierarchy references and a post-check database audit. Small flat and five-cell
hierarchical handoff packages are in `results/round3_virtuoso`. **Native execution and native netlist verification
have not run**: the user confirms no Virtuoso/PDK/license environment is available. Measured masters, coordinate
fits, property/CDF maps and lab netlisting must be supplied; unsupported native context is rejected explicitly.
See `docs/VIRTUOSO_PROTOTYPE.md`. xschem results do not replace this acceptance.

## DeepSeek experiment

The fixed experiment is still running; its final results and limits will be recorded here before release.

Server staging tree: `/media/lenovo/data2/netlist2schematic/r3/codex_20261015/tree`.
Test logs: the sibling `logs/` directory. The final verified results will be copied into this repository.
Python: `/media/lenovo/data2/anaconda3/envs/n2s/bin/python`.

The source is ALIGN-public commit `8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18`. The 12 circuits were selected for
family/size coverage before outcome inspection. Four development cases are repeated at seed block 100; all 12
use seed block 0. Five arms share 8/12/8 arrangement/move/label caps, paired seeds, de-duplication and selection.
Actual evaluation counts and exhaustion are recorded, not assumed equal. A rule-default diagnostic and three
fixed development cases with latency-derived extra no-LLM budget are reported separately. This is familiar-source
engineering acceptance, not unseen-source generalization or a professional comprehension experiment.

## Synchronization

Local hub: `E:/DAC_ANCHOR/Netlist2Schematic`; GitHub: `origin`; server: `server` / `pw-server`.
Push reviewed commits only after checks, without force or reset. Do not overwrite unrelated server work.
An app heartbeat checks progress and non-destructive synchronization every four hours; it stays quiet on unchanged
state. Credentials remain in the existing ignored environment configuration.
