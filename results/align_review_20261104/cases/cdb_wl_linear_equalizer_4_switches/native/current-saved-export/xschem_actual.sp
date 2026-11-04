** sch_path: /workspace/n2s-cloud/round7/continuation/align55-review-01/fresh-current-source-replay-05/cdb_wl_linear_equalizer_4_switches/saved/bundle/cdb_wl_linear_equalizer_4_switches.sch
.subckt cdb_wl_linear_equalizer_4_switches vmirror s0 s1 s2 s3 vin1 vin2 vout1 vout2 vps vgnd
*.PININFO vmirror:B s0:B s1:B s2:B s3:B vin1:B vin2:B vout1:B vout2:B vps:B vgnd:B
R0 vps vout2 r=1200
R1 vps vout1 r=1200
MN02 vout2 vin2 n3 vgnd nmos l=0.014u nfin=12 nf=2
MN00 vout1 vin1 net1 vgnd nmos l=0.014u nfin=12 nf=2
MN03 n3 vin2 n4 vgnd nmos l=0.014u nfin=12 nf=2
MN01 net1 vin1 n2 vgnd nmos l=0.014u nfin=12 nf=2
Rs2 net6 n3 r=600
MN10 net2 s0 net6 vgnd nmos l=0.014u nfin=12 nf=2
Rs1 n2 net2 r=600
Rs4 net8 n3 r=600
MN12 net4 s2 net8 vgnd nmos l=0.014u nfin=12 nf=2
Rs3 n2 net4 r=600
Cs2 net7 n3 c=1p
MN11 net3 s1 net7 vgnd nmos l=0.014u nfin=12 nf=2
Cs1 n2 net3 c=1p
Cs4 net9 n3 c=1p
MN13 net5 s3 net9 vgnd nmos l=0.014u nfin=12 nf=2
Cs3 n2 net5 c=1p
MN06 n3 vmirror net11 vgnd nmos l=0.014u nfin=12 nf=8
MN04 n2 vmirror net10 vgnd nmos l=0.014u nfin=12 nf=8
MN08 vmirror vmirror net12 vgnd nmos l=0.014u nfin=12 nf=8
MN07 net11 vmirror vgnd vgnd nmos l=0.014u nfin=12 nf=8
MN05 net10 vmirror vgnd vgnd nmos l=0.014u nfin=12 nf=8
MN09 net12 vmirror vgnd vgnd nmos l=0.014u nfin=12 nf=8
.ends
.end
