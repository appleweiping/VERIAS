# Official open PDK simulation source audit and completed installation

2026-11-04. The working installation is `/workspace/n2s-cloud/open-pdk`, outside
all repository source, test and dependency directories. **A real SKY130 1.8 V TT
NMOS/PMOS simulation profile is installed and has passed direct ngspice41
OP/AC/transient/DC smoke checks and a changed-width negative control.** This is
beyond the earlier symbols-only installation. Original ALIGN inputs, missing PDK
bindings, repository code, shared Python packages and shared `PDK_ROOT` were not
changed. No Git clone/fetch/checkout or upstream build/install script was run.

## Sources investigated and fixed revisions

| Candidate | Official public source / revision | Assessment |
| --- | --- | --- |
| SKY130 primitive models | `google/skywater-pdk-libs-sky130_fd_pr` at `f62031a1be9aefe902d6d54cddd6f59b57627436` | Selected and actually validated: original BSIM4 level54/version4.5 1.8V TT n/p models and their parameter dependencies; no compiler/OSDI needed |
| SKY130 documentation | `google/skywater-pdk` at `7198cf647113f56041e02abf3eb623692820c5e1` | Retained full root README/README.src/LICENSE, simulation pages, status/known-issues, common include and applicable 1.8V n/p device tables |
| GF180MCU | `google/globalfoundries-pdk-libs-gf180mcu_fd_pr` at `9f992d5a9186d1f7820c58f039c484ad35b2edea` | Genuine native ngspice alternative; principal 3.3V/6V model card plus design-switch file about1.3MB, official model README and testing instructions retained. Candidate source audit only, not a validated profile here. Official testing README requires ngspice36+; design file defaults turn statistical variation on |
| IHP SG13G2 | `IHP-GmbH/IHP-Open-PDK` at `5e6d592e4002946a4616f798c357f0f3c06cf3b6` | Genuine current MOS model is PSP103.6, instantiated as an OSDI N device. Official README explicitly instructs OpenVAF compilation and OSDI loading. Source/docs retained; compiler/plugin installation not needed for the selected SKY130 work |
| ASAP7 public mirror | `The-OpenROAD-Project/asap7` at `d24f8b857ff74cf5b21ab18a7e1b11a3954c449b` | Its actual `.gitmodules` points at the PDK repository below |
| ASAP7 PDK r1p7 | `The-OpenROAD-Project/asap7_pdk_r1p7` at gitlink `58d72c9d291e186a77468586ab0c43d8a21eda6a` | Exact named historical file `models/hspice/7nm_TT_160803.pm` is publicly present. HSPICE BSIM-CMG level72/version107 is rejected by the actual current ngspice41 binary; no substitution performed |

Pin resolution used the public HTTPS commit/tree API before fetching model files.
Every fetched source blob was checked against the fixed official tree using
recomputed Git blob SHA1, then recorded with SHA256 and byte size. Existing proxy,
CA trust and TLS verification were preserved (`curl --proto '=https'
--proto-redir '=https' --tlsv1.2`). `open-pdk/audit/` retains the actual metadata;
`open-pdk/SOURCES.json` lists every exact URL, commit, blob, SHA256 and byte size.
The final independent recheck passed **49 original source/document/license files,
4,236,324 bytes**. The complete external work directory including metadata and
actual logs/raw files is about10MB; no giant PDK/GDS archive was downloaded.

Licenses are retained unchanged: SKY130 and GF180 Apache-2.0; IHP Apache-2.0;
ASAP7 BSD-3-Clause. The SKY130 documentation itself calls the open release an
experimental preview; this installation is a functioning model-simulation
profile, not production qualification or physical signoff. The official
`docs/sim/ngspice.rst` is still a TODO, so completed compatibility here rests on
the actual simulator evidence rather than an invented upstream installation guide.

## Existing Claude work checked before installation

On discovery of commit `65009295`, the actual `scripts/r7_nsx/fetch_pdk.sh`,
`README.md`, `ngspice_diag.py`, `scripts/r6_ngspice_check.py`, and relevant round6/7
handoff sections were inspected read-only using `git show` as explicitly directed.
The fetcher explicitly omits ngspice models; it installs Xschem/Netgen resources
from its pinned open_pdks package. The r6 checker explicitly uses generic level1
models, expression-derived values and D/S interchangeability; the r7 diagnostic
handles ground spelling and one-sided LVS parameters. Those are useful earlier
checks but do not supply the actual numerical PDK models requested here.

The separately restored Claude NSX toolchain uses open_pdks revision97d0844.
The ready model source here is the explicitly fixed primitive-library revision
above. No equality of model versions, preprocessing or numerical results between
those toolchains is assumed or claimed.

## Ready profile: exact interface and units

```spice
.include "/workspace/n2s-cloud/open-pdk/sky130/sky130_1v8_tt.spice"
XN d g s b sky130_fd_pr__nfet_01v8 w=1 l=0.15
XP d g s b sky130_fd_pr__pfet_01v8 w=2 l=0.15
```

