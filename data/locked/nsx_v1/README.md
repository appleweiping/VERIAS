# NSX-v1 — stage-1 candidate list and NSX-dev pool (2026-10-14)

Produced by `scripts/nsx_tools/` (standalone; imports nothing from `n2s`). Rules: I8 design §4.3 and
`ROUND3_DECISIONS.md` §3.1 (lock integrity). The rules themselves are documented in `scripts/nsx_tools/README.md`
and recorded verbatim in every list file (`rules`, `tool_sha256`).

**Lock status.**
- This directory holds the full candidate pool. It is not the NSX-v1 sample.
- The sample is drawn by the drand beacon in stage 2, and only after the hash of `candidates_stage1.json` has been
  committed and pushed (T1).
- Nothing here was produced by n2s code.
- No candidate schematic was opened, rendered or netlisted: cells were only parsed as text by `enumerate.py`, and
  only aggregate counts were inspected.
- The NSX-dev pool (P0) may be used for parser and reader development now.

## Files

| File | Content |
|---|---|
| `candidates_stage1.json` | **The NSX-v1 candidate list.** One entry per eligible cell: `id` (stable, `c_` + sha256(repo:path)[:12]), `repo`, `sha` (pinned commit), `path`, `source`, `project`, `author` (cluster unit), `pdk`, `license` (SPDX), `license_files`, `sha256_sch`, `git_blob_sha1`, `closure` (every .sch/.sym the cell needs, with sha256 and git blob id), `closure_sha256`, `hier` (flat/hierarchical), `hier_depth`, `n_prim_flat`, `n_mos_flat`, `counts`, `n_ideal`, `n_meter`, `n_probe_annot`, `n_ports`, `tier`, `mvp_stratum`, `is_top`, `xschem_version`, `prim_multiset`, repository dates |
| `nsx_dev_pool.json` | The NSX-dev pool P0, with the same fields (PDK collateral, PDK example libraries, templates, course material, vendor example designs). It is disjoint from the candidates by repository and by the exact/near dedup keys. |
| `ceiling_pool_stage1.json` | 8 cross-author near-duplicate pairs, set aside before sampling for the human–human ceiling (I8 §4.7). They are not candidates. |
| `projects_stage1.json` | Projects (cluster units) with candidate counts per PDK/tier and their licences |
| `repos_stage1.json` | Every listed repository: pool, status (mirrored / excluded + reason), pinned SHA, pinned commit date, first-commit date, licence files with SPDX ids, GitHub metadata (fork parent, owner type), per-repo counts |
| `excluded_stage1.json` | Every other `.sch` found, with role and exclusion reasons (audit trail) |
| `summary_stage1.json` | Aggregate counts (the only file with a timestamp) |
| `SHA256SUMS` | sha256 of every JSON file above |

**Reproducibility.** `enumerate.py` on the same mirror reproduces every list file byte for byte (checked twice). Every
path and byte comes from the git object store at the pinned SHA, and `git_blob_sha1` lets anyone verify a cell against
GitHub. Pinning rule: the last first-parent commit of the default branch before 2026-10-14T00:00:00Z.

**Superseded by stage 2 (see "Stage 2" at the end).** The hash to commit and push before the freeze (T1) is now
`sha256(candidates.json)`, in `candidates.sha256`. Stage 1's hash
`sha256(candidates_stage1.json) = 66d1eb4ea62928426df049031c6412854379405f42ada084a4f77959b78e3077` is recorded for
provenance (it is an input of `candidates.json`, listed in its `input_sha256`).

## Counts

Repositories:
- 78 listed: 72 candidate sources and 6 dev.
- 71 mirrored and 7 excluded:
  - no licence file at the pinned SHA: efabless/EF_LDOR1V8, efabless/sky130_ak_ip__comparator,
    efabless/sky130_ef_ip__cdac3v_12bit, efabless/sky130_ht_ip__hsxo_cpz1, IHP-GmbH/TO_May2025,
    RTimothyEdwards/sg13cmos5l_ocd_chipalooza;
  - no `.sch` of its own: IHP-GmbH/IHP-Open-DesignLib, a submodule aggregator of the TO_* repositories, which are
    mirrored individually.
- 55 repositories contribute candidates.

The mirror takes 745 MB on E: (sparse checkouts; not uploaded). 2954 `.sch` files were analysed.

**Candidates: 534 cells, 69 projects, 57 author clusters, 254 hierarchical.**

| source | repos | projects | authors | sky130 | sg13g2 | gf180mcu | total | hier |
|---|---|---|---|---|---|---|---|---|
| chipalooza | 6 | 6 | 6 | 24 | 5 | 0 | 29 | 5 |
| efabless_ip | 25 | 25 | 15 | 152 | 0 | 0 | 152 | 65 |
| ihp_tapeout | 4 | 14 | 14 | 0 | 34 | 0 | 34 | 8 |
| iic_jku | 5 | 5 | 5 | 30 | 67 | 0 | 97 | 57 |
| sscs_chipathon | 3 | 7 | 7 | 0 | 0 | 177 | 177 | 105 |
| tinytapeout | 12 | 12 | 12 | 45 | 0 | 0 | 45 | 14 |
| **all** | 55 | 69 | 57 | 251 | 106 | 177 | 534 | 254 |

