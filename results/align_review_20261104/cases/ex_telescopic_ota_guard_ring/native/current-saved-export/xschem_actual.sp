** sch_path: /workspace/n2s-cloud/round7/continuation/align55-review-01/fresh-current-source-replay-05/ex_telescopic_ota_guard_ring/saved/bundle/ex_telescopic_ota_guard_ring.sch
.subckt ex_telescopic_ota_guard_ring vbiasn vbiasp1 vbiasp2 vinn vinp voutn voutp vdd vss
*.PININFO vbiasn:B vbiasp1:B vbiasp2:B vinn:B vinp:B voutn:B voutp:B vdd:B vss:B
m9 net3 vbiasp2 vdd vdd pmos_rvt w=270e-9 l=20e-9 nfin=8 nf=4
m10 net1 vbiasp2 vdd vdd pmos_rvt w=270e-9 l=20e-9 nfin=8 nf=4
m7 voutn vbiasp1 net3 vdd pmos_rvt w=270e-9 l=20e-9 nfin=8 nf=2
m8 voutp vbiasp1 net1 vdd pmos_rvt w=270e-9 l=20e-9 nfin=8 nf=2
m5 voutn vbiasn net4 0 nmos_rvt w=270e-9 l=20e-9 nfin=5 nf=2
m6 voutp vbiasn net2 0 nmos_rvt w=270e-9 l=20e-9 nfin=5 nf=2
m3 net4 vinp net10 0 nmos_rvt w=270e-9 l=20e-9 nfin=12 nf=6
m4 net2 vinn net10 0 nmos_rvt w=270e-9 l=20e-9 nfin=12 nf=6
m1 id id vss vss nmos_rvt w=270e-9 l=20e-9 nfin=8 nf=4
m2 net10 id vss vss nmos_rvt w=270e-9 l=20e-9 nfin=8 nf=4
**** begin user architecture code

.param no_of_fin=5

**** end user architecture code
.ends
.end
