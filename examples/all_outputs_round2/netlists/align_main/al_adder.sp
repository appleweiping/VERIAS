* adder
MxI0_MN0 vout vbn1 xI0_n1 vgnd NMOS
MxI0_MN1 xI0_n1 vbn1 vgnd vgnd NMOS
MxI1_MP0 vout vbp1 xI1_n1 vps PMOS
MxI1_MP1 xI1_n1 vbp1 vps vps PMOS
R0 vbn1 n1 rb
C0 vin vbn1 cc
R1 vbp1 n2 rb
C1 vin vbp1 cc
R2 vps vout rl
.end
