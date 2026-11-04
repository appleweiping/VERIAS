** sch_path: /workspace/n2s-cloud/round7/continuation/align55-review-01/fresh-current-source-replay-05/cdb_lfa_five_transistor_ota_v2/saved/bundle/cdb_lfa_five_transistor_ota_v2.sch
.subckt cdb_lfa_five_transistor_ota_v2 vout
*.PININFO vout:B
v0 vdd 0 dc=1000e-3
i5 vdd net2 dc=10e-6
m1 net8 net8 vdd vdd pmos w=270e-9 l=20e-9 nfin=100
m2 vout net8 vdd vdd pmos w=270e-9 l=20e-9 nfin=100
m0 net8 net3 net10 0 nmos w=270e-9 l=20e-9 nfin=160
c1 vout 0 175e-15
m3 vout net1 net10 0 nmos w=270e-9 l=20e-9 nfin=160
m5 net2 net2 0 0 nmos w=270e-9 l=20e-9 nfin=10
v1 net3 0 AC 500e-3 dc=675e-3
m4 net10 net2 0 0 nmos w=270e-9 l=20e-9 nfin=40
v2 net1 0 AC 500e-3 180 dc=675e-3
**** begin user architecture code

.global vdd!
.option parhier=local
.temp 25.0


.OPTION INGOLD=2 ARTIST=2 PSF=2 MEASOUT=1 PARHIER=LOCAL PROBE=0 MARCH=2 ACCURACY=1 POST
.INCLUDE /project/design-kits/OpenSource_PDKs/ASAP_7nm/asap7PDK_r1p3/models/hspice/7nm_TT_160803.pm
.OP
.AC DEC 100 1.0 1e11
.DC vdd! 1000e-3 1100e-3 200e-3
.meas dc current avg i(v0)
.meas ac GAIN find vdb(vout) at = 1
.meas ac UGF when vdb(vout)=0
.meas ac threeDB when par('vdb(vout)+3')=gain
.meas ac PM find par('180+vp(vout)') when vdb(vout)=0

**** end user architecture code
.ends
.end
