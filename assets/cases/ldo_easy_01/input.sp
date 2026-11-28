.subckt opamp p0 p1 p2
B_bb p0 p1 I=0
.ends opamp
.subckt base_LDO__ldo_easy_01 VDD VSS IBIAS VREF Vour
M3 IBIAS IBIAS VSS VSS nmos
M4 net2 IBIAS VSS VSS nmos
M1 net2 net2 VDD VDD pmos
MP Vour net3 VDD VDD pmos
M2 net3 net2 VDD VDD pmos
MO VSS net6 net3 net3 pmos
XU1 net6 VREF net9 opamp
R1 Vour net9
R2 net9 VSS
.ends base_LDO__ldo_easy_01
.end
