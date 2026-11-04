** sch_path: /workspace/n2s-cloud/round7/continuation/align55-review-01/fresh-current-source-replay-05/cdb_lfa_current_mirror_ota/saved/bundle/cdb_lfa_current_mirror_ota.sch
.subckt cdb_lfa_current_mirror_ota vbiasnd vinn vinp voutp
*.PININFO vbiasnd:B vinn:B vinp:B voutp:B
i4 vdd! id dc=200e-6
m20 net2 net16 vdd! vdd! pmos w=27e-9 l=20e-9 nfin=240
m21 net16 net16 vdd! vdd! pmos w=27e-9 l=20e-9 nfin=60
v4 vinn 0 AC 500e-3 dc=0.7
m19 net27 net27 vdd! vdd! pmos w=27e-9 l=20e-9 nfin=60
m18 net1 net27 vdd! vdd! pmos w=27e-9 l=20e-9 nfin=240
m20s vbiasnd net16 net2 vdd! pmos w=27e-9 l=20e-9 nfin=240
m17 net16 vinn net24 0 nmos w=27e-9 l=20e-9 nfin=28
v5 vinp 0 AC 500e-3 180 dc=0.7
m15 net27 vinp net24 0 nmos w=27e-9 l=20e-9 nfin=28
m18s voutp net27 net1 vdd! pmos w=27e-9 l=20e-9 nfin=240
m14 id id 0 0 nmos w=27e-9 l=20e-9 nfin=10
m11 vbiasnd vbiasnd 0 0 nmos w=27e-9 l=20e-9 nfin=24
m16 net24 id 0 0 nmos w=27e-9 l=20e-9 nfin=10
c2 voutp 0 357e-15
m10 voutp vbiasnd 0 0 nmos w=27e-9 l=20e-9 nfin=24
v3 vdd! 0 dc=0.8
**** begin user architecture code

.global vdd!
.option parhier=local
.temp 25.0


.AC DEC 100 1.0 1e11
.DC v1 600e-3 700e-3 100e-3
.OPTION INGOLD=2 ARTIST=2 PSF=2 MEASOUT=1 PARHIER=LOCAL PROBE=0 MARCH=2 ACCURACY=1 POST

**** end user architecture code
.ends
.GLOBAL vdd!
.end
