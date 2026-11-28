.subckt base_Comparator__Comparator_02 VDD VSS CLK_1 CLK_2 CLK_3 Inn Inp
Mui1 net39 CLK_3 VSS VSS nmos
M3 net42 net43 net44 net44 nmos
M1 net44 Inn net39 net39 nmos
M4 net43 net42 net48 net48 nmos
M7 net42 net43 VDD VDD pmos
M2 net48 Inp net39 net39 nmos
M6 net43 CLK_1 VDD VDD pmos
CL_1 net43 VSS
CL_2 VSS net42
M5 net42 CLK_2 VDD VDD pmos
M8 net43 net42 VDD VDD pmos
.ends base_Comparator__Comparator_02
.end
