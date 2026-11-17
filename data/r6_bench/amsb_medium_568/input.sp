* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt amsb_medium_568 VDD VSS CK A B Q
M2 net32 CK net20 VSS nmos
M6 net29 net20 VSS VSS nmos
M3 net20 B net35 VSS nmos
M8 Q net29 VSS VSS nmos
M9 net35 A VSS VSS nmos
M1 net32 B VDD VDD pmos
M7 Q net30 VDD VDD pmos
M4 net30 net32 VDD VDD pmos
M5 net29 CK net30 VDD pmos
M10 net32 A VDD VDD pmos
.ends amsb_medium_568
.end
