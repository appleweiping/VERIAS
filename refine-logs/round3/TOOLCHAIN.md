# Round-3 EDA toolchain on pw-server (ROUND3_DECISIONS U1)

Status 2026-10-15 01:00 (CST): **installed and validated, headless.** The self-test passes 21/21 checks in 13 s:
`bash /media/lenovo/data2/netlist2schematic/tools/eda_selftest.sh`.
Scope: U1 "private conda env with xschem 3.4.4, netgen 1.5.272, magic 8.3.465 and ngspice; open_pdks sky130a 1.0.471
subset; IHP-Open-PDK at a pinned tag (needed subset); libavoid-js". The n2s env and the round-2 checkout `dev/` were
not touched. Nothing was committed.

## 0. Quick use

```bash
source /media/lenovo/data2/netlist2schematic/tools/eda_env.sh sky130A      # or: ihp-sg13g2 ; switch later with: eda_pdk ihp-sg13g2
T=/media/lenovo/data2/netlist2schematic/tools
$T/xschem_netlist.sh        cell.sch cell.spice          # simulation-mode netlist   (exit 0 ok, 1/2 failure, 3 unresolved symbols)
$T/xschem_netlist.sh --lvs  cell.sch cell_lvs.spice      # LVS-mode netlist (.subckt/.ends + *.PININFO)
$T/netgen_lvs.sh a.spice cellA b.spice cellB "$NETGEN_SETUP" out/report   # prints MATCH | MATCH_PROPERTY_ERRORS | MISMATCH | PIN_MISMATCH | ERROR
ngspice -b deck.cir
bash $T/eda_selftest.sh [--quick]
```

The raw invocations behind the wrappers are in section 4. Section 6 lists the known issues. The most important
one: **concurrent xschem runs crash unless each run gets its own `XSCHEM_TMP_DIR`** (6.5).

## 1. What is where

| Item | Path (pw-server unless stated) | Size |
|---|---|---|
| conda env (xschem, netgen, magic, ngspice + 51 runtime deps) | `/media/lenovo/data2/netlist2schematic/envs/eda` | 265 MB (du; 241 MB apparent), 55 packages |
| sky130A subset (open_pdks 1.0.471) | `/media/lenovo/data2/netlist2schematic/pdk/sky130A` | **59 MB**, 1,727 files |
| IHP SG13G2 subset (IHP-Open-PDK v0.3.0) | `/media/lenovo/data2/netlist2schematic/pdk/ihp-sg13g2` | 5.3 MB, 415 files |
| `PDK_ROOT` (both PDKs, open_pdks layout `$PDK_ROOT/$PDK/libs.tech/...`) | `/media/lenovo/data2/netlist2schematic/pdk` | |
| libavoid-js 0.5.0-beta.5 (npm) + `smoke.mjs` | `/media/lenovo/data2/netlist2schematic/tools/libavoid` | 0.86 MB |
| environment script | `/media/lenovo/data2/netlist2schematic/tools/eda_env.sh` | |
| PATH shims (xschem, netgen, ngspice, magic, ext2spice, ext2sim only) | `/media/lenovo/data2/netlist2schematic/tools/eda_bin/` | |
| wrappers | `tools/xschem_netlist.sh`, `tools/netgen_lvs.sh` (verbatim in Appendix C) | |
| self-test + assets | `tools/eda_selftest.sh`, `tools/eda_selftest/` (3 `.sch`, 8 LVS netlists, 3 decks) | 60 KB |
| reproducible env spec + resolver | `tools/eda_explicit.txt` (Appendix A), `tools/mini_resolve.py` | |
| install logs, probe outputs, tests | `/media/lenovo/data2/netlist2schematic/r3/toolchain/` (`edatest/`, `*.log`, `*.out`, `sky130_list.txt`) | 3.9 MB |
| IHP clone (sparse, shallow) | Windows: `E:\DAC_ANCHOR\tools\IHP-Open-PDK` | 7.0 MB (2.8 MB `.git`) |

## 2. Components, versions, hashes, licences

| Component | Exact version / build | Source | Self-reported | Licence |
|---|---|---|---|---|
| xschem | `3.4.4_558_g6405ac4c`, build `20240223_100318` | litex-hub (conda.anaconda.org) | `XSCHEM V3.4.5` (git-describe 3.4.4 + 558 commits; the source had already bumped its version string) | GPL-2.0-or-later |
| netgen | `1.5.272_0_g178af5f`, build `20240223_100318` | litex-hub | `Netgen 1.5.272 compiled on Tue Mar 5 23:16:53 UTC 2024` | empty in the conda metadata; netgen is GPL-licensed upstream (opencircuitdesign.com). Confirm before redistributing; we only run it as an external process |
| magic (optional) | `8.3.465_0_g5477395`, build `20240223_100318` | litex-hub | `8.3.465`, compiled Tue Mar 19 2024 | MIT (conda metadata; Berkeley-style upstream) |
| ngspice | `ngspice 41 ha770c72_0` = `ngspice-exe 41 hb224a76_0` + `ngspice-lib 41 hb224a76_0` | conda-forge | `ngspice-41`, creation date Mon Mar 25 2024 | BSD-3-Clause |
| Tcl/Tk | `tk 8.6.13 noxft_h1df4ec4_4` | conda-forge | | TCL |
| open_pdks sky130A | `open_pdks.sky130a 1.0.471_0_g97d0844`, build `20240223_100318` (noarch); open_pdks commit `97d08448b2f8` (2024-03-08); sky130_fd_pr commit `ce7e41ed2981` (`.config/nodeinfo.json`) | litex-hub | | Apache-2.0 |
| IHP-Open-PDK | tag **v0.3.0** (GitHub release "Open-Silicon-MPW-March2026", 2026-03-11, the latest release), commit **`5cccb161f7492697cfa52eb14dc03beb00bdca9e`** | github.com/IHP-GmbH/IHP-Open-PDK | upstream `versions.txt`: xschem 3.4.6, ngspice 43, magic 8.3.589, openvaf 23.5.0 | Apache-2.0 |
| libavoid-js | `0.5.0-beta.5` | npm (server registry `registry.npmmirror.com`) | | LGPL-2.1-or-later (separate Node process, never linked) |
| Node / npm | v22.20.0 / 11.6.2 (pre-installed) | system | | |

Downloaded archives:

| Archive | Bytes | md5 | sha256 |
|---|---|---|---|
| `open_pdks.sky130a-1.0.471_0_g97d0844-20240223_100318.tar.bz2` | 1,317,557,998 | `3f9dab167b1bac3a6636f3f4311eb17e` (= channel repodata) | `37736ab56036733eaaff5f8f77a42c98caf75c82bc6b5dae59a727d24eabdd83` |
| `xschem-3.4.4_558_g6405ac4c-20240223_100318.tar.bz2` | | `e560187318ce010922d0502acfe282c5` | `981fab5073ae5d4df38a2e6a4df34dc467cce943db92ed76efaeffc94a952a21` |
| `netgen-1.5.272_0_g178af5f-20240223_100318.tar.bz2` | | `17c4ab88b0b4145093da4a547e4021f7` | `951953df3ef546d3d90b37b7f2e420af922f0d32bd3ad420008728897ffa7646` |
| `magic-8.3.465_0_g5477395-20240223_100318.tar.bz2` | | `de1108ac9a47286e4b35e0e364f0754f` | `3704f63b553604cd85c4b6ee508276489033e0103c132883335b792ccffa7089` |
| `ngspice-exe-41-hb224a76_0.conda` | | `3be6d773435a55734477bd7713560e6a` | `3c2044bb24aa0da66b22d2555945c81458090b5802dcd217d8504200e531c941` |
| all 55 conda archives | | | Appendix B |
| `libavoid-js-0.5.0-beta.5.tgz` | 290,289 | sha1 `bc6bdd561904b67feb128662b43ebf0edd701d89` (= npm `dist.shasum`) | `9582e89a42d8d3e1f4e73f2f13e781c058dca7d4ba8a073250ef8005f5c4586f`; npm integrity `sha512-jHkn6A10815TgFhZ1paUD/NDnQkg4C66qJc2Juj1NpmO/+QXnJ4UjIdKQarkXLmI/QgXhEO3RWDxMi3i+uHPwA==` |
| `libavoid.wasm` (installed) | 492,029 | | `65deb7172894049eb554cf6e02c520274ac117a1992d3d16a3f346c09ceb41e5` |
| `ihp-sg13g2-v0.3.0-subset.tgz` (my transfer tarball, Windows to server) | 1,712,821 | | `338609c6a633a362a7bd6dd6ebee6aa457cbe2c1a90b88754b2b235786b715b8` |

