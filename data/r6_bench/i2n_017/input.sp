* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_017 vdd!
M1 net2 net1 vdd! vdd! pmos
M2 net7 net1 vdd! vdd! pmos
M3 net4 net1 vdd! vdd! pmos
R1 net4 net5 res
R2 net2 0 res
R3 net3 0 res
R4 net4 net3 res
R5 net6 0 res
R6 net7 net6 res
Q1 0 0 net5 pnp
Q2 0 0 net7 pnp
X1 net6 net3 net1 OPAMP_SE
.ends i2n_017
.end
