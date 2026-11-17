* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt ag_583 VDD VSS VIN1
M1 net4 VIN1 VSS VSS nmos4
M0 net6 net4 VSS VSS nmos4
CL1 VDD net4 capacitor
CL0 VDD net6 capacitor
R0 net6 VSS resistor
.ends ag_583
.end
