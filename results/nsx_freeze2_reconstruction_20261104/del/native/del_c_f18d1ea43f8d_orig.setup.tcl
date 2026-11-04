# round 7 (generality follow-up): simulation-only MOS properties carried by one netlist only
source {/tmp/n2s_netgen_setup/generic_bound.tcl}
property "-circuit1 sky130_fd_pr__nfet_01v8" delete ad as mult nrd nrs pd ps sa sb sd
property "-circuit1 sky130_fd_pr__nfet_03v3_nvt" delete ad as mult nrd nrs pd ps sa sb sd
property "-circuit1 sky130_fd_pr__pfet_01v8" delete ad as mult nrd nrs pd ps sa sb sd
property "-circuit1 sky130_fd_pr__pfet_01v8_hvt" delete ad as mult nrd nrs pd ps sa sb sd