Tiers by flattened primitive count (S 4–10, M 11–25, L 26–45, XL 46–150; -H = hierarchical):

| PDK | S | M | L | XL | S-H | M-H | L-H | XL-H | MVP flat S/M/L | MVP H (≤ 80) |
|---|---|---|---|---|---|---|---|---|---|---|
| sky130 | 88 | 45 | 15 | 5 | 10 | 23 | 26 | 39 | 88/45/15 | 87 |
| sg13g2 | 32 | 17 | 4 | 2 | 8 | 14 | 10 | 19 | 32/17/4 | 43 |
| gf180mcu | 51 | 12 | 4 | 5 | 26 | 17 | 29 | 33 | — | — |

Notes on the table:
- The sg13cmos5l IP repositories use sg13g2 symbols and are counted as sg13g2.
- Licences: Apache-2.0 457, Apache-2.0 + SHL-2.1 45, GPL-3.0 32.
- Some cells contain ideal xschem devices (54), ammeters (37) or display-only probes (26). These are flagged per cell.

**The MVP sky130 strata can be filled with 8 cells each.** These counts are before the caps (≤ 2 cells per project,
≤ 4 per author) and before the NSX-dev-B split.

**sg13g2/L has only 4 flat cells** (sg13g2/M has 17). The pre-registered G-fill fallback will apply there, moving the
deficit to sky130/L and then to the adjacent tier.

NSX-dev pool P0: **105 cells.**
- By PDK: sg13g2 99, sky130 5, gf180mcu 1.
- By repository: IHP-Open-PDK 74, IHP-AnalogAcademy 15, iic-jku/analog-circuit-design 5, xschem_sky130 5,
  vendor example designs in TO_May2024 3, ihp-sg13g2-ams-chip-template 2, sscs-chipathon-2025 1.
- 75 of them are transistor-level standard-cell schematics. For sky130 analog cells, parser development needs the
  NSX-dev-B projects from the beacon draw.

Exclusion reasons over all 2954 schematics (a cell can have several):
- testbench 1363 (path rule or own simulator code or sources);
- too small (< 4 primitives) 903;
- fewer than 2 MOS 940;
- standard cells, digital blocks or pads in the closure 336 / 36 / 31;
- unresolved symbols in the closure 420;
- too large 348;
- PDK not open or unknown 598;
- duplicate 63 (exact 42, near 21; the two fork pairs, SKY130_SAR-ADC1 ~ sky130_iic_ip__sar_adc1 and
  audiodac_lite ~ audiodac_v1, collapse through these keys);
- licence 41 (iic-jku/SKY130_PLL1: a licence exists only for a subdirectory);
- duplicate of a dev cell 1;
- ceiling 16;
- also empty 244 and extracted 65.

## Decisions taken here that the lead should confirm before T1

1. **Pools.** P0 also contains course/tutorial repositories (IHP-AnalogAcademy, iic-jku/analog-circuit-design,
   sscs-chipathon-2025, which holds organiser resources only), the iic-jku design template, and vendor example-design
   directories inside tape-out aggregators (`*example*`). I8 names only the PDK collateral.
2. **Neutral elements.**
   - Ammeters (0 V measurement shorts), display-only probes and ideal devices do not make a cell a testbench.
   - Treating ammeters as sources would remove the 37 cells with `n_meter > 0`.
3. **Author clusters.** The rule order is:
   1. aggregator project;
   2. parent owner of a GitHub fork of a personal repository (e.g. the efabless `sky130_ef_ip__*` repositories →
      RTimothyEdwards);
   3. efabless IP tag;
   4. GitHub user;
   5. the repository itself for organisation-owned repositories (iic-jku, sscs-ose, Purdue-IEEE-SMC, vyges).
4. **Repository list.** It is the 2026-10-02 survey lists minus repositories with zero eligible cells in the survey,
   plus IHP-Open-DesignLib (no own files) and TO_Dec2024, its submodule. That gives 78 entries (71 mirrored), against
   the approved "about 60" design repositories. 55 of them contribute candidates. The 9 dropped zero-eligible survey
   repositories were not mirrored.
5. **Ceiling pool.** The I8 rule is a same primitive-symbol multiset plus port count, across authors, with 6–45
   primitives. It is coarse: a pair is not guaranteed to be the same circuit, so the quality screen must confirm the
   pairs. The 8 pairs are 4 sky130 and 4 gf180mcu (none sg13g2).

## Server copy

`/media/lenovo/data2/netlist2schematic/data/nsx/nsx_stage1.tar.gz` contains, for every candidate, dev and ceiling cell:
- its closure (`.sch`/`.sym`);
- the committed netlists with the same stem;
- `xschemrc` files;
- the licence files that apply.

