* cell_32489107
*n2s:version 1
*n2s:map inst M.xi0.mn0 xi0/mn0
*n2s:map inst M.xi0.mp0 xi0/mp0
*n2s:map inst M.xi1.mn0 xi1/mn0
*n2s:map inst M.xi1.mp0 xi1/mp0
*n2s:map inst M.xi2.mn0 xi2/mn0
*n2s:map inst M.xi2.mp0 xi2/mp0
*n2s:map inst M.xi3.mn0 xi3/mn0
*n2s:map inst M.xi3.mp0 xi3/mp0
*n2s:map inst M.xi4.mn0 xi4/mn0
*n2s:map inst M.xi4.mp0 xi4/mp0
**.subckt n2s_top vctl vo vccx vssx
M.xi0.mp0 n1 vo vctl vccx p nfin=2 l=40n m=1 nf=4
M.xi0.mn0 n1 vo vssx vssx n nfin=2 l=40n m=1 nf=4
M.xi1.mp0 n2 n1 vctl vccx p nfin=2 l=40n m=1 nf=4
M.xi1.mn0 n2 n1 vssx vssx n nfin=2 l=40n m=1 nf=4
M.xi2.mp0 n3 n2 vctl vccx p nfin=2 l=40n m=1 nf=4
M.xi2.mn0 n3 n2 vssx vssx n nfin=2 l=40n m=1 nf=4
M.xi3.mp0 n4 n3 vctl vccx p nfin=2 l=40n m=1 nf=4
M.xi3.mn0 n4 n3 vssx vssx n nfin=2 l=40n m=1 nf=4
M.xi4.mp0 vo n4 vctl vccx p nfin=2 l=40n m=1 nf=4
M.xi4.mn0 vo n4 vssx vssx n nfin=2 l=40n m=1 nf=4
.end