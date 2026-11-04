** sch_path: /workspace/n2s-cloud/continuation/open-pdk-authorized-alias-closure-01/positive/bundle/sky130_inverter.sch
**.subckt sky130_inverter vin vout vdd vss
*.iopin vin
*.iopin vout
*.iopin vdd
*.iopin vss
XP vout vin vdd vdd sky130_fd_pr__pfet_01v8 w=2 l=0.15
XN vout vin vss vss sky130_fd_pr__nfet_01v8 w=1 l=0.15
**.ends
.end
