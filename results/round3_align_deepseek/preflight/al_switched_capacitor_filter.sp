* cell_22118554
*n2s:version 1
*n2s:map inst M.xi0.m0 xi0/m0
*n2s:map inst M.xi0.m1 xi0/m1
*n2s:map inst M.xi0.m2 xi0/m2
*n2s:map inst M.xi0.m3 xi0/m3
*n2s:map inst M.xi0.m4 xi0/m4
*n2s:map inst M.xi0.m5 xi0/m5
*n2s:map inst M.xi0.m6 xi0/m6
*n2s:map inst M.xi0.m7 xi0/m7
*n2s:map inst M.xi0.m8 xi0/m8
*n2s:map inst M.xi0.m9 xi0/m9
**.subckt n2s_top voutn voutp vinp vinn id agnd vss vdd
.option parhier=local
.temp 25.0
m0 voutn phi1 net67 vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
m7 net66 phi1 net63 vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
m6 net72 phi1 vinn vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
m3 agnd phi2 net67 vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
m5 agnd phi2 net63 vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
m4 net72 phi2 agnd vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
m8 net60 phi2 agnd vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
m11 agnd phi2 net68 vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
m9 agnd phi2 net62 vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
m10 net64 phi1 net62 vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
m12 net60 phi1 vinp vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
m14 voutp phi1 net68 vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
M.xi0.m9 voutn vbiasn xi0/net8 vss nmos_rvt w=270e-9 l=20e-9 nfin=9 nf=4
M.xi0.m8 voutp vbiasn xi0/net014 vss nmos_rvt w=270e-9 l=20e-9 nfin=9 nf=4
M.xi0.m5 id id vss vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=4
M.xi0.m4 xi0/net10 id vss vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=6
M.xi0.m3 xi0/net014 net64 xi0/net10 vss nmos_rvt w=270e-9 l=20e-9 nfin=12 nf=6
M.xi0.m0 xi0/net8 net66 xi0/net10 vss nmos_rvt w=270e-9 l=20e-9 nfin=12 nf=6
M.xi0.m7 voutp vbiasp2 xi0/net012 xi0/net012 pmos_rvt w=270e-9 l=20e-9 nfin=12 nf=2
M.xi0.m6 voutn vbiasp2 xi0/net06 xi0/net06 pmos_rvt w=270e-9 l=20e-9 nfin=12 nf=2
M.xi0.m2 xi0/net012 vbiasp1 vdd vdd pmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
M.xi0.m1 xi0/net06 vbiasp1 vdd vdd pmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
c9 voutp vss 60e-15
c8 voutn vss 60e-15
c7 net62 net68 30e-15
c6 net64 voutp 60e-15
c5 vinn net64 30e-15
c4 net60 net62 60e-15
c3 net66 voutn 60e-15
c2 vinp net66 30e-15
c1 net63 net67 30e-15
c0 net72 net63 60e-15
.OPTION INGOLD=2 ARTIST=2 PSF=2 MEASOUT=1 PARHIER=LOCAL PROBE=0 MARCH=2 ACCURACY=1 POST
.end