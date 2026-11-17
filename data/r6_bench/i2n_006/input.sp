* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_006 VDD
X1 net5 net2 net8 OPAMP_SE
M1 net2 net8 VDD VDD pmos
M2 net6 net8 VDD VDD pmos
M3 net5 net8 VDD VDD pmos
R1 net6 0 res
R2 net6 net7 res
R3 net4 net5 res
Q1 net7 0 0 npn
Q2 net2 0 0 npn
Q3 net4 0 0 npn
.ends i2n_006
.end
