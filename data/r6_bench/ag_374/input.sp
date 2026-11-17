* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt ag_374 VDD VSS VOUT1 VOUT2
R3 VDD VOUT2 resistor
R2 VOUT2 net03 resistor
R0 VDD VOUT1 resistor
Q1 net03 net03 VSS 0 npn
Q0 VOUT1 VOUT1 VSS 0 npn
.ends ag_374
.end
