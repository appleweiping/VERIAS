** sch_path: /workspace/n2s-cloud/round5/final-evidence-v2/cdb_wl_adder/native/bundle/cdb_wl_adder.sch
.subckt cdb_wl_adder vin vout vbn vbp vps vgnd
*.PININFO vin:B vout:B vbn:B vbp:B vps:B vgnd:B
R2 vps vout r=500
R1 vbp n3 r=20000
MP1 net2 n3 vps vps pmos l=0.014u nfin=12 nf=3
C1 vin n3 c=48f
MP0 vout n3 net2 vps pmos l=0.014u nfin=12 nf=3
C0 vin n1 c=48f
MN0 vout n1 net1 vgnd nmos l=0.014u nfin=12 nf=3
R0 vbn n1 r=20000
MN1 net1 n1 vgnd vgnd nmos l=0.014u nfin=12 nf=3
.ends
.end
