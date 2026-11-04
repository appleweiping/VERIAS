** sch_path: /workspace/n2s-cloud/round5/final-evidence-v2/cdb_wl_linear_equalizer_4_switches/native/bundle/cdb_wl_linear_equalizer_4_switches.sch
.subckt cdb_wl_linear_equalizer_4_switches vmirror s0 s1 s2 s3 vin1 vin2 vout1 vout2 vps vgnd
*.PININFO vmirror:B s0:B s1:B s2:B s3:B vin1:B vin2:B vout1:B vout2:B vps:B vgnd:B
MN11 net9 s1 net12 vgnd nmos l=0.014u nfin=12 nf=2
MN13 net10 s3 net11 vgnd nmos l=0.014u nfin=12 nf=2
Cs1 n2 net9 c=1p
R1 vps vout1 r=1200
MN00 vout1 vin1 net1 vgnd nmos l=0.014u nfin=12 nf=2
R0 vps vout2 r=1200
Rs1 n2 net5 r=600
MN01 net1 vin1 n2 vgnd nmos l=0.014u nfin=12 nf=2
Rs3 n2 net6 r=600
Cs3 n2 net10 c=1p
MN02 vout2 vin2 n3 vgnd nmos l=0.014u nfin=12 nf=2
MN10 net5 s0 net7 vgnd nmos l=0.014u nfin=12 nf=2
Rs4 net8 n3 r=600
MN12 net6 s2 net8 vgnd nmos l=0.014u nfin=12 nf=2
Cs4 net11 n3 c=1p
MN03 n3 vin2 n4 vgnd nmos l=0.014u nfin=12 nf=2
Rs2 net7 n3 r=600
MN06 n3 vmirror net3 vgnd nmos l=0.014u nfin=12 nf=8
MN04 n2 vmirror net2 vgnd nmos l=0.014u nfin=12 nf=8
MN08 vmirror vmirror net4 vgnd nmos l=0.014u nfin=12 nf=8
MN07 net3 vmirror vgnd vgnd nmos l=0.014u nfin=12 nf=8
MN05 net2 vmirror vgnd vgnd nmos l=0.014u nfin=12 nf=8
MN09 net4 vmirror vgnd vgnd nmos l=0.014u nfin=12 nf=8
Cs2 net12 n3 c=1p
.ends
.end
