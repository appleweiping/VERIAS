* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt ag_585 VDD VSS VIN1 VIN2
L0 VDD net5 inductor
M1 net5 VIN2 VSS VSS nmos4
M0 net5 VIN1 VSS VSS nmos4
C0 net5 net9 capacitor
R0 net9 VSS resistor
.ends ag_585
.end
