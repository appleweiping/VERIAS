* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt ag_132 VDD VSS VIN1 VOUT1 IB1
M1 VOUT1 VIN1 VSS VSS nmos4
R0 VIN1 VOUT1 resistor
M0 VOUT1 VIN1 IB1 VDD pmos4
C0 IB1 VSS capacitor
.ends ag_132
.end
