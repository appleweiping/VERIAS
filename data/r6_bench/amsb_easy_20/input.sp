* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt amsb_easy_20 VDD VSS VIN VOUT VB
M2 VOUT VB VSS VSS nmos
M1 VDD VIN VOUT VSS nmos
RL VOUT VSS resistor
.ends amsb_easy_20
.end
