# Netlist2Schematic

Research code for automatically generating **readable, electrically exact analog schematics from SPICE netlists**
(the inverse of schematic-image → netlist extraction such as Masala-CHAI). Target venue: DAC.

Status: work in progress (project started 2026-10-02). Research process follows the ARIS workflow
(idea discovery → experiment bridge → auto review loop → paper writing).

## Layout
- `RESEARCH_BRIEF.md` — problem statement and constraints
- `idea-stage/` — literature survey and idea reports
- `refine-logs/` — refined proposal, experiment plan, tracker
- `src/` — implementation
- `scripts/` — experiment drivers
- `results/` — summarized results (raw runs live on the experiment server)
- `paper/` — LaTeX source (ACM sigconf)
