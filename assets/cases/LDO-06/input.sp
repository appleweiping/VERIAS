.subckt base_LDO__LDO_06 VDD VSS Vout Vref
M1 net128 net130 VSS VSS nmos
M6 net133 net131 VSS VSS nmos
M5 net131 net131 VSS VSS nmos
M7 net131 net135 VDD VDD pmos
MPASS Vout net133 VDD VDD pmos
M2 net135 Vref VSS VSS nmos
M3 net128 net128 VDD VDD pmos
M8 net133 net128 VDD VDD pmos
MREG net130 net130 VSS VSS nmos
M4 net135 net128 VDD VDD pmos
RREG net130 VSS
CL Vout VSS
RL Vout VSS
R1 net143 Vout
R2 net130 net143
CM2 net133 Vout
CM1 net135 Vout
.ends base_LDO__LDO_06
.end
