.subckt opamp_2 p0 p1
B_bb p0 p1 I=0
.ends opamp_2
.subckt opamp_3 p0 p1 p2
B_bb p0 p1 I=0
.ends opamp_3
.subckt opamp_6 p0 p1 p2 p3 p4 p5
B_bb p0 p1 I=0
.ends opamp_6
.subckt base_LDO__LDO_07 VDD VSS Vout Vref
Mp1 Vout net49 VDD VDD pmos
Mp2 Vout net50 VDD VDD pmos
XU1 net50 Vref net51 net53 net54 VDD opamp_6
XGmf net49 net53 opamp_2
Il Vout VSS
C1 net49 net56
Rf2 net54 VSS
Rf1 Vout net54
R3 net56 Vout
Cp Vout VSS
Cq net53 net49
Cc net51 Vout
XU2 net49 VDD net50 opamp_3
.ends base_LDO__LDO_07
.end
