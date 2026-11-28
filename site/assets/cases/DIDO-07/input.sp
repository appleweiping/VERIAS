.subckt base_DIDO__DIDO_07 VDD VSS Vcmc Vi1 Vi2 Vo1 Vo2 VBIAS
M1 Vo1 Vi1 net139 net139 nmos
M2 Vo2 Vi2 net139 net139 nmos
M5 net139 Vcmc VSS VSS nmos
M4 Vo2 VBIAS VDD VDD pmos
M3 Vo1 VBIAS VDD VDD pmos
.ends base_DIDO__DIDO_07
.end
