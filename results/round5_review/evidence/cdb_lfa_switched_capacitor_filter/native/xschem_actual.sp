** sch_path: /workspace/n2s-cloud/round5/final-evidence-v2/cdb_lfa_switched_capacitor_filter/native/bundle/cdb_lfa_switched_capacitor_filter.sch
.subckt cdb_lfa_switched_capacitor_filter clk phi1 phi2 vbias_cm vbiasn vbiasp1 vbiasp2 vcm vinn vinp voutn voutp
*.PININFO clk:B phi1:B phi2:B vbias_cm:B vbiasn:B vbiasp1:B vbiasp2:B vcm:B vinn:B vinp:B voutn:B voutp:B
v11 vdd! 0 dc=1
v9 vdd 0 dc=1
M.xi0.m1 xi0/net06 vbiasp1 vdd vdd pmos w=270e-9 l=20e-9 nfin=10
M.xi0.m2 xi0/net012 vbiasp1 vdd vdd pmos w=270e-9 l=20e-9 nfin=10
i5 vdd! id dc=40e-6
M.xi3.xi5.m1 phi2 xi3/net12 vdd! vdd! pmos w=81e-9 l=20e-9 nfin=21
M.xi3.xi3.m1 phi1 xi3/net8 vdd! vdd! pmos w=81e-9 l=20e-9 nfin=21
m11 agnd phi2 net68 vss nmos w=270e-9 l=20e-9 nfin=5
m14 voutp phi1 net68 vss nmos w=270e-9 l=20e-9 nfin=5
M.xi13.m1 xi13/net8 phi2 vcm 0 nmos w=27e-9 l=20e-9 nfin=50
M.xi3.xi6.m1 xi3/net9 clk vdd! vdd! pmos w=81e-9 l=20e-9 nfin=3
M.xi3.xi8.m0 xi3/net18 xi3/net9 vdd! vdd! pmos w=27e-9 l=20e-9 nfin=1
M.xi3.xi7.m1 xi3/net16 xi3/net9_tg vdd! vdd! pmos w=27e-9 l=20e-9 nfin=1
M.xi3.xi4.m1 xi3/net12 xi3/net17 vdd! vdd! pmos w=81e-9 l=20e-9 nfin=3
M.xi3.xi2.m1 xi3/net8 xi3/net15 vdd! vdd! pmos w=81e-9 l=20e-9 nfin=3
M.xi3.xi0.m1 xi3/net17 xi3/net18 vdd! vdd! pmos w=81e-9 l=20e-9 nfin=3
M.xi3.xi1.m1 xi3/net15 xi3/net16 vdd! vdd! pmos w=81e-9 l=20e-9 nfin=3
M.xi0.m6 voutn vbiasp2 xi0/net06 xi0/net06 pmos w=270e-9 l=20e-9 nfin=15
M.xi0.m7 voutp vbiasp2 xi0/net012 xi0/net012 pmos w=270e-9 l=20e-9 nfin=15
M.xi13.m4 id phi2 vg 0 nmos w=27e-9 l=20e-9 nfin=50
C.xi13.c3 xi13/net10 vg 20e-15
M.xi3.xi5.m0 phi2 xi3/net12 0 0 nmos w=81e-9 l=20e-9 nfin=21
M.xi3.xi3.m0 phi1 xi3/net8 0 0 nmos w=81e-9 l=20e-9 nfin=21
M.xi13.m3 vcm phi2 xi13/net10 0 nmos w=27e-9 l=20e-9 nfin=50
M.xi13.m2 voutp phi1 xi13/net10 0 nmos w=27e-9 l=20e-9 nfin=50
M.xi13.m0 xi13/net8 phi1 voutn 0 nmos w=27e-9 l=20e-9 nfin=50
M.xi3.xi8.m1 xi3/net18 xi3/net8 vdd! vdd! pmos w=27e-9 l=20e-9 nfin=1
M.xi3.xi7.m0 xi3/net16 xi3/net12 vdd! vdd! pmos w=27e-9 l=20e-9 nfin=1
M.xi3.xi4.m0 xi3/net12 xi3/net17 0 0 nmos w=81e-9 l=20e-9 nfin=3
M.xi3.xi2.m0 xi3/net8 xi3/net15 0 0 nmos w=81e-9 l=20e-9 nfin=3
M.xi3.xi0.m0 xi3/net17 xi3/net18 0 0 nmos w=81e-9 l=20e-9 nfin=3
M.xi3.xi1.m0 xi3/net15 xi3/net16 0 0 nmos w=81e-9 l=20e-9 nfin=3
c6 net64 voutp 60e-15
M.xi3.xi6_tg.m1 xi3/net9_tg 0 clk clk pmos w=81e-9 l=20e-9 nfin=3
C.xi13.c2 vg xi13/net8 20e-15
m3 agnd phi2 net67 vss nmos w=270e-9 l=20e-9 nfin=5
m0 voutn phi1 net67 vss nmos w=270e-9 l=20e-9 nfin=5
M.xi0.m9 voutn vbiasn net2 vss nmos w=270e-9 l=20e-9 nfin=25
M.xi0.m8 voutp vbiasn net1 vss nmos w=270e-9 l=20e-9 nfin=25
M.xi3.xi6.m0 xi3/net9 clk 0 0 nmos w=81e-9 l=20e-9 nfin=3
M.xi3.xi8.m2 xi3/net18 xi3/net9 net4 0 nmos w=54e-9 l=20e-9 nfin=2
M.xi3.xi7.m2 xi3/net16 xi3/net12 net3 0 nmos w=54e-9 l=20e-9 nfin=2
m12 net60 phi1 vinp vss nmos w=270e-9 l=20e-9 nfin=5
c2 vinp net66 30e-15
m6 net72 phi1 vinn vss nmos w=270e-9 l=20e-9 nfin=5
c0 net72 net63 60e-15
v10 vbiasp1 0 dc=490e-3
c3 net66 voutn 60e-15
M.xi3.xi6_tg.m0 xi3/net9_tg xi3/d_dd clk 0 nmos w=81e-9 l=20e-9 nfin=3
m5 agnd phi2 net63 vss nmos w=270e-9 l=20e-9 nfin=5
m7 net66 phi1 net63 vss nmos w=270e-9 l=20e-9 nfin=5
M.xi0.m0 net2 net66 xi0/net10 vss nmos w=270e-9 l=20e-9 nfin=70
c8 voutn vss 60e-15
M.xi0.m3 net1 net64 xi0/net10 vss nmos w=270e-9 l=20e-9 nfin=70
c1 net63 net67 30e-15
M.xi3.xi8.m3 net4 xi3/net8 0 0 nmos w=54e-9 l=20e-9 nfin=2
M.xi3.xi7.m3 net3 xi3/net9_tg 0 0 nmos w=54e-9 l=20e-9 nfin=2
v8 vss 0 dc=0
v5 vbias_cm 0 dc=375e-3
v7 agnd 0 dc=550e-3
v2 vinp 0 SIN 550e-3 10e-3 50e+3 0 0 0
m8 net60 phi2 agnd vss nmos w=270e-9 l=20e-9 nfin=5
c4 net60 net62 60e-15
v1 vinn 0 SIN 550e-3 10e-3 50e+3 0 0 180
m4 net72 phi2 agnd vss nmos w=270e-9 l=20e-9 nfin=5
c5 vinn net64 30e-15
v3 vbiasn 0 dc=700e-3
v4 vbiasp2 0 dc=300e-3
v0 clk 0 PULSE 0 1 0 0 0 115e-9 250e-9
M.xi0.m5 id id vss vss nmos w=270e-9 l=20e-9 nfin=10
m9 agnd phi2 net62 vss nmos w=270e-9 l=20e-9 nfin=5
m10 net64 phi1 net62 vss nmos w=270e-9 l=20e-9 nfin=5
v6 vcm 0 dc=550e-3
M.xi0.m4 xi0/net10 id vss vss nmos w=270e-9 l=20e-9 nfin=50
c9 voutp vss 60e-15
c7 net62 net68 30e-15
**** begin user architecture code

.global vdd!
.option parhier=local
.temp 25.0


.AC DEC 100 1.0 1e11
.TRAN 1e-9 50e-6 START=1e-9
.OP
.OPTION INGOLD=2 ARTIST=2 PSF=2 MEASOUT=1 PARHIER=LOCAL PROBE=0 MARCH=2 ACCURACY=1 POST
.probe vdiff1=par('v(voutn)-v(voutp)')
.probe vdiff=par('v(vinn)-v(vinp)')

**** end user architecture code
.ends
.GLOBAL vdd!
.end
