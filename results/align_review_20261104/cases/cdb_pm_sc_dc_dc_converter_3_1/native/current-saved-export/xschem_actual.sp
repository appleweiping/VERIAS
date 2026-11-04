** sch_path: /workspace/n2s-cloud/round7/continuation/align55-review-01/fresh-current-source-replay-05/cdb_pm_sc_dc_dc_converter_3_1/saved/bundle/cdb_pm_sc_dc_dc_converter_3_1.sch
.subckt cdb_pm_sc_dc_dc_converter_3_1 phi1 phi2 phi2_bar vout vin vss vdd
*.PININFO phi1:B phi2:B phi2_bar:B vout:B vin:B vss:B vdd:B
xp3 net4 phi2 vout vdd pmos m=1 l=14e-9 nfin=40 nf=10
c0 net4 net03 200e-12
xp5 net2 phi2 vout vdd pmos m=1 l=14e-9 nfin=40 nf=10
xp0 vin phi1 net4 vdd pmos m=1 l=14e-9 nfin=40 nf=10
xp1 net2 phi1 net03 vdd pmos m=1 l=14e-9 nfin=40 nf=10
xp2 net1 phi1 vout vdd pmos m=1 l=14e-9 nfin=40 nf=10
c1 net2 net1 200e-12
xn0 net1 phi2_bar 0 vss nmos m=1 l=14e-9 nfin=40 nf=10
xp4 net03 phi2_bar 0 vss nmos m=1 l=14e-9 nfin=40 nf=10
.ends
.end
