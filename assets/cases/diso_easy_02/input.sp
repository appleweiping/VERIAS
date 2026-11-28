.subckt base_DISO__diso_easy_02 VDD VSS Vin Vout
M1 MIRROR Vin net10 net10 nmos
M4 Vout MIRROR VDD VDD pmos
M3 MIRROR MIRROR VDD VDD pmos
Iss net10 VSS
M2 Vout Vout net10 net10 nmos
.ends base_DISO__diso_easy_02
.end
