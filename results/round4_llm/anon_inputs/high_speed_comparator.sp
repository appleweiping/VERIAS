.subckt sub1 n1 vcc n2 n3 n4 n5 vss

M1 n6 n1 vss vss n nfin=6 nf=2 l=14e-9 m=8

M2 n7 n2 n6 vss n nfin=6 nf=2 l=14e-9 m=16
M3 n8 n3 n6 vss n nfin=6 nf=2 l=14e-9 m=16

M4 n9 n10 n7 vss n nfin=6 nf=2 l=14e-9 m=8
M5 n10 n9 n8 vss n nfin=6 nf=2 l=14e-9 m=8

M6 n9 n10 vcc vcc p nfin=6 nf=2 l=14e-9 m=4
M7 n10 n9 vcc vcc p nfin=6 nf=2 l=14e-9 m=4

M8 n7 n1 vcc vcc p nfin=6 nf=2 l=14e-9 m=1
M9 n8 n1 vcc vcc p nfin=6 nf=2 l=14e-9 m=1

M10 n9 n1 vcc vcc p nfin=6 nf=2 l=14e-9 m=1
M11 n10 n1 vcc vcc p nfin=6 nf=2 l=14e-9 m=1

M12 n5 n10 vcc vcc p nfin=6 nf=2 l=14e-9 m=1
M13 n5 n10 vss vss n nfin=6 nf=2 l=14e-9 m=1

M14 n4 n9 vcc vcc p nfin=6 nf=2 l=14e-9 m=1
M15 n4 n9 vss vss n nfin=6 nf=2 l=14e-9 m=1

.ends sub1
