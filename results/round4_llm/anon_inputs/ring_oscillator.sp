.subckt sub1 n1 n2 n3 vccx n4
M1 n2 n1 n4 vccx p nfin=2 l=40n m=1 nf=4
M2 n2 n1 n3 n3 n nfin=2 l=40n m=1 nf=4
.ends

.subckt sub2 n4 n2 vccx n3
X1 n2 n5 n3 vccx n4 sub1
X2 n5 n6 n3 vccx n4 sub1
X3 n6 n7 n3 vccx n4 sub1
X4 n7 n8 n3 vccx n4 sub1
X5 n8 n2 n3 vccx n4 sub1
.ends
