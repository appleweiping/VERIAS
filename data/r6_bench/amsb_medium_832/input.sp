* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt amsb_medium_832 VDD VSS VIN VOUT
Q3 VDD net8 VOUT 0 npn
Q1 net8 net17 net7 0 npn
Q2 net17 net17 net16 0 npn
M1 net7 VIN VSS VSS nmos
M2 net16 net16 VSS VSS nmos
RL4 VIN VOUT resistor
RL3 VOUT VSS resistor
RL1 VDD net7 resistor
RL5 VDD net17 resistor
RL2 VDD net8 resistor
.ends amsb_medium_832
.end
