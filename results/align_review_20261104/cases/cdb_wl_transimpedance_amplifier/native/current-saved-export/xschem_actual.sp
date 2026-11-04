** sch_path: /workspace/n2s-cloud/round7/continuation/align55-review-01/fresh-current-source-replay-05/cdb_wl_transimpedance_amplifier/saved/bundle/cdb_wl_transimpedance_amplifier.sch
.subckt cdb_wl_transimpedance_amplifier vin vout vps vgnd
*.PININFO vin:B vout:B vps:B vgnd:B
MP1 net2 vin vps vps pmos m=1 l=14n nfin=12 nf=1
MP0 vout vin net2 vps pmos m=1 l=14n nfin=12 nf=1
R0 vin vout r=100
MN0 vout vin net1 vgnd nmos m=1 l=14n nfin=12 nf=1
MN1 net1 vin vgnd vgnd nmos m=1 l=14n nfin=12 nf=1
.ends
.end
