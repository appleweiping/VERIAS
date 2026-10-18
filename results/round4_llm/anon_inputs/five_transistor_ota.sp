.subckt sub1 n1 vss vdd n2 n3 n4
M1 n5 n1 vss vss n w=270e-9 l=20e-9 nfin=4 nf=2 m=8
M2 n2 n3 n5 vss n w=270e-9 l=20e-9 nfin=4 nf=2 m=16
M3 n6 n4 n5 vss n w=270e-9 l=20e-9 nfin=4 nf=2 m=16
M4 n2 n6 vdd vdd p w=270e-9 l=20e-9 nfin=4 nf=2 m=4
M5 n6 n6 vdd vdd p w=270e-9 l=20e-9 nfin=4 nf=2 m=4
.ends sub1
