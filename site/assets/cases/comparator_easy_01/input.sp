.subckt base_Comparator__comparator_easy_01 VSS P1 P2 P3 Vin Vout_1 Vout_2 Vramp clk
M3 net16 Vout_2 net20 net20 nmos
M1 net20 Vin VSS VSS nmos
M4 net17 P1 net19 net19 nmos
M2 net19 Vramp VSS VSS nmos
M7 P1 Vout_1 net1 net1 pmos
M5 P1 P2 net16 net16 nmos
Mg_1 P1 Vout_2 net1 net1 pmos
M6 Vout_2 P3 net17 net17 nmos
M10 Vout_2 P1 net1 net1 pmos
Mg_2 Vout_2 clk net1 net1 pmos
.ends base_Comparator__comparator_easy_01
.end