## 3. Installation record

### 3.1 conda env (explicit spec; the classic solver did not finish)

Channel facts (read-only `conda search --override-channels -c litex-hub ... --info`, `probe1.out`/`probe2.out`):
the latest 3.4.4 xschem build is `3.4.4_558_g6405ac4c` (deps `cairo >=1.14.12,<2`, `libgcc-ng >=11.2`, `tk >=8.6.12,<8.7`).
netgen and magic depend only on `libgcc-ng` and `tk`, plus `cairo` for magic. litex-hub's newest ngspice is `39.3_552_g902a62d2f`.
**ngspice was taken from conda-forge (41)** so that it matches I1's ngspice-41 oracle harness. Spec strings must be
exact (`netgen>=1.5.272` matches nothing because of the `_0_g...` suffix).

1. `conda create --dry-run -p .../envs/eda --override-channels -c litex-hub -c conda-forge <specs>` (conda 23.5.2,
   classic solver, no libmamba). It failed on `current_repodata.json`, then fell back to the full repodata
   (conda-forge linux-64 = 456 MB). It was killed by a 20-minute `timeout` (22:58 to 23:18, load average 80).
2. The real `conda create` with the same specs plus `tk=8.6.13 cairo=1.18.4` was still in metadata/solve after
   about 36 minutes (23:19 to 23:56, load average up to 125). I stopped it. No env had been written.
3. I computed the dependency closure with `tools/mini_resolve.py`:
   - it uses conda's own `MatchSpec`/`VersionOrder` over the cached litex-hub + conda-forge repodata;
   - channel priority is litex-hub > conda-forge; within a channel it prefers the newest version, then build number, then timestamp;
   - it backtracks when needed;
   - it skips stray `py3xx` builds of non-Python packages (`icu-78.3-py310*` was picked first; now `icu-78.3-h54a6638_2`);
   - it checks at the end that every `depends` and `constrains` of the 55 packages is satisfied (`__glibc` 2.31).

   Run time 4 min, RSS 3.3 GB. Output: `eda_explicit.txt` (Appendix A).
4. Install with no solve, using a private package cache that was deleted afterwards (the env files are hard links):

```bash
export CONDA_PKGS_DIRS=/media/lenovo/data2/netlist2schematic/r3/toolchain/pkgs
/home/lenovo/anaconda3/bin/conda create -y -p /media/lenovo/data2/netlist2schematic/envs/eda --file eda_explicit.txt
# 00:00:35 -> 00:02:20, exit 0; sha256/md5 of all archives -> r3/toolchain/eda_pkgs.{sha256,md5}; then rm -r pkgs/
```

To rebuild the env identically: `conda create -y -p <prefix> --file /media/lenovo/data2/netlist2schematic/tools/eda_explicit.txt`.
The md5 of each URL is checked by conda.

### 3.2 open_pdks sky130A subset

```bash
curl -L -C - --retry 5 -o open_pdks.sky130a-1.0.471.tar.bz2 \
  https://conda.anaconda.org/litex-hub/noarch/open_pdks.sky130a-1.0.471_0_g97d0844-20240223_100318.tar.bz2   # 87 s, 15 MB/s
md5sum/sha256sum  -> see section 2 (md5 equals the channel's)
tar -tvjf ... > sky130_list.txt                    # 12,214 entries, 9.4 GB uncompressed (38 min under load)
tar -xjf ... --wildcards <xschem|netgen|ngspice|combined, sky130_fd_pr/spice, sc_hd spice+cdl, sc_hvl spice, fd_io spice, .config, info/*>
```

The dependencies were checked by grepping every `.include`/`.lib` and every `libs.ref` reference in
`libs.tech/{xschem,ngspice,netgen}`:
- `sky130.lib.spice` and its corner files include only `libs.tech/ngspice/**` and `libs.ref/sky130_fd_pr/spice/**`;
- the sky130 `xschemrc` references `libs.ref/sky130_fd_sc_hd/spice` (`SKYWATER_STDCELLS`);
- nothing references `libs.tech/combined`.

**Kept** under `pdk/sky130A/`:
- `.config/nodeinfo.json`;
- `libs.tech/xschem/` (sky130_fd_pr, sky130_stdcells, stdcells, sky130_tests, scripts, xschemrc, LICENSE; without
  `mips_cpu/` and `xschem_verilog_import/`);
- `libs.tech/netgen/` (`sky130A_setup.tcl`, `setup.tcl` symlink);
- `libs.tech/ngspice/` (181 files incl. `spinit`);
- `libs.ref/sky130_fd_pr/spice/` (48 MB);
- `libs.ref/sky130_fd_sc_hd/spice/`;
- `.conda_info/` (index.json, about.json, git, meta.yaml);
- `PROVENANCE.txt`.

**Deleted:** the 1.3 GB archive, the partial extraction (67 MB) and everything else (gds/mag/maglef/lef/lib, klayout,
magic, openlane, qflow, irsim, xcircuit, combined, the other std-cell libraries, cdl).

### 3.3 IHP-Open-PDK (cloned on Windows; the server has no GitHub access)

```powershell
git ls-remote --tags https://github.com/IHP-GmbH/IHP-Open-PDK.git        # tags v0.1.0, v0.2.0, v0.3.0; API: latest release = v0.3.0
git -c core.longpaths=true clone --depth 1 --branch v0.3.0 --filter=blob:none --no-checkout https://github.com/IHP-GmbH/IHP-Open-PDK.git E:\DAC_ANCHOR\tools\IHP-Open-PDK
git -C E:\DAC_ANCHOR\tools\IHP-Open-PDK sparse-checkout set --cone ihp-sg13g2/libs.tech/xschem ihp-sg13g2/libs.tech/ngspice ihp-sg13g2/libs.tech/netgen ihp-sg13g2/libs.tech/verilog-a ihp-sg13g2/libs.ref/sg13g2_stdcell/spice ihp-sg13g2/libs.ref/sg13g2_stdcell/cdl
git -C E:\DAC_ANCHOR\tools\IHP-Open-PDK checkout v0.3.0                   # HEAD 5cccb161f7492697cfa52eb14dc03beb00bdca9e
# stage ihp-sg13g2/ + top-level LICENSE/README/versions.txt/CHANGELOG/AUTHORS (renamed IHP-Open-PDK.*) + PROVENANCE.txt
tar.exe -czf ihp-sg13g2-v0.3.0-subset.tgz -C <stage> ihp-sg13g2 ; scp -> server ; tar -xzf -C /media/lenovo/data2/netlist2schematic/pdk
```

