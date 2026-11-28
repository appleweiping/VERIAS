.subckt box p0 p1 p2
B_bb p0 p1 I=0
.ends box
.subckt resistor2_ p0 p1 p2
B_bb p0 p1 I=0
.ends resistor2_
.subckt base_LDO__ldo_medium_04 NM6 P1 VREF Vour
MPMO net2 net2 P1 P1 pmos
MVG net10 net4 P1 P1 pmos
M1 net10 net6 P1 P1 pmos
MPM1 net30 VREF net8 net8 pmos
MP Vour net4 P1 P1 pmos
MVFB net6 net12 P1 P1 pmos
MPM4 net4 net4 P1 P1 pmos
MNM8 net31 net31 NM6 NM6 nmos
MPM2 net31 net26 net8 net8 pmos
MPM5 net8 net2 P1 P1 pmos
MVA_1 NM6 net6 net4 net4 pmos
MPM3 net12 net12 P1 P1 pmos
MNM7 net30 net30 NM6 NM6 nmos
MNM9 net6 net31 NM6 NM6 nmos
MVA_2 net12 net30 NM6 NM6 nmos
RFBI Vour net26
IB net2 NM6
CSRE net6 net10
CM net30 Vour
XVB net26 NM6 net40 box
XRFB2 net40 net26 NM6 resistor2_
XSRE_block net4 net30 net31 box
.ends base_LDO__ldo_medium_04
.end
