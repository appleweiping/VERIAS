** sch_path: /workspace/n2s-cloud/round7/continuation/align55-review-01/fresh-current-source-replay-05/cdb_wl_linear_equalizer_2_switches/saved/bundle/cdb_wl_linear_equalizer_2_switches.sch
.subckt cdb_wl_linear_equalizer_2_switches vmirror s0 s1 vin1 vin2 vout1 vout2 vps vgnd
*.PININFO vmirror:B s0:B s1:B vin1:B vin2:B vout1:B vout2:B vps:B vgnd:B
R0 vps vout2 r=1200
R1 vps vout1 r=1200
MN02 vout2 vin2 n3 vgnd nmos l=0.014u nfin=12 nf=2
MN00 vout1 vin1 net1 vgnd nmos l=0.014u nfin=12 nf=2
MN03 n3 vin2 n4 vgnd nmos l=0.014u nfin=12 nf=2
MN01 net1 vin1 n2 vgnd nmos l=0.014u nfin=12 nf=2
Rs2 net4 n3 r=600
MN10 net2 s0 net4 vgnd nmos l=0.014u nfin=12 nf=2
Rs1 n2 net2 r=600
Cs2 net5 n3 c=1p
MN11 net3 s1 net5 vgnd nmos l=0.014u nfin=12 nf=2
Cs1 n2 net3 c=1p
MN06 n3 vmirror net7 vgnd nmos l=0.014u nfin=12 nf=8
MN04 n2 vmirror net6 vgnd nmos l=0.014u nfin=12 nf=8
MN08 vmirror vmirror net8 vgnd nmos l=0.014u nfin=12 nf=8
MN07 net7 vmirror vgnd vgnd nmos l=0.014u nfin=12 nf=8
MN05 net6 vmirror vgnd vgnd nmos l=0.014u nfin=12 nf=8
MN09 net8 vmirror vgnd vgnd nmos l=0.014u nfin=12 nf=8
.ends
.end
