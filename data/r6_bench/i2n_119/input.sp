* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_119 VOUT VINP VINN VDD
M1 VOUT net4 0 0 nmos
M2 net4 net3 0 0 nmos
M3 net3 net3 0 0 nmos
M4 net1 net1 0 0 nmos
M5 net2 net1 0 0 nmos
M6 net4 VINP net5 net5 pmos
M7 net3 VINN net5 net5 pmos
M8 VOUT net2 VDD VDD pmos
M9 net5 net2 VDD VDD pmos
M10 net2 net2 VDD VDD pmos
I1 VDD net1 DC 0
C1 net4 net6 cap
R1 net6 VOUT res
.ends i2n_119
.end
