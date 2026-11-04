# Round 5 continuation specification

Base commit: `3e9bdd54d6757851122bb9365990a87f4333b502`.

Continue the existing ALIGN netlist-to-schematic framework from verified Claude artifacts.
Preserve the original 39 official source pairs and existing experiment evidence.
First fix false-positive validation and selected/exported artifact inconsistency,
then extend supported real inputs and produce a plain three-column review deck:
source netlist, generated drawing, official source drawing.

Simulation checks use actual ngspice with explicit model/testbench provenance;
generic models establish bounded structural simulation consistency, not PDK signoff.
Official-image fidelity and numerical agreement are distinct obligations.

Outputs: cause-level fixes with regression tests; per-pair input decisions and
electrical/visual/simulation status; reproducible experiment commands and result files;
new PPT retaining all 39 original cases, plus only legitimately sourced additions.
Writing and new baseline campaigns are out of scope.

Success requires the accumulated regression suite, actual artifact readback,
nonempty finite requested simulations, mutation rejection and a complete status for
every retained pair. A skipped or unsupported case cannot become a passing case.
Semantic review uses fresh sol/astra agents as requested and remains same-family
provisional under ARIS; no universal defect-free or formal PDK claim is made.
