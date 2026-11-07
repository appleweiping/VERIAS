* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt amsb_easy_14 VDD VSS VIN VOUT
M1 VOUT VIN net2 VSS nmos
M2 VSS VSS net2 VDD pmos
R0 VDD VOUT resistor
.ends amsb_easy_14
.end
