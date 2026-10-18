.subckt sub1 n1 n2 n3 n4 n5 n6 n7 vss vdd
M1 n7 n2 n8 vss nmos_rvt w=27e-9 l=20e-9 nfin=12 nf=2
M2 n3 n2 n9 vss nmos_rvt w=27e-9 l=20e-9 nfin=12 nf=2
M3 n10 n5 n11 vss nmos_rvt w=27e-9 l=20e-9 nfin=8 nf=4
M4 n11 n1 vss vss nmos_rvt w=27e-9 l=20e-9 nfin=8 nf=2
M5 n12 n6 n11 vss nmos_rvt w=27e-9 l=20e-9 nfin=8 nf=4
M6 n1 n1 vss vss nmos_rvt w=27e-9 l=20e-9 nfin=8 nf=2
M7 n9 n3 vss vss nmos_rvt w=27e-9 l=20e-9 nfin=8 nf=4
M8 n8 n3 vss vss nmos_rvt w=27e-9 l=20e-9 nfin=8 nf=4

M9 n2 n2 n13 vss nmos_rvt w=270e-9 l=20e-9 nfin=2 nf=2
M10 n13 n13 vss vss nmos_rvt w=270e-9 l=20e-9 nfin=3 nf=2

M11 n14 n14 vdd vdd pmos_rvt w=270e-9 l=20e-9 nfin=3 nf=2
M12 n4 n4 n14 vdd pmos_rvt w=270e-9 l=20e-9 nfin=3 nf=2
M13 n12 n4 n15 vdd pmos_rvt w=27e-9 l=20e-9 nfin=10 nf=6
M14 n10 n4 n16 vdd pmos_rvt w=27e-9 l=20e-9 nfin=10 nf=6
M15 n7 n4 n17 vdd pmos_rvt w=27e-9 l=20e-9 nfin=12 nf=10
M16 n3 n4 n18 vdd pmos_rvt w=27e-9 l=20e-9 nfin=12 nf=10
M17 n16 n10 vdd vdd pmos_rvt w=27e-9 l=20e-9 nfin=3 nf=2
M18 n18 n10 vdd vdd pmos_rvt w=27e-9 l=20e-9 nfin=5 nf=2
M19 n15 n12 vdd vdd pmos_rvt w=27e-9 l=20e-9 nfin=3 nf=2
M20 n17 n12 vdd vdd pmos_rvt w=27e-9 l=20e-9 nfin=5 nf=2
.ends sub1
