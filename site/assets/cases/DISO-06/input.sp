.subckt base_DISO__DISO_06 VDD VSS Vbias Vin1 Vin2 Vout
M2 net88 Vin2 net33 net33 nmos
M6 Vout Vbias VSS VSS nmos
M7 Vout net88 VDD VDD pmos
M3 net38 net38 VDD VDD pmos
M1 net38 Vin1 net33 net33 nmos
CL Vout VSS
M4 net88 net38 VDD VDD pmos
M5 net33 Vbias VSS VSS nmos
Cm net88 Vout
R1 Vout VSS
.ends base_DISO__DISO_06
.end
