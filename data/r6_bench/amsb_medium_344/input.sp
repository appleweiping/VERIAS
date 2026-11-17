* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt amsb_medium_344 VDD VSS VIN VOUT
MB2 net05 net02 VSS VSS nmos
M11 VOUT net02 VSS VSS nmos
MB1 net02 net02 VSS VSS nmos
RZ net011 VIN resistor
RS VDD net013 resistor
CE VDD VIN capacitor
CL VOUT VSS capacitor
CC VOUT net011 capacitor
M9 VOUT VIN VDD VDD pmos
MB3 net02 net05 VDD VDD pmos
MB4 net05 net05 net013 VDD pmos
.ends amsb_medium_344
.end
