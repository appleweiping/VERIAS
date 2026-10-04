# Netlist2Schematic

Research code for automatically generating **readable, electrically exact analog schematics from SPICE netlists**
(the inverse of schematic-image → netlist extraction such as Masala-CHAI). Target venue: DAC.

Our flow, **ANCHOR**, uses an LLM only for semantic decisions (rail and port roles, functional blocks, symmetry,
signal-flow order). A CP-SAT placer and a grid router do the drawing, and every output file is re-read and checked for
graph isomorphism with the input netlist. Outputs are editable diagrams.net (draw.io) files.

**See examples first:** [`examples/`](examples/README.md) contains input netlists, ANCHOR-generated schematics
(`.drawio` + PNG) and the same circuits drawn by the Weave and ELK baselines. Aggregate results are in
[`results/RESULTS.md`](results/RESULTS.md).

Status: experiments done (code tag `freeze-v1.1`); paper in progress. Research process follows the ARIS workflow
(idea discovery → experiment bridge → auto review loop → paper writing).

## Layout
- `examples/` — example netlists and generated schematics (gallery)
- `RESEARCH_BRIEF.md` — problem statement and constraints
- `idea-stage/` — literature survey and idea reports
- `refine-logs/` — refined proposal, experiment plan, tracker
- `src/n2s/` — implementation (parser, structure recognition, LLM intent, CP-SAT placement, routing, draw.io I/O, LVS check)
- `scripts/` — experiment drivers and analysis
- `results/` — summarized results (raw runs live on the experiment server)
- `figures/` — figure generators
- `paper/` — LaTeX source (IEEE template, DAC 2027)