- `core.autocrlf=false` (user config); 0 files with CR on the server.
- The empty submodule placeholders (`libs.tech/digital`, `libs.tech/palace`) were removed.
- The transfer tarball was deleted after extraction.
- Kept on the server: `libs.tech/xschem` (sg13g2_pr symbols, sg13g2_stdcells, sg13g2_tests, sg13g2_tests_xyce,
  simulations, xschemrc, xschem-drc, xschem-menu), `libs.tech/ngspice` (models/*.lib, `.spiceinit`),
  `libs.tech/netgen/ihp-sg13g2_setup.tcl`, `libs.tech/verilog-a` (PSP103/r3_cmc/mosvar sources, for a later OSDI build),
  and `libs.ref/sg13g2_stdcell/{spice,cdl}`.

### 3.4 libavoid-js

```bash
cd /media/lenovo/data2/netlist2schematic/tools/libavoid && npm init -y && npm install --save-exact --no-fund --no-audit libavoid-js@0.5.0-beta.5
node smoke.mjs     # -> LIBAVOID_SMOKE_OK
```

### 3.5 Environment script, shims, wrappers

- `eda_env.sh` exports the following, and defines `eda_pdk sky130A|ihp-sg13g2`, which sets `PDK`, `XSCHEM_RC` and `NETGEN_SETUP`:
  - `PATH` (shim dir only);
  - `PDK_ROOT`, `PDK`;
  - `XSCHEM_RC_SKY130A`, `XSCHEM_RC_SG13G2`, `XSCHEM_RC`, `XSCHEM_SHAREDIR`;
  - `NETGEN_SETUP_SKY130A`, `NETGEN_SETUP_SG13G2`, `NETGEN_SETUP`;
  - `NGSPICE_LIB_SKY130A`, `NGSPICE_MODELS_SG13G2`;
  - `N2S_XSCHEM` (read by `test_I7_output_fidelity.py`), `N2S_NETGEN`, `N2S_NGSPICE`, `N2S_MAGIC`, `N2S_LIBAVOID`,
    `N2S_EDA_ENV`, `N2S_EDA_TOOLS`.
- It does not activate conda.
- Only the tool shims go on `PATH`, so the env's bundled `bzip2`, `gettext`, `tput`, `tclsh` and similar binaries do not shadow system tools.

## 4. Working headless invocations (verified)

No X server is needed. Every tool ran with `env -u DISPLAY`. `xvfb-run` exists at `/usr/bin/xvfb-run` but is not needed.

### 4.1 xschem batch netlisting

```bash
d=$(mktemp -d)
env -u DISPLAY HOME=$d xschem -n -s -q -x -r \
    --preinit "set XSCHEM_TMP_DIR $d" \
    --rcfile $PDK_ROOT/$PDK/libs.tech/xschem/xschemrc \
    --tcl 'set bespice_listen_port {}' \
    -o <outdir> -N <cell>.spice <cell>.sch
# LVS mode: --tcl 'set bespice_listen_port {}; set lvs_netlist 1'
# no PDK:   replace --rcfile ... by -i (stock symbols from $XSCHEM_SHAREDIR/xschem_library/devices)
```

Flags (from `xschem --help` of this build):

| Flag | Meaning |
|---|---|
| `-n` | netlist |
| `-s` | SPICE |
| `-q` | quit |
| `-x` / `--no_x` | no X |
| `-r` | no readline (needed when stdin/stdout are redirected) |
| `-o` / `--netlist_path` | output directory (always pass it: the IHP rc sets `netlist_dir $env(PWD)/simulations`) |
| `-N` / `--netlist_filename` | output file name |
| `--rcfile` | rc file |
| `-i` | no rc |
| `--preinit` | Tcl before the rc is loaded |
| `--tcl` | Tcl after the rc is loaded |
| `-l` | log file |

The `PDK` environment variable must name the same PDK as the rc file. `xschem_netlist.sh` derives `PDK` and `PDK_ROOT` from the rc path.

sky130A, hand-written inverter (`tools/eda_selftest/inv_sky130.sch`), 0.05 to 0.09 s:

```
(sim)  XM1 out in vss vss sky130_fd_pr__nfet_01v8 L=0.15 W=1 nf=1 ad='int((nf+1)/2) * W/nf * 0.29' as='...' pd='...'
       + ps='...' nrd='0.29 / W' nrs='0.29 / W' sa=0 sb=0 sd=0 mult=1 m=1        (header is the comment **.subckt inv in out vdd vss)
(lvs)  .subckt inv in out vdd vss
       *.PININFO in:I out:O vdd:B vss:B
       XM1 out in vss vss sky130_fd_pr__nfet_01v8 L=0.15 W=1 nf=1 m=1
       XM2 out in vdd vdd sky130_fd_pr__pfet_01v8 L=0.15 W=2 nf=1 m=1
       .ends
```

sg13g2 (`inv_sg13.sch`): sim `XM1 out in vss vss sg13_lv_nmos w=1u l=0.13u ng=1 m=1`; LVS `MM1 out in vss vss sg13_lv_nmos w=1u l=0.13u ng=1 m=1`.

PDK examples netlisted in both modes with exit 0 and no missing symbol:
- sky130 `sky130_tests/{test_inv, gain_stage, n_diffamp, bandgap (69 device lines), test_nmos}.sch`;
- IHP `sg13g2_tests/{dc_logic_not, tran_logic_nand, dc_hbt_13g2}.sch`.

### 4.2 netgen batch LVS

```bash
env -u DISPLAY netgen -batch lvs "a.spice cellA" "b.spice cellB" $PDK_ROOT/sky130A/libs.tech/netgen/sky130A_setup.tcl report.txt -json
#   (IHP: $PDK_ROOT/ihp-sg13g2/libs.tech/netgen/ihp-sg13g2_setup.tcl)   -> report.txt, report.json, stdout log
```

The exit status is 0 whatever the outcome. The verdict is the "Final result" block of `report.txt`:

| Verdict | Text in the "Final result" block |
|---|---|
| MATCH | "Circuits match uniquely." |
| MATCH_PROPERTY_ERRORS | "Circuits match uniquely." followed by "Property errors were found." |
| MISMATCH | "Netlists do not match." |
| PIN_MISMATCH | "Top level cell failed pin matching." |

`report.json` holds `badnets`, `badelements` and `pins`.

| Pair (cell `inv`) | sky130A setup | sg13g2 setup |
|---|---|---|
| reference vs **equal** (instances renamed and reordered, port order changed, D/S swapped on the n-device) | **MATCH** | **MATCH** |
| reference vs **property change** (sky130: nfet W 1 to 2; IHP: pmos l 0.13u to 0.26u; tolerance 1%) | **MATCH_PROPERTY_ERRORS** | **MATCH_PROPERTY_ERRORS** ("L circuit1: 1.3e-07 circuit2: 2.6e-07 (delta=66.7%, cutoff=1%)") |
| reference vs **topology change** (sky130: pfet gate on out; IHP: nmos source on vdd) | **MISMATCH** | **PIN_MISMATCH** |
| **L1**: xschem LVS-mode netlist of the `.sch` vs hand-written source netlist | **MATCH** | **MATCH** |
| L1 vs property mutant / vs topology mutant | MATCH_PROPERTY_ERRORS / MISMATCH | MATCH_PROPERTY_ERRORS / PIN_MISMATCH |

Device-card conventions that the setups accept:
- sky130: `X<name> d g s b sky130_fd_pr__nfet_01v8 L= W= nf= m=` (subcircuit calls, as xschem emits in both modes);
- IHP: `M<name> d g s b sg13_lv_nmos w= l= ng= m=` (M cards, as xschem's IHP LVS mode emits).

### 4.3 ngspice

`ngspice -b deck.cir`. Results:

| Deck | Result |
|---|---|
| RC divider (built-in devices only) | `v(out) = 5.000000e-01`, `i(v1) = -5.0e-04`, `f3db = 3.175491e+08` Hz (theory 318.3 MHz) |
| sky130A inverter with `.lib "<abs>/sky130A/libs.tech/ngspice/sky130.lib.spice" tt` (`sky130_fd_pr__nfet_01v8` / `pfet_01v8`) | VTC 1.800, 1.800, 1.798, **0.4989** (Vin 0.9 V), 3.1e-3, 2.6e-5, 2.1e-7 V. 10.8 s wall, mostly model loading. Identical with and without the PDK `spinit` as `.spiceinit` |
| IHP `npn13G2` with `.lib cornerHBT.lib hbt_typ` (run inside `libs.tech/ngspice/models`), Vbe 0.85 V, Vce 1.5 V | Ic 0.617 mA, Ib 0.788 µA; VBIC, no OSDI needed |

### 4.4 magic (optional)

`magic --version` prints 8.3.465. Batch use: `magic -dnull -noconsole -nowrapper < script.tcl` runs ("Using NULL graphics device").

### 4.5 libavoid-js

`tools/libavoid/smoke.mjs` routes two 40×40 nodes at (100,100) and (400,250) with one orthogonal edge between
centre pins:
- without an obstacle: `[[100,100],[100,250],[400,250]]`;
- with a 120×300 blocker in between: `[[100,100],[100,15],[400,15],[400,250]]` (orthogonal, does not cross the blocker).

API facts for this build:
- `import {AvoidLib} from "libavoid-js"; await AvoidLib.load(<abs path>/dist/libavoid.wasm); const Avoid = AvoidLib.getInstance()`;
- the router flags are embind enums: `new Avoid.Router(Avoid.RouterFlag.OrthogonalRouting.value)`. `Avoid.OrthogonalRouting` is undefined;
- `ShapeConnectionPin(shape, classId, xOffset, yOffset, proportional, insideOffset, visDirs=15)`;
- `ConnEnd(shape, classId)`, `processTransaction()`, `displayRoute()`;
- the package `exports` block `require.resolve('libavoid-js/package.json')`, so the wasm is located with `import.meta.resolve('libavoid-js')`.

## 5. Validation summary (`tools/eda_selftest.sh`, 2026-10-15)

| Check | Result |
|---|---|
| (a) xschem: stock devices without rc; sky130A sim + LVS; sg13g2 LVS; PDK examples (sky130 bandgap, IHP dc_logic_not); unresolved symbols detected (exit 3); 16-way parallel, identical netlists | 8/8 PASS |
| (b) netgen: 3 pairs × 2 PDK setups + L1 × 2 | 8/8 PASS |
| (c) ngspice: RC, sky130A inverter with PDK models, IHP HBT | 3/3 PASS |
| (d) magic `--version` | PASS |
| (e) libavoid-js 2-node routing | PASS |

## 6. Known issues and caveats

1. **The classic conda solver is unusable on this host.** conda 23.5.2 has no libmamba, conda-forge's repodata is
   456 + 191 MB, and the load average was 80 to 125. Because of this, the env comes from an explicit spec (3.1).
   - The closure was computed by `mini_resolve.py`, not by conda's SAT solver. It was verified for every `depends`
     and `constrains`.
   - The runtime libraries are the newest on conda-forge as of 2026-10-14: libgcc/libstdcxx 16.2, glib 2.90, icu 78.3, cairo 1.18.4 build 3.
   - Use `eda_explicit.txt` to recreate the env. Do not use `conda install` into this env.
2. **ngspice is 41 from conda-forge, not litex-hub's 39.3.** It matches I1's ngspice-41 harness.
3. **open_pdks.sky130a cannot be installed into the env.** The 1.0.471 package carries
   `constrains: magic >=8.3.464_0_gcb73ebf,<8.3.465.0a0`, which conflicts with the approved magic 8.3.465.
   - This is one reason it is a file subset under `pdk/`.
   - The subset has no layout or tech views (`libs.tech/magic`, gds, mag, lef). So magic extraction and an L2
     "layout-extracted" netgen flow are **not** possible with it; only schematic-level LVS is.
   - The litex-hub builds date from 2024-02/03 (I8 drift risk).
4. **xschem version string.** The pinned package is "3.4.4" (`3.4.4_558_g6405ac4c`) but the binary prints `XSCHEM V3.4.5`.
   Record both. IHP v0.3.0 targets xschem 3.4.6, ngspice 43 and magic 8.3.589. All IHP examples tested here netlist
   correctly, but the G2 rate on real cells is the real check.
5. **Concurrent xschem runs crash (critical for batch jobs).** xschem 3.4.4_558 creates `/tmp/xschem_undo_*` and
   `/tmp/xschem_emergencysave_*` with names that collide when runs start together.
   - In a 24-way run with defaults, **5/24** netlists were written. Logs show
     `create_tmpdir(): failed to create /tmp/xschem_undo_..., aborting` and `FATAL: signal 11` (segfault), or a run
     that ends without a netlist.
   - **Fix:** a private `XSCHEM_TMP_DIR` per run (`--preinit "set XSCHEM_TMP_DIR $d"`, or the same via `--tcl`).
     Result: 24/24 and 24/24 identical netlists in two variants, and 12+12 mixed-PDK runs through the wrapper.
   - Disabling the bespice port alone did not help (5/16).
6. **xschem exits 0 when a symbol cannot be resolved.** It writes `*  M1 -  nfet_01v8  IS MISSING !!!!` in place of
   the device line.
   - The PDK rc files read `$env(PDK)`. If `PDK` names another PDK than the rc file, every PDK device is "missing"
     and the exit code is still 0. This happened in my first mixed-PDK parallel test.
   - `xschem_netlist.sh` derives `PDK`/`PDK_ROOT` from the rc path and returns **exit 3** when any "IS MISSING" line is present.
7. **sky130 `xschemrc` library path.** It contains `${XSCHEM_SHAREDIR}/xschem_library` (not `.../devices`),
   `$env(PWD)`, `$USER_CONF_DIR/xschem_library` and `$PDK_ROOT/$PDK/libs.tech/xschem`.
   - Generated `.sch` files that use stock symbols under the sky130 rc must reference them as `devices/<sym>.sym`
     (relevant to the I7 writer). The IHP rc also puts `devices/` on the path.
   - Because of `$env(PWD)`, run xschem from a neutral working directory (the wrapper uses absolute paths).
8. **The sky130 `xschemrc` opens a TCP listener** (bespice, port 2022) on every start. Disable it with
   `--tcl 'set bespice_listen_port {}'` (the wrapper does).
9. **Top-level `.subckt` and device formats.**
   - A real top-level `.subckt <cell> <ports>` / `.ends` with `*.PININFO` appears **only in LVS mode** (`set lvs_netlist 1`).
     `top_subckt`/`top_is_subckt` have no effect in this build.
   - Simulation mode writes the header as a comment, `**.subckt <cell> <ports>`, plus `*.ipin/*.opin/*.iopin`.
   - LVS mode also switches symbols to `lvs_format`:
     - sky130 drops the template-default expression parameters (`ad as pd ps nrd nrs sa sb sd mult`);
     - IHP changes the instance prefix from `X` (spiceprefix) to `M` (`name=M1` becomes `MM1`).
   - The I7 `NameMap` and `reverify` must therefore strip `X`/`M` prefixes and either compare in LVS mode or ignore
     the sim-mode template parameters.
10. **xschem writes `~/.xschem/`** (a template `xschemrc` and a `recent_files` list rewritten on every run). On this
    shared account it was created by my first run and removed after testing. The wrapper sets `HOME` to its private
    temp dir. Raw invocations will recreate `~/.xschem`.
11. **netgen.**
    - The exit code does not encode the verdict; parse the report.
    - A topology change on a device tied to a port can be reported as "Top level cell failed pin matching" rather
      than "Netlists do not match". Count PIN_MISMATCH as a mismatch.
    - The IHP setup prints benign noise for M-card devices (`No such pin 1 in model sg13_lv_pmos`,
      `Unable to permute model sg13_lv_pmos pins 1, 3`, `No property z1 found ...`). D/S permutation still works,
      as the equal case with swapped D/S shows.
    - The sky130 setup prints `Warning: netgen command 'format' use fully-qualified name`.
    - Property tolerances (1%) come from the setup files.
12. **IHP simulation of MOSFETs, rsil/rppd/rhigh resistors and varactors needs OSDI binaries.** These are PSP103,
    r3_cmc and mosvar; `.spiceinit` loads `$PDK_ROOT/$PDK/libs.tech/ngspice/osdi/*.osdi`.
    - v0.3.0 does not ship them, and building them needs `openvaf`, which is not installed. The Verilog-A sources are kept.
    - HBTs (VBIC), diodes and caps simulate. xschem netlisting and netgen LVS are unaffected.
    - Getting openvaf onto the server would be a new download (needs approval).
13. **ngspice does not expand environment variables in `.lib`/`.include`.** Write absolute paths, or use `sourcepath`
    as in IHP's `.spiceinit`. Each sky130 simulation spends about 10 s loading models.
14. **Shared caches.**
    - My conda runs wrote about 760 MB of conda-forge repodata caches into the shared
      `/media/lenovo/data2/anaconda3/pkgs/cache` (`62c98390`, `18414ddb`, `09cdf8bf`, `497deca9`). I deleted them.
      The pre-existing cache files from earlier probes were left alone.
    - The npm cache in `~/.npm` holds the 290 KB tarball.

## 7. Disk footprint (data2 is shared)

**New:**

| Path | Size |
|---|---|
| `envs/eda` | 265 MB |
| `pdk/sky130A` | 59 MB |
| `pdk/ihp-sg13g2` | 5.3 MB |
| `tools/libavoid` | 0.9 MB |
| `tools/eda_*` and wrappers | about 0.1 MB |
| `r3/toolchain` | 3.9 MB |
| **Total** | **about 334 MB** |

**Deleted:**

| Item | Size |
|---|---|
| sky130 archive | 1.32 GB |
| partial extraction | 67 MB |
| private conda package cache | 342 MB |
| conda-forge repodata caches written by this task | 760 MB |
| npm-pack temp | |
| IHP transfer tarball | |

data2 free space is unchanged at 278 GB. Locally on Windows: `E:\DAC_ANCHOR\tools\IHP-Open-PDK` (7.0 MB).

## 8. Files for reproduction (`/media/lenovo/data2/netlist2schematic/r3/toolchain/`)

| File | Contents |
|---|---|
| `probe0.sh` | server state |
| `probe1.out`, `probe2.out` | channel search results |
| `conda_dry.out`, `conda_create.log` | the solver attempts |
| `mini_resolve.{py,out,err}`, `eda_explicit.txt` | explicit-spec resolution |
| `conda_explicit.{sh,log}`, `eda_pkgs.{sha256,md5}` | explicit install and archive hashes |
| `dl_sky130.{sh,log}`, `sky130_list.txt`, `x_sky130.{sh,log}`, `place_sky.sh` | sky130 download, listing, extraction, placement |
| `ihp_x.sh` | IHP extraction |
| `npm_avoid.sh`, `npm_hash.sh` | libavoid install and tarball hash |
| `edatest/` | all test scripts (`t_*.sh`) and outputs (`out/`), incl. the parallel-crash evidence (`out/ctl_*.log`, `out/par*.log`) |
| `cleanup*.sh` | the deletions |

## Appendix A. `tools/eda_explicit.txt`

```
# generated by mini_resolve.py 2026-10-14T23:59:29
# roots: litex-hub::xschem=3.4.4_558_g6405ac4c litex-hub::netgen=1.5.272_0_g178af5f litex-hub::magic=8.3.465_0_g5477395 conda-forge::ngspice=41 tk=8.6.13 cairo=1.18.4
@EXPLICIT
https://conda.anaconda.org/conda-forge/linux-64/libgomp-16.2.0-he0feb66_7.conda#d904c7ddd95e026254b4b80808ee9e12
https://conda.anaconda.org/conda-forge/linux-64/_openmp_mutex-4.5-20_gnu.conda#a9f577daf3de00bca7c3c76c0ecbd1de
https://conda.anaconda.org/conda-forge/linux-64/libgcc-16.2.0-ha9f2e26_7.conda#735629b400b70eeab21a2ba8f5b1c2ce
https://conda.anaconda.org/conda-forge/linux-64/bzip2-1.0.8-hda65f42_10.conda#e675fabcf81499adc7edf58124fb1e01
https://conda.anaconda.org/conda-forge/linux-64/libexpat-2.8.5-hd2095e1_0.conda#72cfd2b95b0540247220b42f58a148d7
https://conda.anaconda.org/conda-forge/linux-64/libzlib-1.3.2-h25fd6f3_3.conda#0de0122d9570a8ab637c6b73db268389
https://conda.anaconda.org/conda-forge/linux-64/libpng-1.6.59-h922cc85_0.conda#8c9caf742a485ac688ffa88bbadbf0be
https://conda.anaconda.org/conda-forge/linux-64/libfreetype6-2.14.3-h5e6c136_2.conda#b72a266a9317036fd0464cb98b027cd0
https://conda.anaconda.org/conda-forge/linux-64/libfreetype-2.14.3-ha770c72_2.conda#f8054e759d0ddddaf34a5c8fedc900a1
https://conda.anaconda.org/conda-forge/linux-64/libuuid-2.42.4-hcfc3c73_0.conda#54a948337e66706380ff24d6b5fde63f
https://conda.anaconda.org/conda-forge/linux-64/fontconfig-2.18.3-h4db4eae_1.conda#922776b528a470ab5afa81fd42abfa1d
https://conda.anaconda.org/conda-forge/noarch/font-ttf-ubuntu-0.83-h77eed37_3.conda#49023d73832ef61042f6a237cb2687e7
https://conda.anaconda.org/conda-forge/noarch/font-ttf-inconsolata-3.000-h77eed37_0.tar.bz2#34893075a5c9e55cdafac56607368fc6
https://conda.anaconda.org/conda-forge/noarch/font-ttf-dejavu-sans-mono-2.37-hab24e00_0.tar.bz2#0c96522c6bdaed4b1566d11387caaf45
https://conda.anaconda.org/conda-forge/noarch/font-ttf-source-code-pro-2.038-h77eed37_0.tar.bz2#4d59c254e01d9cde7957100457e2d5fb
https://conda.anaconda.org/conda-forge/noarch/fonts-conda-forge-1-hc364b38_1.conda#a7970cd949a077b7cb9696379d338681
https://conda.anaconda.org/conda-forge/noarch/fonts-conda-ecosystem-1-0.tar.bz2#fee5683a3f04bd15cbd8318b096a27ab
https://conda.anaconda.org/conda-forge/linux-64/libstdcxx-16.2.0-h934c35e_7.conda#9b6707e0caca917fa6ea9ee473f37a5d
https://conda.anaconda.org/conda-forge/linux-64/icu-78.3-h54a6638_2.conda#4ef4b977bb216a3001a3334696a80850
https://conda.anaconda.org/conda-forge/linux-64/libiconv-1.18-h0cb94f2_3.conda#f92233bf33e24a25668bb2119e2c51f9
https://conda.anaconda.org/conda-forge/linux-64/pcre2-10.47-h8b3dc9c_1.conda#06f6113cf1ff4a54b65f87ead132a5f1
https://conda.anaconda.org/conda-forge/linux-64/libffi-3.7.0-h81df57d_1.conda#6525a0b06aa4fd390795f0740636a9dd
https://conda.anaconda.org/conda-forge/linux-64/libglib-2.90.0-h569388d_0.conda#c85e9539551f1fd21104e518d940c244
https://conda.anaconda.org/conda-forge/linux-64/pthread-stubs-0.4-h7cc23a3_1004.conda#bb66b610707b811e3c65181a6431e7a8
https://conda.anaconda.org/conda-forge/linux-64/xorg-libxau-1.0.12-h7cc23a3_2.conda#da33efee1a93603d92e06d4a2b68def6
https://conda.anaconda.org/conda-forge/linux-64/xorg-libxdmcp-1.1.5-h7cc23a3_2.conda#eabfc45786244de252090cf8d55128a8
https://conda.anaconda.org/conda-forge/linux-64/libxcb-1.17.0-hb83e432_2.conda#61f0ffba9161cbb3a77722869b21e4bb
https://conda.anaconda.org/conda-forge/linux-64/pixman-0.46.4-h54a6638_3.conda#0ee5bb30034b081a1386c1e2c98ab0a7
https://conda.anaconda.org/conda-forge/linux-64/xorg-libice-1.1.2-h280c20c_0.conda#85c9442aec283b4e464fa9ecc484a2f3
https://conda.anaconda.org/conda-forge/linux-64/xorg-libsm-1.2.6-h0d788c3_1.conda#aa7459ed9ad086ba11dda843d764b33d
https://conda.anaconda.org/conda-forge/linux-64/xorg-libx11-1.8.13-he1eb515_1.conda#8c282bbe4808a3cc80a5c98e9aec1cfc
https://conda.anaconda.org/conda-forge/linux-64/xorg-libxext-1.3.7-h7cc23a3_1.conda#e5b6b28536b81b3f4cb20db4668a4642
https://conda.anaconda.org/conda-forge/linux-64/xorg-libxrender-0.9.12-hb03c661_1.conda#e470d224a7a5be1b1d021bded7abb536
https://conda.anaconda.org/conda-forge/linux-64/cairo-1.18.4-h3c89d7e_3.conda#7b870cffbaa8430290e567a0facd8dca
https://conda.anaconda.org/conda-forge/linux-64/gettext-tools-0.25.1-h0e23cf9_2.conda#34cbda88de5f6fb5b1b967510b9c1df3
https://conda.anaconda.org/conda-forge/linux-64/libasprintf-0.25.1-h0e23cf9_2.conda#708966b4a89392fe7b7d348f41501ffc
https://conda.anaconda.org/conda-forge/linux-64/libasprintf-devel-0.25.1-h0e23cf9_2.conda#c0dd9a89527063ff9b238987c428eb2d
https://conda.anaconda.org/conda-forge/linux-64/libgettextpo-0.25.1-h0e23cf9_2.conda#de2346aa9d78288e6924b01a2db091c1
https://conda.anaconda.org/conda-forge/linux-64/libgettextpo-devel-0.25.1-h0e23cf9_2.conda#e98641c8a9e77ee9825c3064d96df89d
https://conda.anaconda.org/conda-forge/linux-64/gettext-0.25.1-h0e23cf9_2.conda#9b6567ae3ec9c82e453d1a1c289746c9
https://conda.anaconda.org/conda-forge/linux-64/libgcc-ng-16.2.0-h69a702a_7.conda#2005515ac9340f816fb2ac7e83afe553
https://conda.anaconda.org/conda-forge/linux-64/libstdcxx-ng-16.2.0-hdf11a46_7.conda#25a23bde5e26d548374f3e02b4669670
https://conda.anaconda.org/conda-forge/linux-64/tk-8.6.13-noxft_h1df4ec4_4.conda#676a2f9b1c4fcf57b70aa5c65f6c60d0
https://conda.anaconda.org/litex-hub/linux-64/magic-8.3.465_0_g5477395-20240223_100318.tar.bz2#de1108ac9a47286e4b35e0e364f0754f
https://conda.anaconda.org/conda-forge/linux-64/ncurses-6.6-hdb14827_1.conda#ee6c0cd80a60961a1f48aa3e0b91f986
https://conda.anaconda.org/litex-hub/linux-64/netgen-1.5.272_0_g178af5f-20240223_100318.tar.bz2#17c4ab88b0b4145093da4a547e4021f7
https://conda.anaconda.org/conda-forge/linux-64/readline-8.3-hd6e31c0_1.conda#69c01c781e7c8190bbdaf79e3848c5ca
https://conda.anaconda.org/conda-forge/linux-64/xorg-libxt-1.3.1-h7cc23a3_1.conda#2121765de9c261e2a95ab9fc6efabefb
https://conda.anaconda.org/conda-forge/linux-64/xorg-libxmu-1.3.1-hb03c661_0.conda#c68a1319c4e98c0504614f0abc6e8274
https://conda.anaconda.org/conda-forge/linux-64/xorg-libxpm-3.5.19-hb03c661_0.conda#53e0ca6ba7254ca3a5e3048c84f63655
https://conda.anaconda.org/conda-forge/linux-64/xorg-libxaw-1.0.16-hb9d3cd8_0.conda#7c0a9bf62d573409d12ad14b362a96e5
https://conda.anaconda.org/conda-forge/linux-64/ngspice-exe-41-hb224a76_0.conda#3be6d773435a55734477bd7713560e6a
https://conda.anaconda.org/conda-forge/linux-64/ngspice-lib-41-hb224a76_0.conda#f750dd7392ce47fa78ad419213dd4c32
https://conda.anaconda.org/conda-forge/linux-64/ngspice-41-ha770c72_0.conda#aeaab5cf0aa0a20565e2ba8829352c69
https://conda.anaconda.org/litex-hub/linux-64/xschem-3.4.4_558_g6405ac4c-20240223_100318.tar.bz2#e560187318ce010922d0502acfe282c5
```

## Appendix B. The 55 conda packages (licence from repodata; sha256 of the downloaded archive)

| # | package | version | build | channel | license (repodata) | md5 | sha256 of downloaded archive |
|---|---|---|---|---|---|---|---|
| 1 | libgomp | 16.2.0 | he0feb66_7 | conda-forge | GPL-3.0-only WITH GCC-exception-3.1 | `d904c7ddd95e026254b4b80808ee9e12` | `92a0bb350c7be6a4eedcb4e111c60aefd176018e6b1c009a6e025dbe9bbcd758` |
| 2 | _openmp_mutex | 4.5 | 20_gnu | conda-forge | BSD-3-Clause | `a9f577daf3de00bca7c3c76c0ecbd1de` | `1dd3fffd892081df9726d7eb7e0dea6198962ba775bd88842135a4ddb4deb3c9` |
| 3 | libgcc | 16.2.0 | ha9f2e26_7 | conda-forge | GPL-3.0-only WITH GCC-exception-3.1 | `735629b400b70eeab21a2ba8f5b1c2ce` | `e031634c3a928f9594eba868bc46ef5230d6571a364a0c63215b06c4563bfcea` |
| 4 | bzip2 | 1.0.8 | hda65f42_10 | conda-forge | bzip2-1.0.6 | `e675fabcf81499adc7edf58124fb1e01` | `1a0d382c515ebf55f8ee1f38c8b81bc95af5c2acc42ad53b66bc5df932032f96` |
| 5 | libexpat | 2.8.5 | hd2095e1_0 | conda-forge | MIT | `72cfd2b95b0540247220b42f58a148d7` | `6de73033a7c5f712c9c5a54124e4581e025691029835e5bceaf10a333a7e7bc0` |
| 6 | libzlib | 1.3.2 | h25fd6f3_3 | conda-forge | Zlib | `0de0122d9570a8ab637c6b73db268389` | `eb8a0db0aa570124f7d2a93d7c7f596e3390df5e047818d873baad32985fc736` |
| 7 | libpng | 1.6.59 | h922cc85_0 | conda-forge | zlib-acknowledgement | `8c9caf742a485ac688ffa88bbadbf0be` | `c7381be8ef713501f6cd2f5ad473e401f2edeaec3c46788296b8dbf0de165e15` |
| 8 | libfreetype6 | 2.14.3 | h5e6c136_2 | conda-forge | GPL-2.0-only OR FTL | `b72a266a9317036fd0464cb98b027cd0` | `ec607dd5445dd17ff6bf8b7fe6832e5504c226dd91d3aaea7ba83569808b0ce4` |
| 9 | libfreetype | 2.14.3 | ha770c72_2 | conda-forge | GPL-2.0-only OR FTL | `f8054e759d0ddddaf34a5c8fedc900a1` | `fb12ecb46c30d18d928c0e8fc346ab13b5f6fc8a9cacae4f2f4bb188782586f5` |
| 10 | libuuid | 2.42.4 | hcfc3c73_0 | conda-forge | BSD-3-Clause | `54a948337e66706380ff24d6b5fde63f` | `f34b8d1de9a2bf62476d8608057d9b8a918d97444236dc53a47128f2fae79041` |
| 11 | fontconfig | 2.18.3 | h4db4eae_1 | conda-forge | MIT | `922776b528a470ab5afa81fd42abfa1d` | `5a3eb10b18a97223ab06b3a7f0d7f56658db2f2800e2f2af95836fe3bf55ba63` |
| 12 | font-ttf-ubuntu | 0.83 | h77eed37_3 | conda-forge | LicenseRef-Ubuntu-Font-Licence-Version-1.0 | `49023d73832ef61042f6a237cb2687e7` | `2821ec1dc454bd8b9a31d0ed22a7ce22422c0aef163c59f49dfdf915d0f0ca14` |
| 13 | font-ttf-inconsolata | 3.000 | h77eed37_0 | conda-forge | OFL-1.1 | `34893075a5c9e55cdafac56607368fc6` | `c52a29fdac682c20d252facc50f01e7c2e7ceac52aa9817aaf0bb83f7559ec5c` |
| 14 | font-ttf-dejavu-sans-mono | 2.37 | hab24e00_0 | conda-forge | BSD-3-Clause | `0c96522c6bdaed4b1566d11387caaf45` | `58d7f40d2940dd0a8aa28651239adbf5613254df0f75789919c4e6762054403b` |
| 15 | font-ttf-source-code-pro | 2.038 | h77eed37_0 | conda-forge | OFL-1.1 | `4d59c254e01d9cde7957100457e2d5fb` | `00925c8c055a2275614b4d983e1df637245e19058d79fc7dd1a93b8d9fb4b139` |
| 16 | fonts-conda-forge | 1 | hc364b38_1 | conda-forge | BSD-3-Clause | `a7970cd949a077b7cb9696379d338681` | `54eea8469786bc2291cc40bca5f46438d3e062a399e8f53f013b6a9f50e98333` |
| 17 | fonts-conda-ecosystem | 1 | 0 | conda-forge | BSD-3-Clause | `fee5683a3f04bd15cbd8318b096a27ab` | `a997f2f1921bb9c9d76e6fa2f6b408b7fa549edd349a77639c9fe7a23ea93e61` |
| 18 | libstdcxx | 16.2.0 | h934c35e_7 | conda-forge | GPL-3.0-only WITH GCC-exception-3.1 | `9b6707e0caca917fa6ea9ee473f37a5d` | `fa7018298629fc429971fffd6ecba3d27a7b02e4e890d6a93ea01ffebe8cb745` |
| 19 | icu | 78.3 | h54a6638_2 | conda-forge | MIT | `4ef4b977bb216a3001a3334696a80850` | `d7c260b7e1cf22ce04d6ba8a86eabf4e6c50bc96a5c27fe2ecb32298af3e88eb` |
| 20 | libiconv | 1.18 | h0cb94f2_3 | conda-forge | LGPL-2.1-only | `f92233bf33e24a25668bb2119e2c51f9` | `f943117edb9cd4d9c61cc972eee5a34291dc55ea7a6e9e38da104995841cbcb6` |
| 21 | pcre2 | 10.47 | h8b3dc9c_1 | conda-forge | BSD-3-Clause | `06f6113cf1ff4a54b65f87ead132a5f1` | `9ebb10a4eb3be51ae67d85c679f5a7a50cb040ed25c783e6331a225ea09991d4` |
| 22 | libffi | 3.7.0 | h81df57d_1 | conda-forge | MIT | `6525a0b06aa4fd390795f0740636a9dd` | `c8c7583ef063bc3c430f1d48298e5ad24f796a35c22ed5b14183325825a61106` |
| 23 | libglib | 2.90.0 | h569388d_0 | conda-forge | LGPL-2.1-or-later | `c85e9539551f1fd21104e518d940c244` | `9e688e046550415c030c3d08ed9a3fd13a51d7bc56295283b858b6c3070bb9f8` |
| 24 | pthread-stubs | 0.4 | h7cc23a3_1004 | conda-forge | MIT | `bb66b610707b811e3c65181a6431e7a8` | `4a44fd00ea73b79ca2c89b0727b9ccf61c506ead71e67a9abfa4c590042b5a4a` |
| 25 | xorg-libxau | 1.0.12 | h7cc23a3_2 | conda-forge | MIT | `da33efee1a93603d92e06d4a2b68def6` | `3ec065b94554dc48a4ca582a960a5484bc166b26e83ce0954653e08d17e8bd53` |
| 26 | xorg-libxdmcp | 1.1.5 | h7cc23a3_2 | conda-forge | MIT | `eabfc45786244de252090cf8d55128a8` | `8a095df9bc1d2e50f2504ce8858a047ae29ea634aad6cc0b43298c63361da6d9` |
| 27 | libxcb | 1.17.0 | hb83e432_2 | conda-forge | MIT | `61f0ffba9161cbb3a77722869b21e4bb` | `7b49e6fd2a584b7f072943e6adf4149677af5121246975278804782d37752837` |
| 28 | pixman | 0.46.4 | h54a6638_3 | conda-forge | MIT | `0ee5bb30034b081a1386c1e2c98ab0a7` | `829d8288764282de5a9f7b9169acb75cc7dc0b6c3fe2535cfe87dea3436bbc5d` |
| 29 | xorg-libice | 1.1.2 | h280c20c_0 | conda-forge | MIT | `85c9442aec283b4e464fa9ecc484a2f3` | `49b532d1df875c6749d9078b56a76f3f5db49a5abe0ca620b593ed474ef0ebf1` |
| 30 | xorg-libsm | 1.2.6 | h0d788c3_1 | conda-forge | MIT | `aa7459ed9ad086ba11dda843d764b33d` | `ef907caee0665cf3b0f775602cc50e388e3bade8ce22ecade0873ff26604b2fd` |
| 31 | xorg-libx11 | 1.8.13 | he1eb515_1 | conda-forge | MIT | `8c282bbe4808a3cc80a5c98e9aec1cfc` | `68053eebfa9f0d91666786c8fb5839d989aa9b869add92cb8815228bb2d7302c` |
| 32 | xorg-libxext | 1.3.7 | h7cc23a3_1 | conda-forge | MIT | `e5b6b28536b81b3f4cb20db4668a4642` | `aa9bbe8b278aacc194e280ff5037f9f9a1f2c5b33ed97de8e7f01cfbe90dda43` |
| 33 | xorg-libxrender | 0.9.12 | hb03c661_1 | conda-forge | MIT | `e470d224a7a5be1b1d021bded7abb536` | `6901f91d398811e4ec89d7e20a69abac02a7bfebfaf073338b7ea3d1a99685b7` |
| 34 | cairo | 1.18.4 | h3c89d7e_3 | conda-forge | LGPL-2.1-only or MPL-1.1 | `7b870cffbaa8430290e567a0facd8dca` | `6b551d9346997bc4c6fadf96b7b92442b8f3244011cc462e4ee77afc714d52c5` |
| 35 | gettext-tools | 0.25.1 | h0e23cf9_2 | conda-forge | GPL-3.0-or-later | `34cbda88de5f6fb5b1b967510b9c1df3` | `c9e1c26e0d5f0cdcf11f2a02f87b4f833ae0b57a0ea7827d09b67ef1fbc5776e` |
| 36 | libasprintf | 0.25.1 | h0e23cf9_2 | conda-forge | LGPL-2.1-or-later | `708966b4a89392fe7b7d348f41501ffc` | `cd1acde49a1915b7a62a9678bdf42557f083d63f08d4ccc5cd9834553be96eb1` |
| 37 | libasprintf-devel | 0.25.1 | h0e23cf9_2 | conda-forge | LGPL-2.1-or-later | `c0dd9a89527063ff9b238987c428eb2d` | `bb39b2e6c77cd794089161eb41a89f9af5e7b200fa4ffa6eea7bb48203959736` |
| 38 | libgettextpo | 0.25.1 | h0e23cf9_2 | conda-forge | GPL-3.0-or-later | `de2346aa9d78288e6924b01a2db091c1` | `58bbdb3ee8ab85fff94435bcf4a335fd5e7b61d4d84f15d9afc8b4207d522ea3` |
| 39 | libgettextpo-devel | 0.25.1 | h0e23cf9_2 | conda-forge | GPL-3.0-or-later | `e98641c8a9e77ee9825c3064d96df89d` | `33f62b42aae11d94fda9bc1c65e8d272488ddf58e997766736e71e5973a4700e` |
| 40 | gettext | 0.25.1 | h0e23cf9_2 | conda-forge | LGPL-2.1-or-later AND GPL-3.0-or-later | `9b6567ae3ec9c82e453d1a1c289746c9` | `d1e6ef6759c207e3d7c65162033c803a5ae48cf6c8b9929c6d7e504d5cd2123f` |
| 41 | libgcc-ng | 16.2.0 | h69a702a_7 | conda-forge | GPL-3.0-only WITH GCC-exception-3.1 | `2005515ac9340f816fb2ac7e83afe553` | `03b54d7008de080a17cc2174b0e4acd6d06e1c981b2eb19846f46d8f59966034` |
| 42 | libstdcxx-ng | 16.2.0 | hdf11a46_7 | conda-forge | GPL-3.0-only WITH GCC-exception-3.1 | `25a23bde5e26d548374f3e02b4669670` | `337f481db36cc357884f05f404ccd1b3a7e0fc1ee48ec5c884e4281d213bc863` |
| 43 | tk | 8.6.13 | noxft_h1df4ec4_4 | conda-forge | TCL | `676a2f9b1c4fcf57b70aa5c65f6c60d0` | `a1a241d172c1ccab067ba245206dd048bc3c2d1b84504b53c9468e99adfc16a1` |
| 44 | magic | 8.3.465_0_g5477395 | 20240223_100318 | litex-hub | MIT | `de1108ac9a47286e4b35e0e364f0754f` | `3704f63b553604cd85c4b6ee508276489033e0103c132883335b792ccffa7089` |
| 45 | ncurses | 6.6 | hdb14827_1 | conda-forge | X11 AND BSD-3-Clause | `ee6c0cd80a60961a1f48aa3e0b91f986` | `5d46557214ed184381dafe835b7c94a474a1c3b307a08a250b1ea4779b44ffb3` |
| 46 | netgen | 1.5.272_0_g178af5f | 20240223_100318 | litex-hub | (empty) | `17c4ab88b0b4145093da4a547e4021f7` | `951953df3ef546d3d90b37b7f2e420af922f0d32bd3ad420008728897ffa7646` |
| 47 | readline | 8.3 | hd6e31c0_1 | conda-forge | GPL-3.0-only | `69c01c781e7c8190bbdaf79e3848c5ca` | `01b3fe073a66e321970d09e04b388708f8cbdca5cdfbfcb7c9eeb470ad10383d` |
| 48 | xorg-libxt | 1.3.1 | h7cc23a3_1 | conda-forge | MIT | `2121765de9c261e2a95ab9fc6efabefb` | `dff31677674be86f98ee929a796edf2cf7c78bf38610b122a63af9af752d5bf7` |
| 49 | xorg-libxmu | 1.3.1 | hb03c661_0 | conda-forge | MIT | `c68a1319c4e98c0504614f0abc6e8274` | `2feca3d789b6ad46bd40f71c135cc2f05cb17648a523ffa5f773a0add5bc21fe` |
| 50 | xorg-libxpm | 3.5.19 | hb03c661_0 | conda-forge | MIT | `53e0ca6ba7254ca3a5e3048c84f63655` | `35ab3940a4722b09270cbdb24db9fe1115989a1813911691504aa6c3cadd0a96` |
| 51 | xorg-libxaw | 1.0.16 | hb9d3cd8_0 | conda-forge | MIT | `7c0a9bf62d573409d12ad14b362a96e5` | `105ff923b60286188978d7b3aa159b555e2baf4c736801f62602d4127159f06d` |
| 52 | ngspice-exe | 41 | hb224a76_0 | conda-forge | BSD-3-Clause | `3be6d773435a55734477bd7713560e6a` | `3c2044bb24aa0da66b22d2555945c81458090b5802dcd217d8504200e531c941` |
| 53 | ngspice-lib | 41 | hb224a76_0 | conda-forge | BSD-3-Clause | `f750dd7392ce47fa78ad419213dd4c32` | `45f1ae7d3fce29416bce738e6f196e210df4203abfbf94f2d42fb36ce0ab99de` |
| 54 | ngspice | 41 | ha770c72_0 | conda-forge | BSD-3-Clause | `aeaab5cf0aa0a20565e2ba8829352c69` | `c0c93bd7e45ee88e94f453c5a10f515dd6a83a509ebcf326fa15bfc2fc5fb0f0` |
| 55 | xschem | 3.4.4_558_g6405ac4c | 20240223_100318 | litex-hub | GPL-2.0-or-later | `e560187318ce010922d0502acfe282c5` | `981fab5073ae5d4df38a2e6a4df34dc467cce943db92ed76efaeffc94a952a21` |

## Appendix C. Wrappers (verbatim; candidates for `scripts/oracles/` in WP-E/WP-V)

`tools/xschem_netlist.sh`:

```bash
#!/bin/bash
# Headless, concurrency-safe xschem netlister (ANCHOR round 3; see refine-logs/round3/TOOLCHAIN.md).
# usage: xschem_netlist.sh [--lvs] [--rcfile <xschemrc>|--norc] <cell.sch> <out.spice>
#   --lvs     LVS-mode netlist (set lvs_netlist 1): real .subckt/.ends + *.PININFO, symbols' lvs_format
#   --rcfile  defaults to $XSCHEM_RC when set (source tools/eda_env.sh [sky130A|ihp-sg13g2] first)
#   --norc    no rc file at all (-i): stock devices from $XSCHEM_SHAREDIR only
# Exit status: 0 only when xschem exited 0, the netlist exists and is non-empty, and no symbol is "IS MISSING"
# (exit 3). With a PDK rcfile, PDK and PDK_ROOT are derived from its path for the xschem process.
# Why the extra flags: parallel xschem 3.4.4_558 runs collide in create_tmpdir() under /tmp and then
# segfault or write no netlist (5/24 ok in a 24-way test); a private XSCHEM_TMP_DIR fixes it (24/24).
# The sky130 xschemrc also opens a TCP listener (bespice, port 2022); it is disabled here.
set -u
N2S_ROOT=/media/lenovo/data2/netlist2schematic
XSCHEM=${N2S_XSCHEM:-$N2S_ROOT/envs/eda/bin/xschem}
LVS=0; RC=${XSCHEM_RC:-}; NORC=0
while [ $# -gt 2 ]; do
  case "$1" in
    --lvs) LVS=1; shift ;;
    --rcfile) RC=$2; shift 2 ;;
    --norc) NORC=1; shift ;;
    *) echo "xschem_netlist.sh: unknown option $1" >&2; exit 2 ;;
  esac
done
[ $# -eq 2 ] || { echo "usage: xschem_netlist.sh [--lvs] [--rcfile RC|--norc] <cell.sch> <out.spice>" >&2; exit 2; }
SCH=$(readlink -f "$1"); OUT=$(readlink -f "$2")
[ -f "$SCH" ] || { echo "xschem_netlist.sh: no such schematic $SCH" >&2; exit 2; }
OUTDIR=$(dirname "$OUT"); OUTNAME=$(basename "$OUT")
mkdir -p "$OUTDIR"
TMPD=$(mktemp -d "${TMPDIR:-/tmp}/n2s_xschem.XXXXXX")
trap 'rm -rf "$TMPD"' EXIT
TCL="set bespice_listen_port {}"
[ $LVS = 1 ] && TCL="$TCL; set lvs_netlist 1"
RCARGS=()
if [ $NORC = 1 ]; then RCARGS=(-i); elif [ -n "$RC" ]; then
  RC=$(readlink -f "$RC")
  RCARGS=(--rcfile "$RC")
  # PDK xschemrc files read $env(PDK_ROOT) and $env(PDK); a PDK rc with a different $PDK silently
  # netlists every PDK device as "IS MISSING". Derive both from the rc path <PDK_ROOT>/<PDK>/libs.tech/xschem/xschemrc.
  case "$RC" in
    */libs.tech/xschem/xschemrc)
      PDKDIR=$(dirname "$(dirname "$(dirname "$RC")")")
      export PDK=$(basename "$PDKDIR") PDK_ROOT=$(dirname "$PDKDIR") ;;
  esac
