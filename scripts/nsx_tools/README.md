# nsx_tools — pre-freeze NSX enumeration (stage 1) and netlisting, counts, dedup, final list (stage 2)

Standalone tools that build the NSX-v1 candidate list and the NSX-dev pool from public xschem design repositories
(I8 design §4.3, WP-I; lock rules in `refine-logs/ROUND3_DECISIONS.md` §3.1).

**Lock rules these tools obey**

- They import nothing from `n2s` (enforced by
  `tests/round3/test_I8_final_contract.py::test_pre_freeze_nsx_tools_exist_and_import_nothing_from_n2s`).
- No EDA tool, no n2s code, no rendering, no LLM. Cells are only parsed as text to count symbol instances.
  Only aggregate statistics are printed.
- Nobody sees the NSX-v1 sample before the method freeze. The sample is drawn by `draw.py` from drand beacon values
  that exist only after the candidate-list hash is pushed (dev split) and after all freezes (test sample).

## Files

| File | Purpose |
|---|---|
| `repos_stage1.tsv` | The pre-declared repository list: pool (candidate / dev), source family, project rule |
| `mirror.py` | Mirrors each repository at its pinned commit and records SHA, dates and licence files |
| `enumerate.py` | Indexes and parses every `.sch`/`.sym`, classifies cells, counts primitives, applies the rules, writes the lists |
| `pack.py` | Packs the files needed downstream (closures, committed netlists, xschemrc, licences) into one tarball |
| `nsx_common.py` | Shared helpers: xschem tokenizer, attribute parser, bus expansion, licence classifier, hashing |

Only the Python standard library is used (tested with Python 3.14 on Windows; nothing version-specific beyond 3.8).
`git` is required. The `gh` CLI is optional; it adds GitHub metadata (fork parent, owner type) used for the author key.

## Usage

```
python mirror.py    --repos repos_stage1.tsv --out E:\DAC_ANCHOR\nsx_mirror --jobs 6
python enumerate.py --mirror E:\DAC_ANCHOR\nsx_mirror --repos repos_stage1.tsv --out ..\..\data\locked\nsx_v1
python pack.py      --mirror E:\DAC_ANCHOR\nsx_mirror --lists ..\..\data\locked\nsx_v1 --out nsx_stage1.tar.gz
```

`mirror.py` is resumable (it skips repositories already mirrored at the same cut-off; `--force` redoes them,
`--only owner/repo ...` restricts the run, `--refresh-gh` only refreshes the GitHub metadata).
`enumerate.py` is deterministic: on the same mirror it reproduces the list files byte for byte
(`summary_stage1.json` is the only file with a timestamp).

## Repository selection rule (pre-declared 2026-10-14)

1. Start from the repository lists of the 2026-10-02 survey (TinyTapeout analog projects, efabless IP repositories
   including the Chipalooza 2024 entries, RTimothyEdwards' Chipalooza aggregators and third-party Chipalooza IPs,
   IHP tape-outs, iic-jku, SSCS chipathons and design contests, PDK collateral), plus the IHP-Open-DesignLib named in
   I8 §4.3 and its submodule TO_Dec2024.
2. Keep repositories that had at least one `.sch` file and, where the survey produced a per-cell count, at least one
   cell meeting the eligibility rule below. Repositories without a licence file in the survey are kept as licence
   probes: they are excluded unless a licence file exists at the pinned commit.
3. Pools by repository: PDK repositories and PDK xschem libraries, design templates and course or tutorial
   repositories form the NSX-dev pool P0; everything else is a candidate source. Inside a candidate aggregator, a
   project directory whose name contains `example` (a vendor example design) also joins P0.

## Pinning (mirror.py)

- Pinned commit = the last commit on the first-parent chain of the default branch whose committer date is before
  2026-10-14T00:00:00Z.
- Commits-only metadata clone (`--filter=tree:0`) gives the pin, the pinned commit dates, the first-commit (root)
  date and the commit count. It is deleted after use.
