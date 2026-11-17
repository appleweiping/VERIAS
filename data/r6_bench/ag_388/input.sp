* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt ag_388 VSS VIN1 VOUT1 VCLK1 VCLK2
M4 VOUT1 VCLK2 VOUT1 VSS nmos4
M3 VIN1 VCLK1 VOUT1 VSS nmos4
C0 VOUT1 VSS capacitor
.ends ag_388
.end
