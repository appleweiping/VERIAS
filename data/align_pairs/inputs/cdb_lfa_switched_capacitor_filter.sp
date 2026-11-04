*n2s:keep telescopic_ota
* (n2s round 5: instances of these cells are drawn as ota symbols)
* n2s round-5 generation input for cdb_lfa_switched_capacitor_filter
* source: data/align_pairs/cdb_lfa_switched_capacitor_filter/2019_06_19_SC_Filter_testbench.sp (ALIGN-public 8d3cc2e, BSD-3-Clause)
* recipe: strip; the filter part of the testbench: clock generator xi3, CMFB xi13, bias i5 and all sources removed; OTA cell kept
.subckt telescopic_ota D1 vdd vinn vinp vss vbiasn vbiasnd vbiasp1 vbiasp2 voutn voutp
m9 voutn vbiasn net8 vss nmos w=270e-9 l=20e-9 nfin=25
m8 voutp vbiasn net014 vss nmos w=270e-9 l=20e-9 nfin=25
m5 D1 D1 vss vss nmos w=270e-9 l=20e-9 nfin=10
m4 net10 vbiasnd vss vss nmos w=270e-9 l=20e-9 nfin=50
m3 net014 vinn net10 vss nmos w=270e-9 l=20e-9 nfin=70
m0 net8 vinp net10 vss nmos w=270e-9 l=20e-9 nfin=70
m7 voutp vbiasp2 net012 net012 pmos w=270e-9 l=20e-9 nfin=15
m6 voutn vbiasp2 net06 net06 pmos w=270e-9 l=20e-9 nfin=15
m2 net012 vbiasp1 vdd vdd pmos w=270e-9 l=20e-9 nfin=10
m1 net06 vbiasp1 vdd vdd pmos w=270e-9 l=20e-9 nfin=10
.ends telescopic_ota

.subckt switched_capacitor_filter vinp vinn voutp voutn agnd phi1 phi2 id vbiasn vbiasp1 vbiasp2 vdd vss
m0 voutn phi1 net67 vss nmos w=270e-9 l=20e-9 nfin=5
m7 net66 phi1 net63 vss nmos w=270e-9 l=20e-9 nfin=5
m6 net72 phi1 vinn vss nmos w=270e-9 l=20e-9 nfin=5
m3 agnd phi2 net67 vss nmos w=270e-9 l=20e-9 nfin=5
m5 agnd phi2 net63 vss nmos w=270e-9 l=20e-9 nfin=5
m4 net72 phi2 agnd vss nmos w=270e-9 l=20e-9 nfin=5
m8 net60 phi2 agnd vss nmos w=270e-9 l=20e-9 nfin=5
m11 agnd phi2 net68 vss nmos w=270e-9 l=20e-9 nfin=5
m9 agnd phi2 net62 vss nmos w=270e-9 l=20e-9 nfin=5
m10 net64 phi1 net62 vss nmos w=270e-9 l=20e-9 nfin=5
m12 net60 phi1 vinp vss nmos w=270e-9 l=20e-9 nfin=5
m14 voutp phi1 net68 vss nmos w=270e-9 l=20e-9 nfin=5
xi0 id vdd net64 net66 vss vbiasn id vbiasp1 vbiasp2 voutn voutp telescopic_ota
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
.ends switched_capacitor_filter
