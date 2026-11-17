* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt ag_578 VDD VSS VIN1
R0 net6 VSS resistor
L0 VDD net4 inductor
M0 net4 VIN1 VSS VSS nmos4
C0 net4 net6 capacitor
.ends ag_578
.end
