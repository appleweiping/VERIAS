* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_059 Vo VDD VBIAS VSS Vi_n Vi_p
M1 Vo net2 VDD VDD pmos
M2 net2 net1 VDD VDD pmos
M3 net1 net1 VDD VDD pmos
M4 Vo VBIAS VSS VSS nmos
M5 net3 VBIAS VSS VSS nmos
M6 net2 Vi_n net3 net3 nmos
M7 net1 Vi_p net3 net3 nmos
C1 net2 net4 cap
R1 net4 Vo res
.ends i2n_059
.end
