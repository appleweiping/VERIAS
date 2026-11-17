* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_126 VSS Vout Vi2 Vi1 VDD
M1 net5 net5 VSS VSS nmos
M2 Vout net4 VSS VSS nmos
M3 net2 net5 VSS VSS nmos
M4 net4 net4 VSS VSS nmos
M5 net3 Vi2 net2 net2 nmos
M6 net1 Vi1 net2 net2 nmos
M7 net4 net1 VDD VDD pmos
M8 net1 net1 VDD VDD pmos
M9 net1 net3 VDD VDD pmos
M10 net3 net1 VDD VDD pmos
M11 Vout net3 VDD VDD pmos
M12 net3 net3 VDD VDD pmos
I1 VDD net5 DC 0
.ends i2n_126
.end
