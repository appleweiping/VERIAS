* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt ag_394 VSS VIN1 VOUT1 VCLK1 VCLK2
M3 VIN1 VCLK1 net2 VSS nmos4
M4 net2 VCLK2 VOUT1 VSS nmos4
C1 VOUT1 VSS capacitor
C0 net2 VSS capacitor
.ends ag_394
.end
