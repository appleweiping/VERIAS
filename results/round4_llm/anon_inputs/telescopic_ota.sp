.subckt sub1 n1 n2 n3 n4 n5 n6 n7 n8 vdd 0
.param no_of_fin = 10
M1 n8 n8 0 0 nmos_rvt w=270e-9 l=20e-9 nfin=8 nf=4
M2 n9 n8 0 0 nmos_rvt w=270e-9 l=20e-9 nfin=8 nf=4
M3 n6 n1 n10 0 nmos_rvt w=270e-9 l=20e-9 nfin=5 nf=2
M4 n7 n1 n11 0 nmos_rvt w=270e-9 l=20e-9 nfin=5 nf=2
M5 n7 n2 n12 vdd pmos_rvt w=270e-9 l=20e-9 nfin=8 nf=2
M6 n6 n2 n13 vdd pmos_rvt w=270e-9 l=20e-9 nfin=8 nf=2
M7 n12 n3 vdd vdd pmos_rvt w=270e-9 l=20e-9 nfin=8 nf=4
M8 n13 n3 vdd vdd pmos_rvt w=270e-9 l=20e-9 nfin=8 nf=4
M9 n11 n4 n9 0 nmos_rvt w=270e-9 l=20e-9 nfin=12 nf=6
M10 n10 n5 n9 0 nmos_rvt w=270e-9 l=20e-9 nfin=12 nf=6
.ends
** End of subcircuit definition.
