* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt ag_41 VDD VSS VIN1 VOUT1 VB1 VB2 VB3 IB1
M1 IB1 VIN1 VDD VDD pmos4
M4 VOUT1 VB2 net07 VDD pmos4
M5 net07 VB3 VDD VDD pmos4
M2 VOUT1 VB1 IB1 VSS nmos4
.ends ag_41
.end
