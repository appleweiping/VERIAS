** sch_path: /workspace/n2s-cloud/round5/final-evidence-v2/ex_switched_capacitor_filter/native/bundle/ex_switched_capacitor_filter.sch
.subckt ex_switched_capacitor_filter voutn voutp vinp vinn id agnd vss vdd
*.PININFO voutn:B voutp:B vinp:B vinn:B id:B agnd:B vss:B vdd:B
c5 vinn net64 30e-15
m5 agnd phi2 net63 vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
m7 net66 phi1 net63 vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
m9 agnd phi2 net62 vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
m10 net64 phi1 net62 vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
m6 net72 phi1 vinn vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
m12 net60 phi1 vinp vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
M.xi0.m5 id id vss vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=4
c0 net72 net63 60e-15
c4 net60 net62 60e-15
c2 vinp net66 30e-15
m4 net72 phi2 agnd vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
m8 net60 phi2 agnd vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
M.xi0.m2 xi0/net012 net3 vdd vdd pmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
M.xi0.m1 xi0/net06 net3 vdd vdd pmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
M.xi0.m7 voutp net4 xi0/net012 xi0/net012 pmos_rvt w=270e-9 l=20e-9 nfin=12 nf=2
M.xi0.m6 voutn net4 xi0/net06 xi0/net06 pmos_rvt w=270e-9 l=20e-9 nfin=12 nf=2
c6 net64 voutp 60e-15
M.xi0.m8 voutp net5 net1 vss nmos_rvt w=270e-9 l=20e-9 nfin=9 nf=4
M.xi0.m9 voutn net5 net2 vss nmos_rvt w=270e-9 l=20e-9 nfin=9 nf=4
c3 net66 voutn 60e-15
M.xi0.m3 net1 net64 xi0/net10 vss nmos_rvt w=270e-9 l=20e-9 nfin=12 nf=6
M.xi0.m0 net2 net66 xi0/net10 vss nmos_rvt w=270e-9 l=20e-9 nfin=12 nf=6
m14 voutp phi1 net68 vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
m11 agnd phi2 net68 vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
c7 net62 net68 30e-15
c9 voutp vss 60e-15
M.xi0.m4 xi0/net10 id vss vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=6
c8 voutn vss 60e-15
m0 voutn phi1 net67 vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
m3 agnd phi2 net67 vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
c1 net63 net67 30e-15
.ends
.end
