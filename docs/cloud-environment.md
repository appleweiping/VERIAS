# Reproducible cloud environment

`scripts/cloud/` packages the user-prefix workflow validated on the Linux x86_64
cloud instance on 2026-11-04. It installs core Python, review/PPT tooling, actual
native EDA executables, and a small official Xschem symbol subset. Repository
source and tests are not rewritten by setup. No root access, API credential,
live service, GPU, full PDK or Cadence installation is required.

## Install and initialize

Prerequisites are Bash, `uv` (the validated instance used 0.13.4), Python 3 for
bootstrap helpers, `curl`, `tar` with bzip2, `timeout`, standard Unix utilities,
and a system Cairo runtime for CairoSVG. The managed cloud image already supplied
these. PPT-to-PDF and pixel inspection additionally use the image's `soffice`
(LibreOfficeDev 26.8.0.0.alpha0, commit 2c87e51eeaa2b413ff4ae097b2705eea1995d8e5)
and `pdftoppm` (Poppler 26.05.0). These host tools are not installed or pinned by
the Python/EDA installer; verify them when restoring on a different image.
The native package lock targets Linux x86_64/glibc, not macOS or ARM.
Keep the platform HTTPS proxy, CA trust and configured package-index settings.
Do not disable TLS verification or embed credentials in files.

From any checkout location:

```bash
cd /workspace/Netlist2Schematic
# Optional; default shown. Set before both installation and sourcing.
export N2S_CLOUD_PREFIX=/workspace/n2s-cloud
bash scripts/cloud/install.sh
source scripts/cloud/env.sh
source scripts/cloud/eda-env.sh
source scripts/cloud/pdk-env.sh
```

The scripts locate the repository from their own path; `N2S_REPO` can explicitly
override it. Python 3.11.17 is managed under `$N2S_CLOUD_PREFIX/python`, and the
virtual environment is the ignored repository `.venv`. An existing virtual
environment with a different Python version is preserved and causes an error.
EDA binaries, wrappers, shims, package caches, plotting caches and symbol files
are under the external prefix. Setup also creates external `env.sh`, `eda-env.sh`
and `pdk-env.sh` entrypoints that source the checked-in versions. Re-source all
three in each new shell; filesystem persistence does not preserve shell exports.

`install.sh` installs from `requirements-review.txt`, which includes the maintained
`requirements.txt`, with the complete 34-package `python-constraints.txt` snapshot.
This pins transitive versions without replacing the maintained requirements.
It runs the EDA and symbol installers, then cheap readiness checks. It does not
launch generation, a test suite or a remote/LLM campaign. Review dependencies
include `python-pptx==1.0.2` and its resolved dependencies. The package constraints
pin versions; they are not a Python wheel hash lock. Python packages use `uv`'s
configured index and ordinary TLS/package metadata validation.

## Native sources and checksums

| Lock | Scope and verification |
| --- | --- |
| `bootstrap.lock.json` | micromamba 2.10.0, fixed conda-forge archive URL, SHA256 checked before extraction/execution |
| `eda-explicit.txt` | Original 55 exact conda-forge/litex-hub archive URLs with upstream MD5 fragments; copied from `results/round3b_environment/tools/eda_explicit.txt` |
| `eda-packages.lock.json` | The same 55 unique archives, byte lengths, MD5 and SHA256 from the independent verification of the actual installed archives |
| `pdk-sources.lock.json` | 10 original upstream files, fixed Git commits, HTTPS URLs, byte lengths and SHA256 |

micromamba is a separate bootstrap archive, not a 56th EDA package. The installed
environment has 55 `conda-meta/*.json` package records; its additional `history`
file is not a package. micromamba validates the explicit MD5 fragments during
installation. The independent verifier then checks every retained archive's byte
length, MD5 and SHA256 and verifies installed package identities against the lock.
It writes `$N2S_CLOUD_PREFIX/eda-packages-verified.json`. Retain `eda-cache` if
you need to replay archive verification; an absent archive is reported as an error.
An existing EDA prefix is checked rather than silently replaced or upgraded.

