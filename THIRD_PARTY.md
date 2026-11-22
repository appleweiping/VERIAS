# Third-party components

This document lists all external code, data and tools used by the project, with source, pinned version, license, how
they are used and whether a copy is contained in this repository. Repository clones and large binaries are not
included; they are referenced by URL and commit or checksum so that the exact versions can be retrieved.

## Data

| Component | Source | Version | License | Use | In this repository |
|---|---|---|---|---|---|
| AnalogGenie topologies | <https://github.com/xz-group/AnalogGenie> (Gao et al., ICLR 2025) | `efc2535` (2025-04-26) | MIT | AG-dev, AG-test and anonymized benchmarks | Yes: the AnalogGenie file `data/raw/analoggenie.jsonl`, in the description-and-netlist form distributed by Masala-CHAI (next row) |
| Masala-CHAI | <https://github.com/jitendra-bhandari/Masala-CHAI>; paper [arXiv:2411.14299](https://arxiv.org/abs/2411.14299) | `fc61c04` (2026-08-08) | no license file | provides `analoggenie.jsonl` (identical copy in `data/raw/`); reference work for the inverse task; optional image-to-netlist reader (`src/n2s/baselines/masala_reader.py`) that runs a locally modified copy | Data file only; code not included |
| ALIGN-public | <https://github.com/ALIGN-analoglayout/ALIGN-public> | `8d3cc2e` (2026-09-15) | BSD-3-Clause | ALIGN benchmark (39 example netlists from `examples/`) | Yes: `data/raw/align_examples/` |
| Circuits-LTSpice | <https://github.com/mick001/Circuits-LTSpice> | `e370cfe` (2019-10-26) | no license file | Circuits-LTSpice benchmark (human-drawn references) | Yes: snapshot in `data/raw/circuits_ltspice/` |
| analog-canvas Community Gallery (dataset redraws) | <https://analog-canvas.tokenzhang.com/> API `/api/gallery`, `/api/gallery/sources/<key>/comparisons` (harvested 2026-11-17 by `scripts/r7/harvest_gallery.py`; manifest `data/gallery_manifest.json`) | snapshot 2026-11-17 | Site policy (robots.txt / llms.txt, community-gallery.md "Crawlers, AI and floods"): every public circuit may be read, bulk-downloaded, mirrored and used for any purpose including AI training; circuits from reference datasets keep their dataset's license | Round-7 benchmark: exact-geometry redraws of official figures + exported netlists, dataset netlists and original figures (5,038 comparisons + 1,173 AnalogGenie redraws) | No (`data/external/`, gitignored; rebuilt by the harvester); derived manifest committed (`data/r7_bench/manifest.json`) |
| AnalogGenie figures/netlists (via Gallery) | <https://github.com/xz-group/AnalogGenie> | Gallery snapshot | MIT | round-7 benchmark source `analoggenie` | No |
| CircuitThink (via Gallery) | <https://github.com/7jiangyq/CircuitThink> | Gallery snapshot | Apache-2.0 | round-7 benchmark source `circuitthink` | No |
| AMS-Net (via Gallery) | <https://ams-net.github.io> ([arXiv:2405.09045](https://arxiv.org/abs/2405.09045)) | Gallery snapshot | GPL-3.0 | round-7 benchmark source `amsnet`; kept out of the repository (GPL redistribution terms) | No |
| AnalogRetriever (via Gallery) | <https://github.com/yihan-wa/AnalogRetriever> ([arXiv:2604.23195](https://arxiv.org/abs/2604.23195)) | Gallery snapshot | MIT | round-7 benchmark source `analogretriever` | No |
| AMSchem Core40 benchmark | <https://www.amschem.com/benchmark> (AMSchem, [arXiv:2611.12333](https://arxiv.org/abs/2611.12333)) | `AMSchem-core40-dataset.zip`, sha256 `0e16518d...0cc17`, downloaded 2026-11-22 | none stated | round-8 benchmark B1 (40 cases: netlist.scs, reference.png, ground_truth.geometry.ir.json); local copy in `data/external/amschem_core40/` (gitignored), not redistributed | No |
| Image2Net (via Gallery) | <https://github.com/LAD021/ci2n_datasets> ([arXiv:2508.13157](https://arxiv.org/abs/2508.13157)) | Gallery snapshot | Apache-2.0 | round-7 benchmark source `image2net` | No |

## Baselines and tools

