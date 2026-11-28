.subckt base_Comparator__Comparator_12 VDD VSS Vbias Vin+ Vin- Vout
M2 net30 Vin+ net29 net29 nmos
M5 net29 Vbias VSS VSS nmos
M7 Vout Vbias VSS VSS nmos
M4 net30 net27 VDD VDD pmos
M3 net27 net27 VDD VDD pmos
M6 Vout net30 VDD VDD pmos
M1 net27 Vin- net29 net29 nmos
.ends base_Comparator__Comparator_12
.end
