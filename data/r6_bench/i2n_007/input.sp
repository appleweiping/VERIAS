* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_007 VDD PLUS
M1 net15 net17 net10 net10 pmos
M2 net16 net1 net10 net10 pmos
M3 net9 net9 VDD VDD pmos
M4 net4 net9 net2 net2 pmos
M5 PLUS net9 net8 net8 pmos
M6 net17 net9 net7 net7 pmos
M7 net10 net9 net6 net6 pmos
M8 net1 net9 net5 net5 pmos
M9 net8 net4 VDD VDD pmos
M10 net7 net4 VDD VDD pmos
M11 net6 net4 VDD VDD pmos
M12 net5 net4 VDD VDD pmos
M13 net2 net4 VDD VDD pmos
M14 net15 net16 0 0 nmos
M15 net16 net16 0 0 nmos
M16 0 net15 0 0 nmos
M17 net4 net15 0 0 nmos
M18 net9 net15 0 0 nmos
R1 PLUS 0 res
R2 net17 net11 res
R3 net17 0 res
R4 net1 0 res
Q1 0 0 net11 pnp
Q2 0 0 net1 pnp
.ends i2n_007
.end
