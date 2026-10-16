.global supply
.param shared=2
.subckt leaf inp out size=1
.param local=3
M1 out inp VSS VSS nch w={size*1u} l=20n m=2
R1 VDD out {local}
R2 supply VDD {shared}
.ends
.subckt middle inp out scale=4
X1 inp out leaf size=scale m=3
X2 inp out leaf size={scale+1}
.ends
.subckt top inp out
Xleft inp out middle scale=6 m=2
Xright out inp middle scale=8
.ends
