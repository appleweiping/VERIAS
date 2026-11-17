* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_048 VOUT 3V V1 V2 m3V
M1 VOUT net1 net4 net4 pmos
M2 net5 net1 net3 net3 pmos
M3 net1 net1 3V 3V pmos
M4 net4 net2 3V 3V pmos
M5 net3 net2 3V 3V pmos
M6 net2 net2 3V 3V pmos
M7 net3 V1 net10 net10 nmos
M8 net4 V2 net10 net10 nmos
M9 net11 net11 m3V m3V nmos
M10 net1 net11 m3V m3V nmos
M11 net10 net11 m3V m3V nmos
M12 net8 net8 m3V m3V nmos
M13 net7 net8 m3V m3V nmos
M14 net5 net5 net8 net8 nmos
M15 VOUT net5 net7 net7 nmos
I1 net2 net11 DC 0
C1 VOUT 0 cap
.ends i2n_048
.end
