* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_043 Vref VDD
M1 Vref net1 VDD VDD pmos
M2 net5 net1 VDD VDD pmos
Q1 0 0 net3 pnp
Q2 0 0 net2 pnp
X1 net3 net4 net1 OPAMP_SE
R1 net4 net2 res
R2 net6 net3 res
R3 Vref net6 res
R4 net5 net4 res
.ends i2n_043
.end
