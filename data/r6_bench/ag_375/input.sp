* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt ag_375 VDD VSS VOUT1 VB1
M1 VOUT1 VB1 VDD VDD pmos4
M0 net02 VB1 VDD VDD pmos4
Q1 VSS net02 VOUT1 0 pnp
Q0 VSS VSS net02 0 pnp
.ends ag_375
.end