Both are **X subcircuits**, D/G/S/B in that order, not bare M cards. Their internal
models are native BSIM4 level54/version4.5. Use a1.8V nominal supply for this
explicit profile. The unchanged upstream global setup contains `.option
scale=1.0u`; `w=1,l=0.15` therefore means1um/150nm. Do not append `u` to those
numbers and apply the scale a second time. Wrapper geometry keys in the original
files include `ad/as/pd/ps/nrd/nrs/sa/sb/sd`, `nf`, and `mult`; the current smoke
uses explicit W/L and original defaults for the rest. No unspecified target
process, rail alias, fin count, or missing original model was inferred.

`open-pdk/DEPENDENCIES.json` provides the runtime closure:

1. `sky130/models/parameters/invariant.spice`
2. `sky130/models/parameters/typical.spice`
3. `sky130/models/parameters/lod.spice`
4. `sky130/cells/nfet_01v8/sky130_fd_pr__nfet_01v8__tt.corner.spice`
5. `sky130/cells/nfet_01v8/sky130_fd_pr__nfet_01v8__tt.pm3.spice`
6. `sky130/cells/pfet_01v8/sky130_fd_pr__pfet_01v8__tt.corner.spice`
7. `sky130/cells/pfet_01v8/sky130_fd_pr__pfet_01v8__tt.pm3.spice`

These seven original files total2,687,628 bytes and remain unchanged. Two clearly
identified derived setup files are separate: the include-only profile entry and
`models/1v8-global-fragment.spice`, a byte-exact excerpt of the upstream
`models/all.spice` lines1..32. That excerpt supplies upstream scale, LOD include,
and global defaults without dragging unrelated device libraries into this small
profile. Its full original source, source hash and line range are retained. No
model coefficients were invented or rewritten. Other device/corner entry files
fetched for audit are not a complete full-SKY130 installation and should not be
used in place of the ready scoped entry.

The first setup attempt unnecessarily included optional `critical.spice`
Monte Carlo declarations. It defines a parameter named
`sky130_fd_pr__pfet_01v8`, which collides with the PFET subcircuit token in raw
ngspice input. Initial/hs/hsa attempts all failed, with logs retained. Excluding
that unrelated optional statistical file from this deterministic TT-only entry
resolved the setup; no original file was edited and no undefined parameter was
replaced with a guessed value. Their decks pointed at the entry repaired later;
those failed attempts are not presented as independently frozen successful runs.
The final positive run includes an entry/dependency snapshot and complete raw
results.

## Actual simulator validation and reproduction

Executed from the existing configured environment:

```bash
source /workspace/Netlist2Schematic/scripts/cloud/env.sh
python /workspace/n2s-cloud/open-pdk/run_smoke.py
```

This directly invoked `/workspace/n2s-cloud/eda/bin/ngspice -b deck.cir` in each
fresh source/identical/mutated directory. The actual executable SHA256 is
`21dbc2e1a2fdcbfe1c385a48a1f0389c6dc05bc418c4b85fe9cd95a08e3784b9`.
No compatibility mode or OSDI plugin was selected.

Evidence is `open-pdk/smoke/sky130-validated/RESULT.json` and its
`{source,identical,width_mutation}/{deck.cir,stdout.log,stderr.log,process.json,
op.raw,ac.raw,tran.raw,dc.raw}`. The helper checks process status and explicit
error/abort logs, finite nonempty vectors, strictly increasing sweep coordinates
and complete requested intervals. All checks passed:

| Analysis | Baseline points / interval |
| --- | --- |
| OP |1 |
| AC |19,1kHz through1GHz |
| Transient |578,0 through100ns |
| DC input sweep |91,0 through1.8V |

The identical run matches all vectors. DC output is1.799999997218481V at input0V
and2.148261768648827e-7V at input1.8V. The finite transient output range is
-0.04020696032314188V to1.840555866471517V under the deliberately sharp0.2ns
edges/1fF load; the actual overshoot is retained rather than clamped. Doubling
only XN width1um ->2um yields a maximum DC Vout difference of
**0.7266114552234864V**, and the negative control is detected.

A replay must name a fresh output:

```bash
python /workspace/n2s-cloud/open-pdk/run_smoke.py \
  --out /workspace/n2s-cloud/open-pdk/smoke/sky130-repeat-01
```

## Bounded ASAP7 historical-model finding

The original ALIGN v2 five-transistor input names
`ASAP_7nm/asap7PDK_r1p3/models/hspice/7nm_TT_160803.pm`. The public r1p7 mirror
contains that exact filename and its contents declare `ASAP TT models v1.0
8/3/16`, HSPICE BSIM-CMG `level=72`, `version=107`. Retained file:41,629 bytes,
SHA256 `684708eec0f7d5960be1df6a045de811c8dd2d6b0e1ed7d0f805a3f697f262fc`.
Root README, full installation README, LICENSE and the newer `7nm_TT.pm` were
also retained at the fixed source revision.

The direct probe is `open-pdk/smoke/asap7-native-level72/`. The actual binary
returns1, writes no raw plot, and explicitly reports that level72 is unsupported
(the supported list is1-6,8-10,14,49,54-58,60,68,73), then rejects the M instance.
Using a generic level1 model or converting `nfin` to an invented W would not be
this model. A matching BSIM-CMG107 OSDI implementation, validated card/device
adaptation and authoritative r1p3 version/byte binding would be separate work.
The common historical filename alone does not establish that binding. No
original39-case numerical result is upgraded by this source discovery.
