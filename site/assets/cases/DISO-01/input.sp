.subckt base_DISO__DISO_01 VDD VSS Vin1 Vin2 Vout
ISS net_2 VSS
M4 Vout net42 VDD VDD pmos
M1 net42 Vin1 net_2 net_2 nmos
CL VSS Vout
M2 Vout Vin2 net_2 net_2 nmos
M3 net42 net42 VDD VDD pmos
.ends base_DISO__DISO_01
.end
