** sch_path: /workspace/n2s-cloud/round7/continuation/align55-review-01/fresh-current-source-replay-05/cdb_lfa_five_transistor_ota_stacked_single_ended/saved/bundle/cdb_lfa_five_transistor_ota_stacked_single_ended.sch
.subckt cdb_lfa_five_transistor_ota_stacked_single_ended vout
*.PININFO vout:B
v0 vdd 0 dc=1000e-3
m2s net4 net8 vdd vdd pmos w=270e-9 l=20e-9 nfin=100
m1s net3 net8 vdd vdd pmos w=270e-9 l=20e-9 nfin=100
i5 vdd net2 dc=10e-6
m2 vout net8 net4 vdd pmos w=270e-9 l=20e-9 nfin=100
m1 net8 net8 net3 vdd pmos w=270e-9 l=20e-9 nfin=100
m3 vout net9 net5 0 nmos w=270e-9 l=20e-9 nfin=160
m0 net8 net17 net1 0 nmos w=270e-9 l=20e-9 nfin=160
m3s net5 net9 net10 0 nmos w=270e-9 l=20e-9 nfin=160
m0s net1 net17 net10 0 nmos w=270e-9 l=20e-9 nfin=160
c1 vout 0 175e-15
m4 net10 net2 net7 0 nmos w=270e-9 l=20e-9 nfin=40
m5 net2 net2 net6 0 nmos w=270e-9 l=20e-9 nfin=10
v2 net9 0 AC 500e-3 180 dc=675e-3
v1 net17 0 AC 500e-3 dc=675e-3
m4s net7 net2 0 0 nmos w=270e-9 l=20e-9 nfin=40
m5s net6 net2 0 0 nmos w=270e-9 l=20e-9 nfin=10
**** begin user architecture code

.global vdd!
.option parhier=local
.temp 25.0


.OPTION INGOLD=2 ARTIST=2 PSF=2 MEASOUT=1 PARHIER=LOCAL PROBE=0 MARCH=2 ACCURACY=1 POST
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
