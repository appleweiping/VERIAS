* n2s round-5 generation input for cdb_lfa_telescopic_ota_fully_differential
* source: data/align_pairs/cdb_lfa_telescopic_ota_fully_differential/2019_05_19_continuous_time_CMFB.sp (ALIGN-public 8d3cc2e, BSD-3-Clause)
* recipe: cell; the telescopic_ota DUT plus the bias source i5 (drawn); CMFB and sources removed
.global vdd!
.subckt telescopic_ota vbiasnd vbiasn vbiasp2 vbiasp1 vinn vinp voutn voutp D1

m9 voutn vbiasn net8 0 nmos w=270e-9 l=20e-9 nfin=25
m8 voutp vbiasn net014 0 nmos w=270e-9 l=20e-9 nfin=25
m5 D1 D1 0 0 nmos w=270e-9 l=20e-9 nfin=10
m4 net10 vbiasnd 0 0 nmos w=270e-9 l=20e-9 nfin=50
m3 net014 vinn net10 0 nmos w=270e-9 l=20e-9 nfin=70
m0 net8 vinp net10 0 nmos w=270e-9 l=20e-9 nfin=70
m7 voutp vbiasp2 net012 net012 pmos w=270e-9 l=20e-9 nfin=15
m6 voutn vbiasp2 net06 net06 pmos w=270e-9 l=20e-9 nfin=15
m2 net012 vbiasp1 vdd! vdd! pmos w=270e-9 l=20e-9 nfin=10
m1 net06 vbiasp1 vdd! vdd! pmos w=270e-9 l=20e-9 nfin=10

i5 vdd! D1 DC=40e-6
.ends telescopic_ota
