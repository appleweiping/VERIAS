.subckt base_Comparator__Comparator_07 VDD VSS CLK CLK_1 CLK_2 P1 Vin1 Vin2 Vout1 Vout2
M1 Vout2 Vout1 VSS VSS nmos
M2 Vout1 Vout2 VSS VSS nmos
M3 Vout1 CLK_1 VSS VSS nmos
M4 net71 CLK VDD VDD pmos
M5 net71 Vin1 net76 net76 nmos
M6 Vout2 P1 VSS VSS nmos
M7 net78 Vin2 net76 net76 nmos
CF_1 VSS net78
M8 net78 CLK VDD VDD pmos
M9 net82 Vout1 VDD VDD pmos
CF_2 net71 VSS
M10 net84 Vout2 VDD VDD pmos
M11 Vout1 net71 net84 net84 pmos
M12 Vout2 net78 net82 net82 pmos
M13 net76 CLK_2 VSS VSS nmos
.ends base_Comparator__Comparator_07
.end
