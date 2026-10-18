.subckt sub1 n1 n2 n3 vss vdd n4 n5
M1 n6 n2 n7 vss nmos_rvt w=27e-9 l=20e-9 nfin=7 nf=4
M2 n7 n1 vss vss nmos_rvt w=27e-9 l=20e-9 nfin=5 nf=2
M3 n8 n3 n7 vss nmos_rvt w=27e-9 l=20e-9 nfin=7 nf=4
M4 n1 n1 vss vss nmos_rvt w=27e-9 l=20e-9 nfin=5 nf=2
M5 n5 n5 vss vss nmos_rvt w=27e-9 l=20e-9 nfin=12 nf=2
M6 n4 n5 vss vss nmos_rvt w=27e-9 l=20e-9 nfin=12 nf=2
M7 n6 n6 vdd vdd pmos_rvt w=27e-9 l=20e-9 nfin=10 nf=6
M8 n9 n6 vdd vdd pmos_rvt w=27e-9 l=20e-9 nfin=10 nf=24
M9 n5 n6 n9 vdd pmos_rvt w=27e-9 l=20e-9 nfin=10 nf=24
M10 n8 n8 vdd vdd pmos_rvt w=27e-9 l=20e-9 nfin=10 nf=6
M11 n10 n8 vdd vdd pmos_rvt w=27e-9 l=20e-9 nfin=10 nf=24
M12 n4 n8 n10 vdd pmos_rvt w=27e-9 l=20e-9 nfin=10 nf=24
.ends sub1
