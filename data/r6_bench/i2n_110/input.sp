* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_110 VDD vref
M1 net1 net1 0 0 nmos
M2 VDD net1 net1 net1 nmos
M3 vref net3 VDD VDD pmos
Q1 net4 vref net4 npn
R1 net5 0 res
R2 net4 net5 res
X1 net1 net5 net3 OPAMP_SE
.ends i2n_110
.end
