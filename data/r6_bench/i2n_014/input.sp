* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_014 VDD
R1 net4 0 res
R2 net5 net4 res
M1 net3 net1 VDD VDD pmos
M2 net1 net1 VDD VDD pmos
Q1 net3 net3 net4 npn
Q2 net1 net3 net5 npn
.ends i2n_014
.end
