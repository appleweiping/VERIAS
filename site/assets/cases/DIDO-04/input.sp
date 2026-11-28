.subckt base_DIDO__DIDO_04 VDD VSS P1 Vin Vout1 Vout2
Iss net101 VSS
M1 Vout1 Vin net101 net101 nmos
M2 Vout2 P1 net101 net101 nmos
M4 Vout2 Vout2 VDD VDD pmos
M3 Vout1 Vout1 VDD VDD pmos
.ends base_DIDO__DIDO_04
.end