- The working mirror `E:\DAC_ANCHOR\nsx_mirror\<owner>__<repo>` is a shallow (`--depth 1`), blob-less fetch of the
  pinned commit with a sparse checkout of design files only:
  `*.sch *.sym *.spice *.spi *.cir *.sp *.ckt xschemrc`, licence files, `REUSE.toml`, `README*`, `*.yaml`.
  `core.autocrlf=false`, so file bytes equal the git blobs (`git_blob_sha1` in the lists lets anyone check this).
- A repository with no licence file at the pinned commit is recorded as `excluded: no_license` and its directory is
  deleted before any file content is downloaded.
- If the pinned tree holds paths Windows cannot represent (e.g. `x:Zone.Identifier`), the sparse-selected blobs are
  exported directly from the object store (`checkout_mode: export_blobs`).
- Everything is retried with back-off (GitHub access is intermittent).

## Cell rules (enumerate.py; constants `RULES`, `TB_DIRS`, `TB_STEM` at the top of the file)

**Symbol resolution**, per instance, in order: path relative to the schematic, path relative to the repository root,
suffix match inside the repository, the P0 PDK symbol libraries (IHP-Open-PDK `libs.tech/xschem/<lib>/`,
xschem_sky130 `<lib>/`), xschem's generic `devices/` names, a repository-wide basename match, an embedded symbol,
a schematic of the same name, PDK name patterns (sky130, sg13g2, sg13cmos5l via the sg13g2 library, gf180mcu).

**Instance categories**: MOS, R, C, L, D, Q, X (other primitive), local subcell, standard cell, digital, I/O pad,
port, label, source, simulator code, probe (display only), meter (ammeter), annotation, unresolved. The category comes from the symbol's `type=`
attribute (with keyword rules for PDK types such as `high_precision_poly_resistor`, `vertical_npn`, `moscap_n`),
falling back to the symbol name. Instances with `spice_ignore` are not counted.

**Cell role**:
- `testbench` — a directory component in `TB_DIRS` (tb, test, tests, sim, simulation, cace, verification, ...), a
  file stem matching `TB_STEM` (`tb_x`, `x_tb`, `test_x`, `testbench`, ...), or own content with simulator code
  (`code`, `code_shown`, `simulator_commands*`, `param`, `corner`, ...) or independent/controlled sources;
- `extracted` — the stem says pex/rcx/extracted/parax/lpe/post-layout;
- `empty` — no primitive and no subcell;
- `design` — everything else.

**Counts**: primitive instances counted recursively through local subcells, multiplied by bus multiplicity
(`XM1[3:0]` = 4).

**Eligibility** (I8 §4.3 step 3):
- role `design`;
- 4 to 150 primitives (flattened);
- at least 2 MOS;
- a single open PDK (sky130, sg13g2, sg13cmos5l, gf180mcu);
- no standard cell, digital block, I/O pad, source, simulator code, unresolved symbol or cycle anywhere in the
  closure;
- an open licence.

Neutral elements (decided 2026-10-14, flagged for the lead):
- ideal xschem devices (`devices/capa.sym` and so on) are allowed and counted in `n_ideal`;
- display-only probes (`ngspice_probe`, `ngspice_get_value`, `spice_probe`) and graph boxes are not netlisted and
  are counted in `n_probe_annot`;
- ammeters (netlisted as 0 V current-measurement shorts) are counted in `n_meter`.
None of them makes a cell a testbench. Counting ammeters as sources instead would remove the cells with
`n_meter > 0`.

**Tiers**: S 4–10, M 11–25, L 26–45, XL 46–150 primitives.

**MVP strata**: `{sky130, sg13g2} × {S, M, L}` for flat cells ≤ 45 primitives, and `<pdk>/H` for hierarchical cells
≤ 80 primitives.

