* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_002 VDD
X1 net2 net1 net3 OPAMP_SE
M1 net2 net5 0 0 nmos
M2 net4 net3 net2 net2 nmos
V1 net1 0 DC 0
R1 VDD net4 res
.ends i2n_002
.end
