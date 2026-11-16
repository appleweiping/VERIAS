* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_094 OUT VDD VIP VIN
C1 net25 OUT cap
M1 OUT net18 0 0 nmos
M2 net18 net15 0 0 nmos
M3 net15 net15 0 0 nmos
M4 net13 net7 0 0 nmos
M5 net9 net13 0 0 nmos
M6 net9 net7 0 0 nmos
M7 net7 net7 0 0 nmos
M8 OUT net9 VDD VDD pmos
M9 net16 net9 VDD VDD pmos
M10 net18 VIP net16 net16 pmos
M11 net15 VIN net16 net16 pmos
M12 net14 net14 VDD VDD pmos
M13 net7 net9 net26 net26 pmos
M14 net9 net9 VDD VDD pmos
R1 net18 net25 res
R2 net14 net13 res
R3 VDD net26 res
.ends i2n_094
.end