fi
rm -f "$OUT"   # never mistake a stale netlist for a fresh one
# HOME=$TMPD: xschem's USER_CONF_DIR is ~/.xschem; without isolation every run rewrites the shared
# ~/.xschem/recent_files and a later edit of ~/.xschem/xschemrc would change -i/--norc-less runs.
env -u DISPLAY HOME="$TMPD" timeout "${XSCHEM_TIMEOUT:-120}" "$XSCHEM" -n -s -q -x -r \
  --preinit "set XSCHEM_TMP_DIR $TMPD" "${RCARGS[@]}" --tcl "$TCL" \
  -o "$OUTDIR" -N "$OUTNAME" "$SCH"
rc=$?
if [ $rc -ne 0 ] || [ ! -s "$OUT" ]; then
  echo "xschem_netlist.sh: FAILED (xschem rc=$rc, netlist $( [ -s "$OUT" ] && echo present || echo missing))" >&2
  [ $rc -ne 0 ] && exit $rc || exit 1
fi
# xschem exits 0 when a symbol cannot be resolved and writes "*  <inst> -  <sym>  IS MISSING !!!!" instead
if grep -q 'IS MISSING !!!!' "$OUT"; then
  echo "xschem_netlist.sh: FAILED (unresolved symbols: $(grep -c 'IS MISSING !!!!' "$OUT"); check rcfile/PDK/XSCHEM_LIBRARY_PATH)" >&2
  exit 3