**Licence of a cell**: a REUSE sidecar file, else a `REUSE.toml` annotation, else the nearest licence file up the
directory tree. The SPDX identifier is recognised from the licence text.

**Project / author (cluster unit)**:
- project = the repository, or the first-level directory in aggregator repositories (IHP TO_*, DC23-LTC1);
- author = the project for aggregators; otherwise the parent owner of a GitHub fork of a personal repository; otherwise
  `ip:<tag>` for efabless `<pdk>_<tag>_ip__*` repositories; otherwise the GitHub owner if it is a user; otherwise the
  repository itself (organisation-owned repositories).

**Dedup**, within each pool, with the representative being the earliest repository first-commit, then repo, then
path:
- `exact` — identical closure hash;
- `near` — same basename, primitive-symbol multiset and port count;
- `fork` — two repositories whose design-cell basename sets have Jaccard ≥ 0.8; cells with the same basename collapse
  across them.

**Disjointness**: a candidate whose exact or near key matches an NSX-dev cell is excluded (`dup_of_dev`).

**Ceiling pool** (set aside before sampling, ≤ 10 pairs):
- eligible flat candidates with 6–45 primitives, grouped by primitive-symbol multiset and port count, with at least
  2 authors and different basenames;
- groups are ordered by sha256 of the group key;
- each group gives one pair: the cell with the smallest sha256(id) and the first cell of another author.

## Outputs (written by enumerate.py into `data/locked/nsx_v1/`)

`candidates_stage1.json`, `nsx_dev_pool.json`, `ceiling_pool_stage1.json`, `projects_stage1.json`,
`repos_stage1.json`, `excluded_stage1.json`, `summary_stage1.json`, `SHA256SUMS`. See the README in that directory.

## Stage 2 (2026-10-14/15): netlists, counts, isomorphism, final list, sampling rules

Same lock rules: nothing from `n2s` is imported or run, no LLM is called, and no drawing is opened by a person. The
stage-1 files (`nsx_common.py`, `mirror.py`, `enumerate.py`, `pack.py`, `repos_stage1.tsv`) are unchanged, so stage 1
still reproduces byte for byte.

| File | Runs on | Purpose |
|---|---|---|
| `nsx_spice.py` | both | Standalone SPICE reader for xschem netlists: tokenizer, `.subckt`/`.control` blocks, device kinds by element letter and PDK model name, hierarchy flattening, device/pin/net graph (parallel twins merged) |
| `netlist.py` | pw-server | xschem's own netlister, headless, sim + LVS mode, against the pinned PDK; per-cell rc file; failures with reasons |
| `count.py` | pw-server | Independent device/line counts per netlist, tier, flags; cross-checks against LVS mode and the stage-1 count |
| `dedup.py` | pw-server | Isomorphism classes (exact individualisation-refinement test, VF2++ fallback), novelty flag against P0, ceiling pairs, dedup |
| `finalize.py` | either | Writes `candidates.json` (sampling frame with stratum labels), `candidates.sha256`, `projects.json`, `ceiling_pool.json`, `summary_stage2.json`, `SHA256SUMS_stage2` |
| `draw.py` | either | The sampling rules as code (dev split, caps, quotas, G-fill, beacon rounds). It **does not draw** without both beacon values, the freeze tags and the matching hash. `--capacity`, `--simulate N` (synthetic seeds, aggregates only) and `--selftest` never touch real randomness |

Usage (server paths; the scripts are copied to a scratch directory and run with the n2s env's interpreter in `-I`
mode, which imports only the standard library and networkx):

