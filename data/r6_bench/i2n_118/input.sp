* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_118 CLK_2 VDD1 VOUT1 VOUT2 CLK_3_ VDD2 CLK_1 VIN1 VIN2
M1 net2 CLK_2 VDD1 VDD1 pmos
M2 net3 CLK_2 VDD1 VDD1 pmos
M3 VOUT1 VOUT2 net1 net1 pmos
M4 VOUT2 VOUT1 net1 net1 pmos
M5 net1 CLK_3_ VDD2 VDD2 pmos
M6 net4 CLK_1 0 0 nmos
M7 net2 VIN1 net4 net4 nmos
M8 net3 VIN2 net4 net4 nmos
M9 VOUT1 net2 0 0 nmos
M10 VOUT2 net3 0 0 nmos
M11 VOUT1 VOUT2 0 0 nmos
M12 VOUT2 VOUT1 0 0 nmos
.ends i2n_118
.end
