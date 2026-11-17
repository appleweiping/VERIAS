* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_030 VOUT vdd! VIN_p VIN_m
M1 VOUT net4 vdd! vdd! pmos
M2 net4 net4 vdd! vdd! pmos
M3 net4 net3 vdd! vdd! pmos
M4 net3 net4 vdd! vdd! pmos
M5 net3 net3 vdd! vdd! pmos
M6 net1 net3 vdd! vdd! pmos
M7 VOUT net1 0 0 nmos
M8 net1 net1 0 0 nmos
M9 net3 VIN_p net5 net5 nmos
M10 net4 VIN_m net5 net5 nmos
I1 net5 0 DC 0
.ends i2n_030
.end
