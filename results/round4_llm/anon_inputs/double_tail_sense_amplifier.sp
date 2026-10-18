.subckt sub1 n1 n2 n3 n4 VDD n5 n6 n7 n8 VSS
M1 n9 n2 VDD VDD pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12
M2 n9 n2 VDD VDD pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12
M3 n8 n7 n9 VDD pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12
M4 n7 n8 n9 VDD pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12
M5 n3 n1 VDD VDD pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=16
M6 n4 n1 VDD VDD pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=16
M7 n8 n3 VSS VSS nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8
M8 n7 n4 VSS VSS nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8
M9 n8 n7 VSS VSS nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8
M10 n7 n8 VSS VSS nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8
M11 n3 n6 n10 VSS nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12
M12 n4 n5 n10 VSS nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12
M13 n10 n1 VSS VSS nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8
M14 n10 n1 VSS VSS nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8
.ends sub1
