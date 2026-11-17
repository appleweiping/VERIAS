* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt amsb_easy_96 VDD VSS VIN1 VIN2 VOUT1 VOUT2 VB1
M2 VOUT2 VIN2 net017 VSS nmos
M1 VOUT1 VIN1 net017 VSS nmos
M5 net017 VB1 VSS VSS nmos
M4 VOUT2 net017 VDD VDD pmos
M3 VOUT1 net017 VDD VDD pmos
.ends amsb_easy_96
.end
