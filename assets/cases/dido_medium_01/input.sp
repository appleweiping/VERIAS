.subckt base_DIDO__dido_medium_01 VDD VSS Vb1 Vin1 Vb4 Vin2 Vout1 Vout2 Vb2 Vb3
M6 net15 Vb2 net11 net11 pmos
M12 Vout2 Vb4 VSS VSS nmos
M2 net21 Vin2 net24 net24 nmos
Mg_1 net11 Vb3 VDD VDD pmos
M11 Vout1 Vb4 VSS VSS nmos
M10 Vout2 net15 VDD VDD pmos
M4 net15 Vb1 net21 net21 nmos
M3 net14 Vb1 net20 net20 nmos
M1 net20 Vin1 net24 net24 nmos
Iss net24 VSS
M5 net14 Vb2 net10 net10 pmos
M7 net10 Vb3 VDD VDD pmos
Mg_2 Vout1 net14 VDD VDD pmos
.ends base_DIDO__dido_medium_01
.end
