** sch_path: /workspace/n2s-cloud/round7/continuation/align55-review-01/fresh-current-source-replay-05/cdb_lfa_cascode_current_mirror_ota/saved/bundle/cdb_lfa_cascode_current_mirror_ota.sch
.subckt cdb_lfa_cascode_current_mirror_ota vbiasn vbiasnd vbiasp vinn vinp voutp
*.PININFO vbiasn:B vbiasnd:B vbiasp:B vinn:B vinp:B voutp:B
m20 net06 net16 vdd! vdd! pmos w=27e-9 l=20e-9 nfin=10
m18 net024 net27 vdd! vdd! pmos w=27e-9 l=20e-9 nfin=10
m19 net021 net27 vdd! vdd! pmos w=27e-9 l=20e-9 nfin=5
i4 vdd! net17 dc=200e-6
m21 net015 net16 vdd! vdd! pmos w=27e-9 l=20e-9 nfin=5
m22 vbiasnd vbiasp net06 net06 pmos w=27e-9 l=20e-9 nfin=120
m23 voutp vbiasp net024 net024 pmos w=27e-9 l=20e-9 nfin=120
m27 net27 vbiasp net021 net021 pmos w=27e-9 l=20e-9 nfin=60
m26 net16 vbiasp net015 net015 pmos w=27e-9 l=20e-9 nfin=60
m24 vbiasnd vbiasn net1 0 nmos w=27e-9 l=20e-9 nfin=24
m25 voutp vbiasn net2 0 nmos w=27e-9 l=20e-9 nfin=24
m15 net27 vinp net24 0 nmos w=27e-9 l=20e-9 nfin=30
m14 net17 net17 0 0 nmos w=27e-9 l=20e-9 nfin=15
m17 net16 vinn net24 0 nmos w=27e-9 l=20e-9 nfin=30
m11 net1 vbiasnd 0 0 nmos w=27e-9 l=20e-9 nfin=30
m10 net2 vbiasnd 0 0 nmos w=27e-9 l=20e-9 nfin=30
c2 voutp 0 357e-15
v4 vinp 0 AC 500e-3 dc=0.55
m16 net24 net17 0 0 nmos w=27e-9 l=20e-9 nfin=15
v3 vinn 0 AC 500e-3 180 dc=0.55
i1 vdd! vbiasn dc=10e-6
v0 vdd! 0 dc=1000e-3
m1pup net8b net8b vdd! vdd! pmos w=270e-9 l=20e-9 nfin=5
m1nup vbiasn vbiasn net9b 0 nmos w=270e-9 l=20e-9 nfin=3
m1pdown vbiasp vbiasp net8b net8b pmos w=270e-9 l=20e-9 nfin=5
m1ndown net9b net9b 0 0 nmos w=270e-9 l=20e-9 nfin=5
i2 vbiasp 0 dc=10e-6
**** begin user architecture code

.global vdd!
.option parhier=local
.temp 25.0


.OP
.AC DEC 100 1.0 1e11
.DC v1 600e-3 700e-3 100e-3
.OPTION INGOLD=2 ARTIST=2 PSF=2 MEASOUT=1 PARHIER=LOCAL PROBE=0 MARCH=2 ACCURACY=1 POST

**** end user architecture code
.ends
.GLOBAL vdd!
.end
