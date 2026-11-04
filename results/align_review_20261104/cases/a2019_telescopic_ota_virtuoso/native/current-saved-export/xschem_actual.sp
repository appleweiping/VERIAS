** sch_path: /workspace/n2s-cloud/round7/continuation/align55-review-01/fresh-current-source-replay-05/a2019_telescopic_ota_virtuoso/saved/bundle/a2019_telescopic_ota_virtuoso.sch
.subckt a2019_telescopic_ota_virtuoso vbiasn vbiasp1 vbiasp2 vinn vinp voutn voutp
*.PININFO vbiasn:B vbiasp1:B vbiasp2:B vinn:B vinp:B voutn:B voutp:B
m8 net12 vbiasp2 vdd! vdd! pmos_rvt w=81e-9 l=20e-9 nfin=3
m9 net13 vbiasp2 vdd! vdd! pmos_rvt w=81e-9 l=20e-9 nfin=3
i3 vdd! net1 dc=idc
m6 voutp vbiasp1 net12 net12 pmos_rvt w=135e-9 l=20e-9 nfin=5
m7 voutn vbiasp1 net13 net13 pmos_rvt w=135e-9 l=20e-9 nfin=5
m2 voutp vbiasn net3 0 nmos_rvt w=135e-9 l=20e-9 nfin=5
m10 voutn vbiasn net2 0 nmos_rvt w=135e-9 l=20e-9 nfin=5
m0 net3 vinn net6 0 nmos_rvt w=270e-9 l=20e-9 nfin=10
m1 net2 vinp net6 0 nmos_rvt w=270e-9 l=20e-9 nfin=10
m3 net6 net1 0 0 nmos_rvt w=270e-9 l=20e-9 nfin=10
m4 net1 net1 0 0 nmos_rvt w=270e-9 l=20e-9 nfin=10
**** begin user architecture code

.global vdd!
.param _gpar0=1
.param c1=5p
.param c2=10p
.param c3=10p
.param ca=10p
.param idc=20u
.param vbiasn=0.55
.param vbiasp1=0.7
.param vbiasp2=0.4
.param vcm=0.4
.param vdd=1
.param vnac=-0.5
.param vpac=0.5

**** end user architecture code
.ends
.GLOBAL vdd!
.end