Layout: `<owner>__<repo>/<path>`, plus `MANIFEST.tsv` (sha256, size, path) and `lists/` (these JSON files and this
README). It is extracted next to the tarball in `data/nsx/stage1/`.

## Stage 2 (2026-10-14/15): xschem netlists, counts, isomorphism, final candidate list

Produced by `scripts/nsx_tools/{netlist,count,dedup,finalize}.py`, with the sampling rules in `draw.py`. Nothing from
`n2s` was imported or run, no LLM was called, and no drawing was opened by a person. The pre-registration draft is
`prereg/NSX_v1.md`.

**Hash to commit and push before the freeze (T1):** see `candidates.sha256`. At the time of writing it is
`sha256(candidates.json) = d2f8706f5769dc4ee41f6cb7eafaed8f9b6f028623fac3c9665073dbb496da07`.

| File | Content |
|---|---|
| `candidates.json` | **The sampling frame.** 274 cells with stratum labels (`stratum` = pdk/tier/flat\|hier, `mvp_stratum`), netlist hashes (sim + LVS), counts, flags, isomorphism class, novelty flag `iso_P0`. Also: `projects` (61), `ceiling_pool` (7 pairs), `out_of_frame` (185 gf180mcu cells), `excluded` (91 with reasons), and every rule verbatim (stage 1, netlisting, counting, dedup, frame, sampling) with the tool hashes |
| `candidates.sha256` | sha256 of `candidates.json` |
| `projects.json`, `ceiling_pool.json` | copies of those parts of `candidates.json` |
| `netlist_stage2.json` | per cell (candidates, P0, stage-1 ceiling): netlist status per mode, failure reason and symbols, sha256, library directories |
| `counts_stage2.json` | per netlist: lines, devices by kind, tier, hierarchy, flags, LVS and stage-1 cross-checks |
| `dedup_stage2.json` | isomorphism classes, per-cell decisions, ceiling pairs and the pair log |
| `summary_stage2.json`, `SHA256SUMS_stage2` | aggregate counts, per-stratum supply under the caps; hashes |

**Netlisting** (xschem 3.4.4_558, sky130A open_pdks 1.0.471, IHP-Open-PDK v0.3.0; simulation and LVS mode):

| Pool | sky130 | sg13g2 | gf180mcu |
|---|---|---|---|
| candidates | 242 / 251 ok (96.4%) | 100 / 106 ok (94.3%) | 177 not attempted (PDK not installed) |
| NSX-dev P0 | 5 / 5 | 96 / 99 | 1 not attempted |
| stage-1 ceiling cells | 8 / 8 | — | 8 not attempted |

- The G2 gate (≥ 80% per PDK) passes for sky130 and sg13g2.
- Candidate failures, all unresolved symbols:
  - 12 reference symbols by absolute paths on the author's machine (`/foss/designs/...`; 9 sky130, 3 sg13g2);
  - 3 use `cap_cmomf`, which IHP-Open-PDK v0.3.0 does not have.
- **Counts:** the netlist count equals the stage-1 symbol count for 341 / 342 netlisted candidates. In the remaining
  cell, stage 1 took a local `not` subcircuit for a primitive; the netlist shows it as hierarchical. The sim- and
  LVS-mode counts agree for every cell.
- **Netlist text defects** (flags, kept): 1 cell with a symbol format that writes `l=...` on a line of its own, and 1
  with an unbalanced quote in a parameter.

**Isomorphism:**
- 451 graphs; 54 multi-member classes; exact test, no timeouts.
- 9 frame cells are isomorphic to a P0 cell (novelty flag only).
- 66 duplicates were removed: 51 within a project, 15 across projects.
- Ceiling pool: 7 cross-author pairs, all 6–8-transistor MOS-only cells; 4 use a P0 drawing as the partner. Only 1 of
  the 4 netlistable stage-1 pairs was isomorphic. The 4 gf180mcu stage-1 pairs stay set aside as
  `ceiling_unverified`.

**Frame: 274 cells, 61 projects, 49 authors.**

| PDK | S flat | M flat | L flat | XL flat | hier (S/M/L/XL) | MVP H ≤ 80 |
|---|---|---|---|---|---|---|
| sky130 | 57 | 40 | 15 | 5 | 4 / 21 / 23 / 30 | 71 |
| sg13g2 | 18 | 14 | 4 | 2 | 5 / 9 / 10 / 17 | 35 |

sg13g2/L (4 cells) cannot fill its quota of 8; G-fill applies (see `prereg/NSX_v1.md` §3.3–3.4).

**Server copies:**
- `data/nsx/netlists/`: `sim/`, `lvs/`, `logs/`, `rc/` and the three stage-2 JSON files (12 MB);
- `data/nsx/lists_stage2/`: `candidates.json` and the other stage-2 lists.
