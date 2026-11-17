* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_016 vss! VDD
R1 vss! net6 res
R2 net3 net1 res
R3 net1 net2 res
R4 net2 net4 res
R5 net1 vss! res
Q1 vss! vss! net3 pnp
Q2 vss! vss! net4 pnp
M1 net3 net7 VDD VDD pmos
M2 net6 net7 VDD VDD pmos
M3 net2 net7 VDD VDD pmos
X1 net3 net2 net7 OPAMP_SE
.ends i2n_016
.end
