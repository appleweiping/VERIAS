.subckt opamp p0 p1 p2
B_bb p0 p1 I=0
.ends opamp
.subckt base_Bandgap__Bandgap_07 VSS Vref
XU1 Vref net12 net13 opamp
Q2 net14 net14 VSS npn
Q1 net13 net13 VSS npn
R1 Vref net13
R2 Vref net12
R3 net12 net14
.ends base_Bandgap__Bandgap_07
.end