```
PY=/media/lenovo/data2/anaconda3/envs/n2s/bin/python; R=/media/lenovo/data2/netlist2schematic
$PY -I netlist.py  --lists $R/data/nsx/stage1/lists --tree $R/data/nsx/stage1 --out $R/data/nsx/netlists --jobs 12
$PY -I count.py    --netlists $R/data/nsx/netlists --lists $R/data/nsx/stage1/lists --out $R/data/nsx/netlists/counts_stage2.json
$PY -I dedup.py    --netlists $R/data/nsx/netlists --lists $R/data/nsx/stage1/lists --tree $R/data/nsx/stage1 --out $R/data/nsx/netlists/dedup_stage2.json
# copy netlist_results.json -> data/locked/nsx_v1/netlist_stage2.json, counts_stage2.json, dedup_stage2.json, then:
python -I finalize.py --lists ..\..\data\locked\nsx_v1
python -I draw.py --candidates ..\..\data\locked\nsx_v1\candidates.json --capacity
```

The whole pipeline takes about 20 s. Two complete runs gave identical netlists (938/938 sha256), and `finalize.py`
gives the same `candidates.json` bytes on Windows (Python 3.14) and on pw-server (Python 3.11).

**Netlisting rule** (`netlist.py` docstring, recorded in `candidates.json`):
- Library path:
  1. the pinned PDK `xschemrc`;
  2. the PDK primitive library and `libs.tech` (bare `sg13_lv_nmos.sym` and `xschem/sky130_fd_pr/...` references);
  3. the directories that resolve the cell's own stage-1 closure;
  4. xschem's `devices`.

  PDK symbols therefore come from the pinned PDK.
- A private HOME, PWD, cwd and `XSCHEM_TMP_DIR` per run, no DISPLAY, and the bespice listener off.
- A run fails on a non-zero exit, a missing or empty netlist, an unresolved symbol or schematic, or no device line.
- gf180mcu: not attempted (PDK not installed).
- sg13cmos5l: the `sg13cmos5l_pr` → pinned `sg13g2_pr` alias, flagged per cell.

**Frame rules** (`finalize.py`):
- both netlists exist;
- 4–150 devices and ≥ 2 MOS by the netlist count;
- tier by the netlist count: S 4–10, M 11–25, L 26–45, XL 46–150;
- flat/hier from the netlist;
- `mvp_stratum` = `<pdk>/<S|M|L>` for flat cells and `<pdk>/H` for hierarchical cells ≤ 80 devices;
- the isomorphism rules of `dedup.py`.

**Sampling rules** (`draw.py`, `RULES`):
- the dev split uses ρ of round R_dev = round(T1 + 24 h);
- the test sample uses ρ of round R_test = round(2026-10-31T00:00Z), after all freezes;
- caps ≤ 2 per project and ≤ 4 per author;
- quotas 6 × 8 flat + 2 × 4 hierarchical;
- G-fill: same tier other PDK → adjacent tier same PDK → adjacent tier other PDK.

There is no encryption and no custodian (ROUND3_DECISIONS §3.1). The pre-registration draft is `prereg/NSX_v1.md`.

## Dev split only (`dev_split.py`, WP-I addition 2026-10-14)

METHOD_V3 §4.4 uses NSX-dev-B as development data before the method freeze (NSX-dev-C = P0-C + NSX-dev-B, frozen
10-22), but `draw.py` draws the dev split only together with the test sample after all freezes. `dev_split.py` imports
`draw.dev_split` and `draw.beacon_round` (same rule, same round R_dev = first quicknet round at or after T1 + 24 h) and
writes the development split only; it never reads ρ_test and never computes the test sample.

```
python -I dev_split.py --selftest
python -I dev_split.py --candidates ../../data/locked/nsx_v1/candidates.json --t1 <unix push time of candidates.sha256> \
       --out ../../data/locked/nsx_v1/nsx_dev_b.json          # fetches ρ_dev from api.drand.sh, or --rho-dev <hex>
```

It refuses when candidates.json does not match candidates.sha256 or when R_dev is still in the future, and records
T1, R_dev, ρ_dev and the drand response (round, randomness, signature) in the output. `n2s.datasets.nsx_dev()` reads
`nsx_dev_b.json` (pool "B") when it exists. T1 must be the push time of the commit holding `candidates.sha256`; the
lead records it (it is not derivable from git).
