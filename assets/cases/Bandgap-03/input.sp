.subckt opamp p0 p1 p2
B_bb p0 p1 I=0
.ends opamp
.subckt base_Bandgap__Bandgap_03 VDD VSS Vref
M1 VDD net23 Vref Vref nmos
M4 net23 net23 net25 net25 nmos
M2 VDD net_amp_out Vref Vref nmos
XU1 net_amp_out net27 net26 opamp
M3 net25 net25 VSS VSS nmos
M6 net29 VSS VDD VDD pmos
M5 net23 VSS net29 net29 pmos
Q1 net26 net26 VSS npn
Q2 net31 net31 VSS npn
R1 Vref net26
R2 Vref net27
R3 net27 net31
.ends base_Bandgap__Bandgap_03
.end
