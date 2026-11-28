.subckt base_DIDO__dido_medium_03 VDD VSS P1 P2 P3 P4 Vbias2 Vin_1 Vin_2
M1 Yout Vin_1 net20 net20 nmos
Mg net5 P2 VDD VDD pmos
M2 net32 P3 VSS VSS nmos
M3 net20 P4 VSS VSS nmos
M4 net33 P3 VSS VSS nmos
M5 Yout P2 VDD VDD pmos
M6 net5 Vin_2 net20 net20 nmos
MVout net17 Vbias2 Yout Yout pmos
M7 net16 Vbias2 net5 net5 pmos
Ms net16 P1 net32 net32 nmos
MA net17 P1 net33 net33 nmos
C_1 net16 VSS
C_2 net17 VSS
.ends base_DIDO__dido_medium_03
.end
