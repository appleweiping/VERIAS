** sch_path: /workspace/n2s-cloud/round7/continuation/align55-review-01/fresh-current-source-replay-05/cdb_wl_single_to_differential_converter/saved/bundle/cdb_wl_single_to_differential_converter.sch
.subckt cdb_wl_single_to_differential_converter vin vb vd vs vps vgnd
*.PININFO vin:B vb:B vd:B vs:B vps:B vgnd:B
R0 vb n1 r=20000
R1 vps vd r=900
C0 vin n1 c=50f
MN0 vd n1 net1 vgnd nmos l=0.014u nfin=12 nf=3
MN1 net1 n1 vs vgnd nmos l=0.014u nfin=12 nf=3
R2 vs vgnd r=900
.ends
.end
