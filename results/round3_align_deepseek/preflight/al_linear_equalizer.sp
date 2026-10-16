* cell_8beaa173
*n2s:version 1
*n2s:map inst M.xI0.MN0 xI0/MN0
*n2s:map inst M.xI0.MN1 xI0/MN1
*n2s:map inst M.xI1.MN0 xI1/MN0
*n2s:map inst M.xI1.MN1 xI1/MN1
*n2s:map inst M.xI2.MN0 xI2/MN0
*n2s:map inst M.xI2.MN1 xI2/MN1
*n2s:map inst M.xI3.MN0 xI3/MN0
*n2s:map inst M.xI3.MN1 xI3/MN1
*n2s:map inst M.xI4.MN0 xI4/MN0
*n2s:map inst M.xI4.MN1 xI4/MN1
**.subckt n2s_top vmirror_ctle s0_ctle s3_ctle vin1 vin2 vout_ctle1 vout_ctle2 vps vgnd
.param csw=3464n
.param nfpf_cm=6
.param nfpf_dp=4
.param nfpf_sw=4
.param rl=800
.param rsw=100
.param p1=2
M.xI0.MN0 vout_ctle2 vin2 xI0/n1 vgnd nfet l=0.014u nfin=12 nf=4
M.xI0.MN1 xI0/n1 vin2 net8 vgnd nfet l=0.014u nfin=12 nf=4
M.xI1.MN0 vout_ctle1 vin1 xI1/n1 vgnd nfet l=0.014u nfin=12 nf=4
M.xI1.MN1 xI1/n1 vin1 net5 vgnd nfet l=0.014u nfin=12 nf=4
M.xI4.MN0 vmirror_ctle vmirror_ctle xI4/n1 vgnd nfet l=0.014u nfin=12 nf=6
M.xI4.MN1 xI4/n1 vmirror_ctle vgnd vgnd nfet l=0.014u nfin=12 nf=6
M.xI3.MN0 net5 vmirror_ctle xI3/n1 vgnd nfet l=0.014u nfin=12 nf=6
M.xI3.MN1 xI3/n1 vmirror_ctle vgnd vgnd nfet l=0.014u nfin=12 nf=6
M.xI2.MN0 net8 vmirror_ctle xI2/n1 vgnd nfet l=0.014u nfin=12 nf=6
M.xI2.MN1 xI2/n1 vmirror_ctle vgnd vgnd nfet l=0.014u nfin=12 nf=6
R1 vps vout_ctle2 r=800
R0 vps vout_ctle1 r=800
C4 net021 net8 w=0.000003464 l=0.000003464
C3 net5 net022 w=0.000003464 l=0.000003464
R4 net5 net016 r=100
R3 net015 net8 r=100
MN9 net021 s3_ctle net022 vgnd nfet l=0.014u nfin=12 nf=4
MN6 net015 s0_ctle net016 vgnd nfet l=0.014u nfin=12 nf=4
.end