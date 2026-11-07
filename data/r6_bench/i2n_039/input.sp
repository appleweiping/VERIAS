* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_039 VDD VDD1
M1 net8 net7 VDD VDD pmos
M2 net8 net14 VDD VDD pmos
M3 net5 net14 VDD VDD pmos
M4 net9 net9 VDD VDD pmos
M5 net3 net5 net2 net2 pmos
M6 net4 net6 net2 net2 pmos
M7 net1 net1 VDD VDD pmos
M8 net7 net1 VDD VDD pmos
M9 net2 net9 VDD VDD pmos
M10 net11 net7 VDD VDD pmos
M11 net14 net7 VDD VDD pmos
M12 net13 net7 VDD VDD pmos
R1 net6 net15 res
R2 net11 net12 res
R3 net12 net5 res
R4 net13 net6 res
Q1 0 0 net5 pnp
Q2 0 0 net15 pnp
M13 net1 net3 0 0 nmos
M14 net3 net3 0 0 nmos
M15 net4 net4 0 0 nmos
M16 net7 net4 0 0 nmos
M17 net9 net8 0 0 nmos
M18 net8 net8 0 0 nmos
M19 net14 VDD1 0 0 nmos
C1 net7 net6 cap
.ends i2n_039
.end