| Component | Source | Version | License | Use | In this repository |
|---|---|---|---|---|---|
| Weave | <https://github.com/senolgulgonul/weave> | `31532c9` (2026-08-19) | no license file | Weave baseline (official CLI, Node.js) | No |
| elkjs (Eclipse Layout Kernel) | <https://github.com/kieler/elkjs> | 0.9.3 (installed with the Weave CLI) | EPL-2.0 | ELK baseline (`scripts/elk_layout.js`) | No |
| EEschematic | <https://github.com/eelab-dev/EEschematic> | `71c6c78` (2025-10-20) | MIT | EEschematic baseline, re-implemented from the official notebooks | Prompts and example images in `src/n2s/baselines/eeschematic_assets/` (with `LICENSE.EEschematic`) |
| draw.io desktop | <https://github.com/jgraph/drawio-desktop> | 31.7.0, `drawio-x86_64-31.7.0.AppImage`, SHA-256 `6a304fed85da0d3db0ba4b8dc5dad8779ff02318c56e45bcc2dd64f4ddf91645` | Apache-2.0 | headless PNG/PDF export of figures and gallery | No (147 MB; exceeds GitHub's file-size limit) |
| IEEEtran | CTAN | as shipped in `paper/` | LPPL 1.3 | paper template | Yes: `paper/IEEEtran.cls`, `paper/IEEEtran.bst` |
| virtuoso-bridge-lite | <https://github.com/Arcadia-1/virtuoso-bridge-lite> (Zhang, Li, Sun, Jie, "Virtuoso-Bridge", 2025) | `c07f3e4` (2026-11-16) | MIT, Copyright (c) 2025-2026 Zhishuai Zhang, Xintian Li, Nan Sun, Lu Jie | Reference design for the agent bridge (layering, MCP conventions, skills); code adapted with attribution headers: exact-coordinate axis solver and geometry audit (`src/n2s/exact_geometry.py`, from `virtuoso/schematic/exact_geometry.py` and `manifest.py`), partition-bijection verification and engineering-number comparison (`src/n2s/verify.py`, from `virtuoso/schematic/manifest.py`), manifest / process-map contracts and offline preflight for the Virtuoso handoff (`src/n2s/io/vb_manifest.py`, from `virtuoso/schematic/manifest.py`), MCP server conventions (`src/n2s/studio/mcp_server.py`, from `mcp_server.py`) | Adapted portions only (attribution header in each file; full MIT text in `licenses/LICENSE.virtuoso-bridge-lite`) |
| analog-canvas | <https://github.com/cascode-ai/analog-canvas> (Chen, Zhang, *Analog Canvas*, 2026) | `ab2b0ea` (MCP 0.17.118) | AGPL-3.0-only | Reference design only: drawing rules and style targets (pitch table, compactness, review checklist), agent tool and transaction semantics, batch-drawing harness design, project-file format (read by `src/n2s/io/gallery.py`), verdict taxonomy, the Weisfeiler-Lehman / Dice circuit-similarity rule behind exemplar retrieval (re-implemented in `src/n2s/topo_sim.py`), and circuit-style knowledge as a source of ideas for our house rules (`src/n2s/studio/knowledge/house_rules.md`, written in our own words with our dev statistics). No code or documentation text is copied; our implementations are independent | No |
| RNL (rich netlist) | <https://github.com/rich-netlist/rnl> | runtime 0.6.0-dev (vendored by analog-canvas) | MIT | Studied as an open drawing-in-netlist interchange (optional export, planned) | No |
| ARIS (Auto-claude-code-research-in-sleep) | <https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep> | `2132036` (2026-09-29) | MIT | research workflow (idea discovery, experiments, review loop, paper writing) | Helper tools in `.aris/tools/` |

## Python packages

Pinned versions are in `requirements.txt`.

| Package | License |
|---|---|
| OR-Tools | Apache-2.0 |
| NetworkX | BSD-3-Clause |
| NumPy | BSD-3-Clause |
| SciPy | BSD-3-Clause |
| pandas | BSD-3-Clause |
| Matplotlib | Matplotlib License (PSF-based) |
| CairoSVG | LGPL-3.0 |
| defusedxml | PSF-2.0 |
| Pillow | MIT-CMU |
| pytest | MIT |

## Retrieving the pinned repositories

```bash
mkdir -p refs && cd refs
git clone https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep.git ARIS && git -C ARIS checkout 2132036
git clone https://github.com/jitendra-bhandari/Masala-CHAI.git && git -C Masala-CHAI checkout fc61c04
git clone https://github.com/ALIGN-analoglayout/ALIGN-public.git && git -C ALIGN-public checkout 8d3cc2e
git clone https://github.com/senolgulgonul/weave.git && git -C weave checkout 31532c9
git clone https://github.com/eelab-dev/EEschematic.git && git -C EEschematic checkout 71c6c78
git clone https://github.com/mick001/Circuits-LTSpice.git && git -C Circuits-LTSpice checkout e370cfe
git clone https://github.com/xz-group/AnalogGenie.git && git -C AnalogGenie checkout efc2535
```

The Weave CLI is set up with `npm install` in `weave/cli`; elkjs is installed there as a dependency. The paths
expected by the code are listed in Section 7.4 of `README.md`.

## Redistribution note

This repository is private. Masala-CHAI, Weave and Circuits-LTSpice carry no explicit license. Before this repository,
or any artifact derived from these sources (benchmark netlists, example drawings), is published, their redistribution
terms must be clarified with the respective authors. The underlying AnalogGenie topologies are MIT-licensed.
