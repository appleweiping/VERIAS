.subckt opamp p0 p1 p2
B_bb p0 p1 I=0
.ends opamp
.subckt base_Bandgap__Bandgap_11 VSS Vout+
XU1 Vout+ net11 net12 opamp
Q2 net13 net13 VSS npn
Q1 net11 net11 VSS npn
R2 Vout+ net12
R3 net12 net13
R1 Vout+ net11
.ends base_Bandgap__Bandgap_11
.end