The Xschem conda build identifier is `3.4.4_558_g6405ac4c`; the executable reports
**3.4.5**. The other validated executable versions are **ngspice 41** and EDA
**Netgen 1.5.272**. The original lock also installs Magic 8.3.465 and Tcl/Tk,
graphics/font and numerical runtime dependencies. This is the circuit LVS Netgen,
not the unrelated Python meshing package.

`configure-eda.py` copies the existing validated headless wrappers from
`results/round3b_environment/tools`, changing only their default installation paths.
It creates the executable shims and exports `N2S_XSCHEM`, `N2S_NGSPICE`,
`N2S_NETGEN`, `N2S_NETGEN_LVS`, `N2S_EDA_TOOLS`, and `XSCHEM_SHAREDIR`.
The wrappers retain private per-run Xschem directories, timeout handling,
missing-symbol rejection and report-based Netgen verdicts. Source `eda-env.sh`
before the unchanged `scripts/server/verify_round3b.sh`; its historical fallback
paths are then overridden. No altered copy of the acceptance script is needed.

## Official symbols only

The installer downloads unmodified, individually checksummed source files:

- SKY130: [StefanSchippers/xschem_sky130](https://github.com/StefanSchippers/xschem_sky130),
  commit `2bfd7d654e12492d47986b78e68bb770e633b5da`: `xschemrc`,
  `nfet_01v8.sym`, `pfet_01v8.sym`, and the original Apache-2.0 license.
- IHP: [IHP-GmbH/IHP-Open-PDK](https://github.com/IHP-GmbH/IHP-Open-PDK),
  commit `5e6d592e4002946a4616f798c357f0f3c06cf3b6`: `xschemrc`,
  `xschem-drc`, `xschem-menu`, `sg13_lv_nmos.sym`, `sg13_lv_pmos.sym`,
  and the original Apache-2.0 license.

The 10 source files total 109,180 bytes. IHP's sourced Tcl dependencies are
included; installed stock Xschem supplies stock devices and
`ngspice_backannotate.tcl`. `PDK_ROOT` points at this subset under the prefix.
Upstream optional model/start-page/standard-cell references are not installed.
There are no foundry transistor models, GDS, physical DRC/LVS decks or full PDK.
Symbol/netlist tests establish actual symbol loading and pin/model/parameter
preservation. They do not establish foundry simulation or physical signoff.

Recheck installed source files without downloading:

```bash
python scripts/cloud/install-pdk-symbols.py --verify-only
python scripts/cloud/verify-eda-packages.py
```

## Optional LTspice reader pin table

The LTspice reader uses the original Weave symbol pin table. Raw `.asc` files
alone do not supply this dependency. Install the repository's documented Weave
revision without installing or running its baseline CLI:

```bash
python scripts/cloud/install-weave-pin-table.py
source scripts/cloud/env.sh
python scripts/cloud/install-weave-pin-table.py --verify-only
```

`weave-sources.lock.json` pins upstream commit
`31532c9f510fa233bf8937c2c53a06c61c074c32`, the unmodified `cli/symbols.json`
and upstream README, with byte lengths, SHA256 and Git blob hashes. The README
contains upstream's MIT license statement; there is no separate license file at
that revision. Files and their source receipt stay under
`$N2S_CLOUD_PREFIX/weave`. Cloud initialization sets `N2S_WEAVE_SYMBOLS` when
the installed table exists; an explicit value is preserved. Without that
override the reader retains its legacy `WEAVE_DIR/symbols.json` path. The
baseline's CLI path and execution are unchanged.

## Readiness and task validation

```bash
# Imports, exact Python package versions, dataset path, CairoSVG/PPTX output,
# native executable startup and all 10 installed symbol hashes. No search/tests.
bash scripts/cloud/verify-startup.sh

# Optional, costs more: real flat and hierarchical native smoke workflows,
# level-1/explicit-model ngspice checks, Netgen and the two official-symbol tests.
bash scripts/cloud/verify-startup.sh --native

# Optional, costs more: 24-candidate rules search for five_transistor_ota,
# presentation/visibility/saved-file checks and SVG -> PNG decoding.
bash scripts/cloud/verify-startup.sh --generation
```

The optional modes write fresh `native-startup.*` or `generation-startup.*`
directories under the prefix. Broader regression remains task dependent:

```bash
task_check_dir=$(mktemp -d "$N2S_CLOUD_PREFIX/regression.XXXXXX")
bash scripts/server/verify_round3b.sh "$N2S_REPO" "$task_check_dir/acceptance"
python -m pytest -q tests/round4 tests/round5 --junitxml="$task_check_dir/round45.xml"
```

Inspect exit codes, JSON assertions and actual pass/fail/skip/XPASS counts.
Drawing verification, ordered native pins/attributes, and numerical simulations
are separate evidence. The smoke scripts supply their own simple analytic/level-1
models; symbols alone do not make an arbitrary ALIGN circuit simulatable.
`OPENAI_OFFLINE` is historical configuration and does not block HTTP; choose
the rules arm and mocked tests when no model calls are requested.

## Evidence and environment-settings draft

Earlier instance validation installed and independently checked all 55 EDA
archives. Actual ngspice divider checks passed OP/AC/transient with analytic DC
output 1.2 V and maximum AC absolute error about `1.12e-16`. After adding the
original symbols, the unchanged Xschem suite passed all 24 tests, including both
SKY130/IHP symbol cases (2 passed, 22 deselected in the focused run). Those
installation/evidence files remain under `/workspace/n2s-cloud`; they are not
copied into the repository as caches or binaries.

This repository helper revision passed Bash/Python syntax checks and the actual
cheap `verify-startup.sh` against the prepared instance: all 34 Python packages,
native executable startup and all 10 symbol hashes passed. The pinned Xschem
version command returns 1; the helper accepts it only with its exact version
signature. The adapted combined installer and restoration in a
fresh cloud task have **not** been replayed. Earlier native results describe the
existing instance, not a new install of these adapted scripts.

## Pinned ARIS workflow

The version, stage/model policy and review limits are in `.aris/aris-version.json`.
The current checkout `/workspace/refs/ARIS` is fixed at
`f76ec8d6b77792e2242cca049e08d0cbb7d54e19`. Its actual README, SETUP_GUIDE,
AGENT_GUIDE, applicable Codex skills and shared contracts were read for this work.
Writing is paused; sol handles execution/review and astra major design.

Project-local skill symlinks are ignored because they refer to that external
checkout. To restore them, first obtain and verify a clean source checkout at the
exact commit (preserve any existing different checkout), then run:

```bash
git -C /workspace/refs/ARIS rev-parse HEAD
# Must equal the pinned SHA before installing/reading skills.
bash /workspace/refs/ARIS/tools/install_aris_codex.sh "$N2S_REPO" \
  --skills research-lit,novelty-check,research-refine,experiment-bridge,run-experiment,analyze-results,research-review,experiment-audit,research-implement-feature \
  --quiet --no-doc
```

The upstream URL is
https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep.git . Read the
fixed version's full stage skill and referenced contracts before each applicable
stage. Existing CLAUDE.md and research history remain authoritative context;
`implement-stage/` and `refine-logs/round5/` record this continuation. No external
messages or new paper/baseline campaigns are authorized by this setup alone.

Suggested complete environment `install_script` value, also saved in
[`scripts/cloud/install_script.sh`](../scripts/cloud/install_script.sh):

```bash
#!/usr/bin/env bash
set -euo pipefail
TASK_REPO=${N2S_REPO:-/workspace/Netlist2Schematic}
bash "$TASK_REPO/scripts/cloud/install.sh"
```

Suggested `start_skill` value: the full text of
[`scripts/cloud/start_skill.md`](../scripts/cloud/start_skill.md).
These are reviewable draft files. The primary agent separately saves their text
to the environment configuration draft; this does not publish settings, change
network policy, or establish restoration in a new task. New repository changes
are local commits until explicitly published to a remote. Fresh-task restoration
of local-only commits has not been verified.
