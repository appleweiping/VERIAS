* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_042 VDD Vo Vin_m Vin_p
M1 net1 net1 net2 net2 pmos
M2 net2 net2 net6 net6 pmos
M3 net6 net6 VDD VDD pmos
M4 Vo net7 VDD VDD pmos
M5 net7 net4 VDD VDD pmos
M6 net3 net4 VDD VDD pmos
M7 net4 net4 VDD VDD pmos
M8 net1 net1 0 0 nmos
M9 net3 net2 net5 net5 nmos
M10 net1 net1 0 0 nmos
M11 net4 Vin_m net8 net8 nmos
M12 Vo net1 0 0 nmos
M13 net3 net1 0 0 nmos
M14 net8 net1 0 0 nmos
M15 net7 Vin_p net8 net8 nmos
V1 VDD net1 DC 0
C1 net5 Vo cap
.ends i2n_042
.end
