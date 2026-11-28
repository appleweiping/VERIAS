.subckt base_DISO__diso_medium_02 VDD VSS IN OUT GND
M2 A OUT TAIL TAIL nmos
IBIAS BIAS VSS
M13 A A VDD VDD pmos
M1_1 B IN TAIL TAIL nmos
ITAIL TAIL VSS
M4 B A VDD VDD pmos
M6 VSS BIAS B B pmos
M7 BIAS A VDD VDD pmos
M1_2 OUT B VDD VDD pmos
M5 VSS BIAS A A pmos
.ends base_DISO__diso_medium_02
.end
