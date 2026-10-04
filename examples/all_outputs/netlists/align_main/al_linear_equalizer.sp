* linear_equalizer
MxI0_MN0 vout_ctle2 vin2 xI0_n1 vgnd NMOS
MxI0_MN1 xI0_n1 vin2 net8 vgnd NMOS
MxI1_MN0 vout_ctle1 vin1 xI1_n1 vgnd NMOS
MxI1_MN1 xI1_n1 vin1 net5 vgnd NMOS
MxI4_MN0 vmirror_ctle vmirror_ctle xI4_n1 vgnd NMOS
MxI4_MN1 xI4_n1 vmirror_ctle vgnd vgnd NMOS
MxI3_MN0 net5 vmirror_ctle xI3_n1 vgnd NMOS
MxI3_MN1 xI3_n1 vmirror_ctle vgnd vgnd NMOS
MxI2_MN0 net8 vmirror_ctle xI2_n1 vgnd NMOS
MxI2_MN1 xI2_n1 vmirror_ctle vgnd vgnd NMOS
R1 vps vout_ctle2 resistor
R0 vps vout_ctle1 resistor
C4 net021 net8 capacitor
C3 net5 net022 capacitor
R4 net5 net016 resistor
R3 net015 net8 resistor
MN9 net021 s3_ctle net022 vgnd NMOS
MN6 net015 s0_ctle net016 vgnd NMOS
.end
