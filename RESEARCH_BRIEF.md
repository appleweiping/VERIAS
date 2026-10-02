# Research Brief — Netlist → Analog Schematic Generation

## Problem Statement
Analog design knowledge lives in two representations: textual SPICE netlists (what simulators,
LLM generators such as AnalogCoder/AnalogGenie, and layout tools consume) and schematic diagrams
(what humans read, review, and teach from). Masala-CHAI (arXiv 2411.14299) and AMSNet automate the
direction *schematic image → netlist*. The inverse direction — *netlist → readable, convention-following
schematic* — is unsolved in practice: LLM-generated or extracted netlists cannot be reviewed by designers
without a drawing, and generic graph-drawing tools (Graphviz, ELK/netlistsvg) ignore analog conventions
(VDD on top, GND at bottom, PMOS above NMOS, left-to-right signal flow, mirror-symmetric differential halves,
current-mirror alignment). Pure LLM drawing (emit coordinates / draw.io XML / CircuiTikZ directly) is known to
break connectivity and produce overlaps as circuits grow.

We want a system that, given a SPICE netlist, produces an **electrically exact** (connectivity-isomorphic) and
**human-readable** schematic, as an *editable* diagrams.net (draw.io) file plus PNG/SVG, scaling from textbook
circuits (≤15 devices) to realistic analog blocks (30–300 devices).

## Background
- Field: EDA / AI for analog design. Sub-area: LLM agents for circuit representation conversion.
- Reference (inverse task): Masala-CHAI (YOLOv8 detection + Deep-Hough nets + prompt tuning + verification loop;
  GED-based similarity; ~2.1k→7.5k textbook schematics; fine-tuning study). Repo: jitendra-bhandari/Masala-CHAI.
- Tooling: diagrams.net (draw.io) electrical stencils for output; mentor suggested muse.ai (to be evaluated).

## Constraints
- Compute: shared server (2× RTX A6000, partly occupied by other users; 40 CPU cores; ~27 GB free disk on
  /media/lenovo/data2; no GitHub/HF access from server; PyPI/conda via mirrors). LLM APIs via an
  OpenAI-compatible endpoint (Claude Opus 5.5/Fable 5.1/Sonnet 5/Haiku 4.5, GPT-6-astra, Grok 4.6) + DeepSeek.
- Timeline: submission-ready DAC paper (ACM sigconf, DAC page limits).
- Target venue: DAC (Research track, AI for EDA / analog design automation).
- Process: ARIS (Auto-claude-code-research-in-sleep) workflow; executor = Claude Opus 5.5, reviewer = Claude Fable 5.1.

## What I'm Looking For
- [x] New research direction: netlist → schematic generation, matching/exceeding Masala-CHAI in scale & rigor.

## Domain Knowledge
- Readability of analog schematics is governed by strong conventions; functional blocks (diff pair, mirror,
  cascode, tail source, loads, compensation) determine placement. LLMs recognize these semantically but are
  weak at precise geometry; solvers are good at geometry but blind to semantics → hybrid is promising.
- Correctness must be verifiable without humans: re-extract connectivity from the produced drawing and check
  graph isomorphism with the input netlist (stronger than Masala-CHAI's GED similarity).
- Closing the loop with Masala-CHAI-style readers (image → netlist) gives a "cycle-consistency" readability test,
  and generated (image, netlist) pairs are free training data for the inverse task.

## Non-Goals
- Sizing/optimization of circuits; layout (GDSII) generation; digital gate-level schematic drawing.

## Existing Results
- None yet (project start 2026-10-02).
