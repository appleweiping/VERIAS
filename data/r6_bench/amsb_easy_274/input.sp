* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt amsb_easy_274 VDD VSS VIN VOUT VB
M1 net5 VIN net1 VSS nmos
RD2 VOUT VSS resistor
RS1 net1 VSS resistor
RF net1 VOUT resistor
M3 VOUT net5 VDD VDD pmos
M2 net5 VB VDD VDD pmos
.ends amsb_easy_274
.end
