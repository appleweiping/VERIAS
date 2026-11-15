* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt ag_106 VDD VSS IOUT1 IOUT2
M2 net07 net07 VSS VSS nmos4
M1 IOUT1 net07 VSS VSS nmos4
M4 IOUT2 net07 net19 VSS nmos4
M5 net19 net07 VSS VSS nmos4
M3 IOUT1 net07 VSS VSS nmos4
R0 VDD net07 resistor
.ends ag_106
.end
