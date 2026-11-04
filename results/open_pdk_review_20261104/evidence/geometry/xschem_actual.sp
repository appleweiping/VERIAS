** sch_path: /workspace/n2s-cloud/continuation/open-pdk-review-final-01/geometry/bundle/sky130_inverter.sch
.subckt sky130_inverter vin vout vdd vss
*.PININFO vin:B vout:B vdd:B vss:B
XP vout vin vdd vdd sky130_fd_pr__pfet_01v8 w=2 l=0.15
XN net1 net2 net3 vss sky130_fd_pr__nfet_01v8 w=1 l=0.15
.ends
.end
