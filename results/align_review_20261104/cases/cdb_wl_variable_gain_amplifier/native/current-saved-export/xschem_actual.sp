** sch_path: /workspace/n2s-cloud/round7/continuation/align55-review-01/fresh-current-source-replay-05/cdb_wl_variable_gain_amplifier/saved/bundle/cdb_wl_variable_gain_amplifier.sch
.subckt cdb_wl_variable_gain_amplifier vmirror s0 vin1 vin2 vout1 vout2 vps vgnd
*.PININFO vmirror:B s0:B vin1:B vin2:B vout1:B vout2:B vps:B vgnd:B
R0 vps vout2 r=318
R1 vps vout1 r=318
MN02 vout2 vin2 net3 vgnd nmos l=0.014u nfin=12 nf=3
MN00 vout1 vin1 net1 vgnd nmos l=0.014u nfin=12 nf=3
MN08 vout1 vin1 net6 vgnd nmos l=0.014u nfin=12 nf=3
MN10 vout2 vin2 net7 vgnd nmos l=0.014u nfin=12 nf=3
MN03 net3 vin2 vcm vgnd nmos l=0.014u nfin=12 nf=3
MN01 net1 vin1 vcm vgnd nmos l=0.014u nfin=12 nf=3
MN09 net6 vin1 n7 vgnd nmos l=0.014u nfin=12 nf=3
MN11 net7 vin2 n7 vgnd nmos l=0.014u nfin=12 nf=3
MN12 n7 s0 net8 vgnd nmos l=0.014u nfin=12 nf=3
MN13 net8 s0 net9 vgnd nmos l=0.014u nfin=12 nf=3
MN06 vmirror vmirror net5 vgnd nmos l=0.014u nfin=12 nf=8
MN04 vcm vmirror net4 vgnd nmos l=0.014u nfin=12 nf=8
MN14 net9 vmirror net2 vgnd nmos l=0.014u nfin=12 nf=8
MN07 net5 vmirror vgnd vgnd nmos l=0.014u nfin=12 nf=8
MN05 net4 vmirror vgnd vgnd nmos l=0.014u nfin=12 nf=8
MN15 net2 vmirror vgnd vgnd nmos l=0.014u nfin=12 nf=8
.ends
.end