fi
exit 0
```

`tools/netgen_lvs.sh`:

```bash
#!/bin/bash
# Batch netgen LVS with a one-word verdict (ANCHOR round 3; see refine-logs/round3/TOOLCHAIN.md).
# usage: netgen_lvs.sh <a.spice> <cellA> <b.spice> <cellB> <setup.tcl|$NETGEN_SETUP> <report_prefix>
# writes <report_prefix>.txt (netgen report), <report_prefix>.json (netgen -json), <report_prefix>.log (stdout)
# prints one of: MATCH | MATCH_PROPERTY_ERRORS | MISMATCH | PIN_MISMATCH | ERROR  (exit 0,1,1,1,2)
# netgen's own exit status is 0 for matching and non-matching circuits alike, so the verdict is parsed
# from the "Final result" block of the report.
set -u
N2S_ROOT=/media/lenovo/data2/netlist2schematic
NETGEN=${N2S_NETGEN:-$N2S_ROOT/envs/eda/bin/netgen}
[ $# -eq 6 ] || { echo "usage: netgen_lvs.sh a.spice cellA b.spice cellB setup.tcl report_prefix" >&2; exit 2; }
A=$1; CA=$2; B=$3; CB=$4; SETUP=$5; R=$6
mkdir -p "$(dirname "$R")"
rm -f "$R.txt" "$R.json"
env -u DISPLAY timeout "${NETGEN_TIMEOUT:-600}" "$NETGEN" -batch lvs "$A $CA" "$B $CB" "$SETUP" "$R.txt" -json > "$R.log" 2>&1
rc=$?
if [ $rc -ne 0 ] || [ ! -s "$R.txt" ]; then echo ERROR; exit 2; fi
FINAL=$(sed -n '/^Final result/,$p' "$R.txt")
if echo "$FINAL" | grep -q 'failed pin matching'; then echo PIN_MISMATCH; exit 1
elif echo "$FINAL" | grep -q 'do not match'; then echo MISMATCH; exit 1
elif echo "$FINAL" | grep -q 'Circuits match'; then
  if echo "$FINAL" | grep -q 'Property errors were found'; then echo MATCH_PROPERTY_ERRORS; exit 1; fi
  echo MATCH; exit 0
fi
echo ERROR; exit 2
```
