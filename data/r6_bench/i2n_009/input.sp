* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_009 VDD
M1 net4 net3 VDD VDD pmos
M2 net10 net2 VDD VDD pmos
M3 net7 net2 VDD VDD pmos
M4 net6 net2 VDD VDD pmos
M5 net5 net2 VDD VDD pmos
M6 net4 net2 VDD VDD pmos
M7 net3 net2 VDD VDD pmos
X1 net4 net5 net2 OPAMP_SE
C1 net9 0 cap
C2 net2 VDD cap
M8 net7 net7 net9 net9 nmos
M9 net9 net7 net8 net8 nmos
M10 net6 net6 net8 net8 nmos
M11 net8 net6 net14 net14 nmos
M12 net12 net12 0 0 nmos
M13 net11 net11 net12 net12 nmos
M14 net13 net13 net11 net11 nmos
M15 net3 net2 net13 net13 nmos
Q1 0 0 net4 pnp
R1 net14 0 res
R2 net5 0 res
.ends i2n_009
.end
