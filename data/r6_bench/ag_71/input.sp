* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt ag_71 VDD VSS VIN1 VIN2 VOUT1 VOUT2 IB1
M1 VOUT2 VIN2 IB1 VSS nmos4
M0 VOUT1 VIN1 IB1 VSS nmos4
R1 VDD VOUT2 resistor
R0 VDD VOUT1 resistor
.ends ag_71
.end
