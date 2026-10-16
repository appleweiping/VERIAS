# EDA environment recovery notes

This is a text-only recovery package collected from the existing server tool directory. The four files in `tools/` and the installed Netgen text launcher in `launchers/` are byte-for-byte copies; `manifest.json` records their SHA-256 hashes and source paths. No environment file containing credentials was read, no PDK or binary was copied, and no tools were installed or native acceptance rerun for this archive. `eda_explicit.txt` contains 55 pinned public conda package URLs with checksums, not a copy of the installed environment.

Versions come from the existing [TOOLCHAIN record](../../refine-logs/round3/TOOLCHAIN.md): xschem package `3.4.4_558_g6405ac4c` (self-report `3.4.5`), Netgen `1.5.272_0_g178af5f` (self-report `1.5.272`), ngspice `41`, and optional Magic `8.3.465_0_g5477395`. The project Python environment is Python `3.11.17`; its dependencies are pinned in [requirements.txt](../../requirements.txt), whose archive-time hash is in the manifest. The formal experiment's actual runtime/package record belongs to [round3b_final](../round3b_final/README.md); these recovery notes do not replace it.

## Restore on another Linux host

1. Install the EDA environment at your chosen prefix using the archived explicit conda specification. Install the project requirements into the separate project Python environment. This archive did not perform either installation.
2. Place the archived tools under your installation's tools directory. Before sourcing `eda_env.sh`, change its fixed `N2S_ROOT` assignment to your installation root. It otherwise silently replaces an inherited setting. Its default PDK selection is historical; the level-1 native checks below do not need a PDK.
3. Both `xschem_netlist.sh` and `netgen_lvs.sh` also contain that fixed original prefix. Change those copies' prefix, or supply `N2S_XSCHEM` and `N2S_NETGEN` explicitly so the wrappers use your installed tools. Set `N2S_NETGEN_LVS` to the restored LVS wrapper and `N2S_EDA_TOOLS` to its directory. Set `N2S_NGSPICE` to the installed simulator and `XSCHEM_SHAREDIR` to the installed xschem resources. Give the shell scripts executable permission.
4. `eda_bin` was a directory of symlinks, not portable executables. [eda_bin_links.tsv](eda_bin_links.tsv) records all six relative targets; recreate only the links you need under the new tools directory. Do not copy the original absolute symlinks. xschem and ngspice targets are binaries and are intentionally absent here.
5. Prefer the newly installed Netgen launcher's paths. The archived `launchers/netgen` is evidence of the existing launcher: it hard-codes the original installation prefix in its `wish`, Tcl, console and `netgenexec` locations. If reusing this text launcher, replace **every** occurrence of that prefix. Setting `N2S_NETGEN` only selects the launcher; it cannot repair paths inside it.

The original embedded prefix is `/media/lenovo/data2/netlist2schematic`; it is retained only in verbatim tool files/source provenance. No current environment values are captured. [environment_names.txt](environment_names.txt) lists relevant variable names without values. For the native commands, configure the project/repository paths, the project Python executable, and Python import paths for the repository, `src`, and `scripts`. Use the documented R3 deterministic configuration from the native evidence. `N2S_ROOT` is the tool installation root; `N2S_REPO`/`N2S_DEV` identify the repository checkout and need not be the same directory.

For portable dataset-loader or reference tests, set `N2S_DATA` to the restored repository's data directory; otherwise legacy loaders retain the original server default. The fixed ALIGN inputs and designer-constraint references are packaged separately under `data/raw/align_examples` and `data/raw/align_gold`. The native fixtures below do not need either dataset. Inclusion of test sources does not supply historical external data, PDKs or optional baseline tools.

The wrappers require Bash and standard Linux utilities including `timeout`, `readlink`, `mktemp`, `sed`, and `grep`. The xschem wrapper creates a private temporary HOME and `XSCHEM_TMP_DIR` for each process and checks unresolved symbols; preserve that concurrency isolation. The Netgen wrapper parses its report because process exit status alone does not establish a match. Its optional `NETGEN_SETUP` selects an external setup; the native scripts below supply the repository's level-1 setup explicitly.

## Reproduce the native checks

From the repository root, after setting the variables for your own installation (including `PYTHON` for the project interpreter), use distinct new output directories:

```bash
"$PYTHON" scripts/run_native_smoke.py --out work/native_flat_reproduced
"$PYTHON" scripts/run_hierarchy_native_smoke.py --out work/native_hierarchy_reproduced
```

These are the entry points used for [the actual native evidence](../round3b_native/README.md). The scope is explicit level-1 MOS models and basic devices, not PDK signoff or Virtuoso. The flat evidence includes actual xschem netlisting, Netgen `MATCH`, ngspice agreement and a changed-value rejection. The hierarchy evidence includes saved child cells, repeated instances, parameter specialization and ordered interfaces. Its Netgen `MATCH` uses the resolved numeric source reference; the retained raw symbolic hierarchy reports `PIN_MISMATCH`. The raw hierarchy still passes the independent ngspice comparison. Do not relabel that limitation as a passing raw-hierarchy LVS result.

For direct use of the restored wrappers, the supported interfaces are:

```bash
"$N2S_EDA_TOOLS/xschem_netlist.sh" --norc --lvs cell.sch cell.spice
"$N2S_NETGEN_LVS" source.sp cell extracted.sp cell setup.tcl work/lvs_report
"$N2S_NGSPICE" -b deck.cir
```

The input files and setup in the last block are caller-supplied; use the generated artifacts and setup associated with the native evidence when reproducing those cases. No simulation or new result is claimed by this recovery package.
