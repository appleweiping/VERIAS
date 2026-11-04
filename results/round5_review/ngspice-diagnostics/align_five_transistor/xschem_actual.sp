** sch_path: /workspace/n2s-cloud/native-harness/align_five_transistor/bundle/five_transistor_ota.sch
.subckt five_transistor_ota vbias vss vdd von vin vip
*.PININFO vbias:B vss:B vdd:B von:B vin:B vip:B
mp5 vop vop vdd vdd p w=270e-9 l=20e-9 nfin=4 nf=2 m=4
mp4 von vop vdd vdd p w=270e-9 l=20e-9 nfin=4 nf=2 m=4
mn3 vop vip tail vss n w=270e-9 l=20e-9 nfin=4 nf=2 m=16
mn2 von vin tail vss n w=270e-9 l=20e-9 nfin=4 nf=2 m=16
mn1 tail vbias vss vss n w=270e-9 l=20e-9 nfin=4 nf=2 m=8
.ends
.end
