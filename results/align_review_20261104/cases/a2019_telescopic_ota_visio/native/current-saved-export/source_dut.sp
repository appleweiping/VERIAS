.GLOBAL vdd!
.PARAM c1=5p c2=10p c3=10p ca=10p idc=20u vbiasn=0.55 vbiasp1=0.7 vbiasp2=0.4  	vcm=0.4 vdd=1 _gpar0=1 vnac=-0.5 vpac=0.5
.subckt cascode_current_mirror_ota vbiasn vbiasp1 vbiasp2 vinn vinp voutn voutp
m10 voutn vbiasn net10 0 nmos_rvt w=135e-9 l=20e-9 nfin=5
m4 net1 net1 0 0 nmos_rvt w=270e-9 l=20e-9 nfin=10
m3 net6 net1 0 0 nmos_rvt w=270e-9 l=20e-9 nfin=10
m2 voutp vbiasn net11 0 nmos_rvt w=135e-9 l=20e-9 nfin=5
m1 net10 vinp net6 0 nmos_rvt w=270e-9 l=20e-9 nfin=10
m0 net11 vinn net6 0 nmos_rvt w=270e-9 l=20e-9 nfin=10
m9 net13 vbiasp2 vdd! vdd! pmos_rvt w=81e-9 l=20e-9 nfin=3
m8 net12 vbiasp2 vdd! vdd! pmos_rvt w=81e-9 l=20e-9 nfin=3
m7 voutn vbiasp1 net13 net13 pmos_rvt w=135e-9 l=20e-9 nfin=5
m6 voutp vbiasp1 net12 net12 pmos_rvt w=135e-9 l=20e-9 nfin=5
i3 vdd! net1 DC=idc
.ends cascode_current_mirror_ota
