* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt ag_493 VSS VIN1 VIN2 VIN3 VIN4 VOUT1 VOUT2 VOUT3 VOUT4
C11 VOUT1 VSS capacitor
C10 VOUT2 VSS capacitor
C9 VOUT4 VSS capacitor
C8 VOUT3 VSS capacitor
C7 VOUT2 net10 capacitor
C0 net10 VIN4 capacitor
C1 net13 VIN3 capacitor
C2 net14 VIN2 capacitor
C3 net15 VIN1 capacitor
C4 VOUT1 net13 capacitor
C5 VOUT4 net14 capacitor
C6 VOUT3 net15 capacitor
R7 VOUT1 net10 resistor
R0 net13 VIN4 resistor
R1 net14 VIN3 resistor
R2 net15 VIN2 resistor
R3 net10 VIN1 resistor
R4 VOUT4 net13 resistor
R5 VOUT3 net14 resistor
R6 VOUT2 net15 resistor
.ends ag_493
.end
