# Reproduce the saved SKY130 inverter witness

This experiment validates a separately identified synthetic CMOS inverter. It
compares the audited source DUT with the **actual saved drawing**, actual xschem
LVS output, and a second actual xschem simulation-mode output. It does not change
any ALIGN source-admission count, resolve an unavailable original foundry model,
or establish official-image fidelity, PVT robustness or foundry signoff.

The portable package is
[`results/open_pdk_review_20261104`](../results/open_pdk_review_20261104/README.md).
Its `RUN_INDEX.json` uses package-relative paths. Original execution reports and
decks are preserved byte-for-byte under `evidence/`; their absolute runtime path
strings document the machine that executed them. Do not edit those strings and
then describe the edited decks as the executed originals. A fresh run creates
working include paths for its current checkout and output location.

## Environment and command

Use Python 3.11 with this repository's review dependencies, actual xschem and
ngspice, and the two authentic SKY130 xschem symbols. The existing
[cloud setup](cloud-environment.md) installs the validated Linux x86_64 toolchain
and the separately pinned symbol subset. It requires no API credentials or full
PDK installation. The model closure for this experiment is already vendored.

From any checkout location, after installing the existing cloud toolchain:

```bash
source scripts/cloud/env.sh
source scripts/cloud/eda-env.sh
source scripts/cloud/pdk-env.sh
python scripts/run_open_pdk_review.py --out /tmp/n2s-sky130-fresh-run
```

The output directory must not already exist. Failed attempts are retained.
Exit 0 requires all positive drawing/native/simulation checks, nontrivial output
response, and every mutation rejection. `RESULT.json` lists the individual
obligations. The runner's `EXECUTION_RECEIPT.json` records its actual source files,
executables, symbols and model hashes before generation.

The default model path is resolved relative to the checkout:
`results/open_pdk_review_20261104/models/sky130/sky130_1v8_tt.spice`.
Every vendored file is checked against `PROVENANCE.json` before use. An operator
may explicitly override the model entry with `--model /absolute/entry.spice`;
that override is recorded as operator-supplied and does not inherit the default
closure's authentication claim.

## Model and bench contract

The seven original runtime files come from
[`google/skywater-pdk-libs-sky130_fd_pr`](https://github.com/google/skywater-pdk-libs-sky130_fd_pr)
at `f62031a1be9aefe902d6d54cddd6f59b57627436`. Their bytes are unchanged.
The package includes upstream Apache-2.0 licensing, an include-only scoped entry,
and the exact first 32 lines of upstream `models/all.spice`. The manifest records
every original URL, byte count and SHA256, plus the two derived-file recipes.
This is the nominal 1.8 V NFET/PFET TT closure, not a complete installed PDK.

The external leaves are the authentic four-terminal X-call wrappers, ordered
D/G/S/B. They use native BSIM4 level 54 in ngspice 41; no OSDI backend or generic
surrogate is used. Upstream `.option scale=1u` means unsuffixed `w=1/2` and
`l=0.15` denote micrometres; do not append `u` to these wrapper dimensions.

The main bench uses 1.8 V supply, 27 C, `DC 0.9 AC 1` input and a 0–1.8 V pulse
with 10 ns delay, 1 ns edges, 30 ns width and 60 ns period. The external load is
10 fF. Existing simulation limits remain OP, 1 Hz–1 GHz AC, and 0–100 ns
transient. All actual raw vectors, including model internals, are validated and
compared with the existing fixed tolerances. No internal-vector filter or name
alias fabricated from source text is used.

The saved native bundle is netlisted twice. LVS uses the actual symbol
`lvs_format`; simulation uses the actual symbol `format`. For the common Xdut
bench, only xschem's captured `**.subckt`/`**.ends` boundary markers are activated.
Raw and adapted text, hashes, changed line numbers and structural checks are
recorded. No transistor card is reconstructed from the source.

## Controls and regression checks

The runner saves independent controls for changed width, added/changed/deleted
nf, changed/deleted model, gate connected to existing vdd, displaced geometry,
deleted real conductor, and deleted authentic model include. The width control
also requires an actual numerical mismatch without simulator errors. Missing
models and includes fail rather than invoking fallback models.

An additional complete nf=2/m=3 positive and asymmetric `ad=0.2 as=0.3 pd=1 ps=2`
positive exercise complete source attributes. The latter includes actual LVS,
actual simulation-mode readback and OP comparison. Deleted/changed ad controls
must fail strict ordered-terminal attribute checks. These fixtures catch
inherited symbol formats that otherwise silently add defaults or drop explicit
terminal attributes.

```bash
pytest -q tests/round7/test_open_pdk_review.py tests/round5/test_native_review_harness.py
```

The dated package records its actual completed run and tests. Earlier external
attempts and the previous positive plus presentation/mutation supplements remain
historical evidence; they are not relabelled as executions of later code.
Semantic review remains same-family provisional under the project's pinned ARIS
workflow. The deterministic saved-file, native and numerical checks retain their
own narrower evidence.
