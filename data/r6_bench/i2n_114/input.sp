* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_114 VDD vref
M1 net3 net2 VDD VDD pmos
M2 net1 net2 VDD VDD pmos
M3 vref net2 VDD VDD pmos
Q1 net4 net4 0 npn
Q2 net3 net3 0 npn
R1 net3 0 res
R2 net1 net4 res
R3 net1 0 res
R4 vref 0 res
X1 net3 net1 net2 OPAMP_SE
.ends i2n_114
.end
