* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_108 VCC VREF
M1 net6 net22 VCC VCC pmos
M2 net1 net2 VCC net22 pmos
M3 net4 net2 VCC VCC pmos
M4 net5 net2 VCC VCC pmos
R1 net6 0 res
R2 VREF net6 res
R3 net1 VREF res
R4 net5 net3 res
X1 net4 net5 net2 OPAMP_SE
Q1 net1 net1 0 npn
Q2 net3 net3 0 npn
Q3 net4 net4 0 npn
.ends i2n_108
.end
