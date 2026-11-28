.subckt base_SISO__SISO_03 vdd vout1 vout2
M4 net83 net83 vout2 vout2 nmos
Iin vdd net85
M5 vout1 net83 vdd vdd pmos
M3 net88 net88 vout2 vout2 nmos
M6 net83 net88 vdd vdd pmos
M1 net88 net85 vout2 vout2 nmos
M7 net83 net88 vout2 vout2 nmos
M8 vout1 net83 vout2 vout2 nmos
M2 net88 net85 vdd vdd pmos
M9 vout1 vout1 vout2 vout2 nmos
C1 vout1 vout2
RF net85 vout1
.ends base_SISO__SISO_03
.end
