* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_025 vdd!
M1 net1 net1 vdd! vdd! pmos
M2 net2 net8 vdd! vdd! pmos
M3 net9 net8 vdd! vdd! pmos
M4 net7 net8 vdd! vdd! pmos
M5 net8 net1 0 0 nmos
M6 net1 net2 0 0 nmos
R1 net2 net3 res
R2 net6 net5 res
R3 net9 net4 res
R4 net7 net6 res
Q1 0 0 net3 pnp
Q2 0 0 net4 pnp
Q3 0 0 net5 pnp
C1 vdd! net8 cap
X1 net4 net6 net8 OPAMP_SE
.ends i2n_025
.end
