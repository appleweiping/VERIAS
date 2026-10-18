.subckt sub1 n1 n2 n3 n4 n5 n6 n7 n8 n9 n10 vgnd
.param nfpf_sw=12 nfpf_cm=12 nfpf_dp=12 rl=400

M1 n1 n1 vgnd vgnd nfet nfin=nfpf_cm m=1 nf=6
M2 n11 n1 vgnd vgnd nfet nfin=nfpf_cm m=1 nf=6
M3 n9 n7 n12 vgnd nfet nfin=nfpf_dp m=1 nf=4
M4 n8 n6 n12 vgnd nfet nfin=nfpf_dp nf=4
M5 n12 n2 n11 vgnd nfet l=0.014u nfin=nfpf_sw nf=6
M6 n13 n3 n14 vgnd nfet l=0.014u nfin=nfpf_sw nf=6
M7 n14 n1 vgnd vgnd nfet nfin=nfpf_cm nf=6
M8 n9 n7 n13 vgnd nfet nfin=nfpf_dp nf=4
M9 n8 n6 n13 vgnd nfet nfin=nfpf_dp nf=4
M10 n15 n4 n16 vgnd nfet l=0.014u nfin=nfpf_sw nf=6
M11 n16 n1 vgnd vgnd nfet nfin=nfpf_cm nf=6
M12 n9 n7 n15 vgnd nfet nfin=nfpf_dp nf=4
M13 n8 n6 n15 vgnd nfet nfin=nfpf_dp nf=4
M14 n17 n5 n18 vgnd nfet l=0.014u nfin=nfpf_sw nf=6
M15 n18 n1 vgnd vgnd nfet nfin=nfpf_cm nf=6
M16 n9 n7 n17 vgnd nfet nfin=nfpf_dp nf=4
M17 n8 n6 n17 vgnd nfet nfin=nfpf_dp nf=4
R1 n10 n9 rl
R2 n10 n8 rl
.ends sub1
