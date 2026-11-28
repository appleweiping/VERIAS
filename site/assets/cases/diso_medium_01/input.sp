.subckt base_DISO__diso_medium_01 VDD VSS P1 P2 P3 Vint
M1 net17 net23 VSS VSS nmos
M2 P2 net4 net8 net8 pmos
M3 net10 P1 VDD VDD pmos
M4 net4 net4 net7 net7 pmos
M5 net4 net18 net16 net16 nmos
M10 net8 net4 VDD VDD pmos
M6 net7 net4 VDD VDD pmos
MA6 P2 net18 net17 net17 nmos
M7 net16 net23 VSS VSS nmos
M8 net16 P3 net10 net10 pmos
M9 net17 Vint net10 net10 pmos
.ends base_DISO__diso_medium_01
.end
