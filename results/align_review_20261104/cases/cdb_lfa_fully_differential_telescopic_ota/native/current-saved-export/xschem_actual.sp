** sch_path: /workspace/n2s-cloud/round7/continuation/align55-review-01/fresh-current-source-replay-05/cdb_lfa_fully_differential_telescopic_ota/saved/bundle/cdb_lfa_fully_differential_telescopic_ota.sch
.subckt cdb_lfa_fully_differential_telescopic_ota vbiasnd vinn vinp voutn voutp D1
*.PININFO vbiasnd:B vinn:B vinp:B voutn:B voutp:B D1:B
m1 net06 net5 vdd! vdd! pmos w=270e-9 l=20e-9 nfin=10
m2 net012 net5 vdd! vdd! pmos w=270e-9 l=20e-9 nfin=10
m6 voutn net4 net06 net06 pmos w=270e-9 l=20e-9 nfin=15
m7 voutp net4 net012 net012 pmos w=270e-9 l=20e-9 nfin=15
m9 voutn net3 net2 0 nmos w=270e-9 l=20e-9 nfin=25
m8 voutp net3 net1 0 nmos w=270e-9 l=20e-9 nfin=25
m0 net2 vinp net10 0 nmos w=270e-9 l=20e-9 nfin=70
m3 net1 vinn net10 0 nmos w=270e-9 l=20e-9 nfin=70
m5 D1 D1 0 0 nmos w=270e-9 l=20e-9 nfin=10
c3 voutn 0 60e-15
m4 net10 vbiasnd 0 0 nmos w=270e-9 l=20e-9 nfin=50
c2 voutp 0 60e-15
**** begin user architecture code

.global vdd!

**** end user architecture code
.ends
.GLOBAL vdd!
.end
