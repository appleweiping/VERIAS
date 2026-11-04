** sch_path: /workspace/n2s-cloud/round7/continuation/align55-review-01/fresh-current-source-replay-05/cdb_wl_variable_gain_amplifier_4_level/saved/bundle/cdb_wl_variable_gain_amplifier_4_level.sch
.subckt cdb_wl_variable_gain_amplifier_4_level vmirror s0 s1 vin1 vin2 vout1 vout2 vps vgnd
*.PININFO vmirror:B s0:B s1:B vin1:B vin2:B vout1:B vout2:B vps:B vgnd:B
R1 vps vout1 r=318
R0 vps vout2 r=318
MN00 vout1 vin1 net1 vgnd nmos l=0.014u nfin=12 nf=3
MN02 vout2 vin2 net8 vgnd nmos l=0.014u nfin=12 nf=3
MN08 vout1 vin1 net11 vgnd nmos l=0.014u nfin=12 nf=3
MN10 vout2 vin2 net12 vgnd nmos l=0.014u nfin=12 nf=3
MN16 vout1 vin1 net3 vgnd nmos l=0.014u nfin=12 nf=3
MN18 vout2 vin2 net4 vgnd nmos l=0.014u nfin=12 nf=3
MN01 net1 vin1 vcm vgnd nmos l=0.014u nfin=12 nf=3
MN03 net8 vin2 vcm vgnd nmos l=0.014u nfin=12 nf=3
MN09 net11 vin1 n7 vgnd nmos l=0.014u nfin=12 nf=3
MN11 net12 vin2 n7 vgnd nmos l=0.014u nfin=12 nf=3
MN17 net3 vin1 n12 vgnd nmos l=0.014u nfin=12 nf=3
MN19 net4 vin2 n12 vgnd nmos l=0.014u nfin=12 nf=3
MN12 n7 s0 net13 vgnd nmos l=0.014u nfin=12 nf=3
MN20 n12 s1 net5 vgnd nmos l=0.014u nfin=12 nf=3
MN13 net13 s0 net14 vgnd nmos l=0.014u nfin=12 nf=3
MN21 net5 s1 net6 vgnd nmos l=0.014u nfin=12 nf=3
MN06 vmirror vmirror net10 vgnd nmos l=0.014u nfin=12 nf=8
MN04 vcm vmirror net9 vgnd nmos l=0.014u nfin=12 nf=8
MN14 net14 vmirror net2 vgnd nmos l=0.014u nfin=12 nf=8
MN22 net6 vmirror net7 vgnd nmos l=0.014u nfin=12 nf=8
MN07 net10 vmirror vgnd vgnd nmos l=0.014u nfin=12 nf=8
MN05 net9 vmirror vgnd vgnd nmos l=0.014u nfin=12 nf=8
MN15 net2 vmirror vgnd vgnd nmos l=0.014u nfin=12 nf=8
MN23 net7 vmirror vgnd vgnd nmos l=0.014u nfin=12 nf=8
**** begin user architecture code

.global vdd!
.param b0=vdd
.param b5=0
.param b6=vdd
.param cload=10f
.param ibias=135u
.param rload=318
.param vbias=0.53
.param vdd=0.85

**** end user architecture code
.ends
.end
