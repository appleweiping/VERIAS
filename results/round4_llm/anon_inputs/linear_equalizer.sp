.subckt sub1 n1 n2 n3 n4
.param p1=2
M1 n1 n2 n5 n4 nfet l=0.014u nfin=12 nf=p1
M2 n5 n2 n3 n4 nfet l=0.014u nfin=12 nf=p1
.ends sub1

.subckt sub2 n6 n7 n8 n9 n10 n11 n12 n13 vgnd
.param nfpf_cm=6 nfpf_dp=4 nfpf_sw=4 Rsw=100 Csw=3464n rl=800

X1 n12 n10 n14 vgnd sub1 p1=nfpf_dp
X2 n11 n9 n15 vgnd sub1 p1=nfpf_dp
X3 n6 n6 vgnd vgnd sub1 p1=nfpf_cm
X4 n15 n6 vgnd vgnd sub1 p1=nfpf_cm
X5 n14 n6 vgnd vgnd sub1 p1=nfpf_cm
R1 n13 n12 resistor r=rl
R2 n13 n11 resistor r=rl
C1 n16 n14 capacitor w=Csw l=Csw
C2 n15 n17 capacitor w=Csw l=Csw
R3 n15 n18 resistor r=Rsw
R4 n19 n14 resistor r=Rsw
M3 n16 n8 n17 vgnd nfet l=0.014u nfin=12 nf=nfpf_sw
M4 n19 n7 n18 vgnd nfet l=0.014u nfin=12 nf=nfpf_sw
.ends sub2
