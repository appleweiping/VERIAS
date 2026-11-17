* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_093 INP OUT VCC INN
M1 net22 INP net12 net12 pmos
M2 0 net22 OUT OUT pmos
M3 OUT net9 VCC VCC pmos
M4 net12 net9 VCC VCC pmos
M5 net9 net9 VCC VCC pmos
M6 net11 INN net12 net12 pmos
M7 net11 net11 0 0 nmos
M8 net7 net7 0 0 nmos
M9 net22 net11 0 0 nmos
R1 net9 net7 res
C1 net22 OUT cap
.ends i2n_093
.end
