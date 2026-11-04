** sch_path: /workspace/n2s-cloud/round7/continuation/align55-review-01/fresh-current-source-replay-05/cdb_lfa_telescopic_ota_fully_differential_sc_cmfb/saved/bundle/cdb_lfa_telescopic_ota_fully_differential_sc_cmfb.sch
.subckt cdb_lfa_telescopic_ota_fully_differential_sc_cmfb vbiasnd vbiasn vbiasp1 vbiasp2 vinn vinp voutn voutp D1 vdd vss
*.PININFO vbiasnd:B vbiasn:B vbiasp1:B vbiasp2:B vinn:B vinp:B voutn:B voutp:B D1:B vdd:B vss:B
m1 net06 vbiasp2 vdd! vdd! pmos w=270e-9 l=20e-9 nfin=10
m2 net012 vbiasp2 vdd! vdd! pmos w=270e-9 l=20e-9 nfin=10
m6 voutn vbiasp1 net06 net06 pmos w=270e-9 l=20e-9 nfin=15
m7 voutp vbiasp1 net012 net012 pmos w=270e-9 l=20e-9 nfin=15
m9 voutn vbiasn net2 0 nmos w=270e-9 l=20e-9 nfin=25
m8 voutp vbiasn net1 0 nmos w=270e-9 l=20e-9 nfin=25
m0 net2 vinp net10 0 nmos w=270e-9 l=20e-9 nfin=70
m3 net1 vinn net10 0 nmos w=270e-9 l=20e-9 nfin=70
m5 D1 D1 0 0 nmos w=270e-9 l=20e-9 nfin=10
m4 net10 vbiasnd 0 0 nmos w=270e-9 l=20e-9 nfin=50
**** begin user architecture code

.global vdd!

**** end user architecture code
.ends
.GLOBAL vdd!
.end
