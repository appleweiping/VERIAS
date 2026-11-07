* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_046 VDD V1P latch VIN
M1 net6 net2 VDD VDD pmos
M2 net4 net2 VDD VDD pmos
M3 net3 net1 VDD VDD pmos
M4 VDD net1 net8 net8 pmos
M5 net4 net3 VDD VDD pmos
M6 net3 net4 VDD VDD pmos
M7 net8 V1P net7 net7 nmos
M8 net7 latch 0 0 nmos
M9 net6 VIN net7 net7 nmos
M10 net3 net4 net8 net8 nmos
M11 net4 net3 net6 net6 nmos
.ends i2n_046
.end
