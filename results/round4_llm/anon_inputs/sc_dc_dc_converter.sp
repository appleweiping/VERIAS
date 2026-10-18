.subckt sub1 n1 n2 n3 n4 vss
M1 n3 n1 n5 vss nmos_rvt w=270e-6 l=20e-9 nfin= 12 nf=832
M2 n5 n2 vss vss nmos_rvt w=270e-6 l=20e-9 nfin= 12 nf=832
M3 n3 n2 n6 vss nmos_rvt w=270e-6 l=20e-9 nfin= 12 nf=832
M4 n7 n1 n6 vss nmos_rvt w=270e-6 l=20e-9 nfin= 12 nf=832
M5 n7 n2 vss vss nmos_rvt w=270e-6 l=20e-9 nfin= 12 nf=832
M6 n3 n2 n8 vss nmos_rvt w=270e-6 l=20e-9 nfin= 12 nf=832
M7 n8 n1 n4 vss nmos_rvt w=270e-6 l=20e-9 nfin= 12 nf=832
C1 n6 n5 1e-12
C2 n8 n7 1e-12
.ends sub1
