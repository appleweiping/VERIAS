** sch_path: /workspace/n2s-cloud/round5/final-evidence-v2/cdb_wl_linear_equalizer_2_switches/native/bundle/cdb_wl_linear_equalizer_2_switches.sch
.subckt cdb_wl_linear_equalizer_2_switches vmirror s0 s1 vin1 vin2 vout1 vout2 vps vgnd
*.PININFO vmirror:B s0:B s1:B vin1:B vin2:B vout1:B vout2:B vps:B vgnd:B
MN11 net8 s1 net7 vgnd nmos l=0.014u nfin=12 nf=2
MN00 vout1 vin1 net1 vgnd nmos l=0.014u nfin=12 nf=2
R1 vps vout1 r=1200
R0 vps vout2 r=1200
MN01 net1 vin1 n2 vgnd nmos l=0.014u nfin=12 nf=2
Rs2 net6 n3 r=600
MN02 vout2 vin2 n3 vgnd nmos l=0.014u nfin=12 nf=2
Rs1 n2 net5 r=600
MN10 net5 s0 net6 vgnd nmos l=0.014u nfin=12 nf=2
MN03 n3 vin2 n4 vgnd nmos l=0.014u nfin=12 nf=2
MN08 vmirror vmirror net4 vgnd nmos l=0.014u nfin=12 nf=8
MN04 n2 vmirror net2 vgnd nmos l=0.014u nfin=12 nf=8
MN06 n3 vmirror net3 vgnd nmos l=0.014u nfin=12 nf=8
Cs2 net7 n3 c=1p
MN09 net4 vmirror vgnd vgnd nmos l=0.014u nfin=12 nf=8
MN05 net2 vmirror vgnd vgnd nmos l=0.014u nfin=12 nf=8
MN07 net3 vmirror vgnd vgnd nmos l=0.014u nfin=12 nf=8
Cs1 n2 net8 c=1p
.ends
.end
