* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt ag_303 VDD VSS VIN1 VOUT1 VB1 IB1 IB2
M0 IB2 VB1 IB1 VSS nmos4
M1 net012 VIN1 VSS VSS nmos4
M4 VOUT1 IB2 net012 VSS nmos4
R0 VDD VOUT1 resistor
M3 IB1 net012 VDD VDD pmos4
.ends ag_303
.end
