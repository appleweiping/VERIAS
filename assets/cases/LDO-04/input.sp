.subckt base_LDO__LDO_04 VDD VSS Vout
M5 net191 net182 VSS VSS nmos
M8 net184 net185 VSS VSS nmos
M10 net186 net187 VDD VDD pmos
M7 net184 net189 net190 net190 pmos
M4 net191 net192 net190 net190 pmos
M9 net186 net184 VSS VSS nmos
M6 net190 net193 VDD VDD pmos
M11 Vout net186 VDD VDD pmos
M1 net193 net193 VDD VDD pmos
M3 net187 net191 VSS VSS nmos
I1 net193 VSS
M2 net187 net187 VDD VDD pmos
RFB2 VSS net189
CL Vout VSS
Re1 net191 net182
Re2 net185 net184
CM net185 Vout
RL Vout VSS
RFB1 net189 Vout
CF net189 VSS
.ends base_LDO__LDO_04
.end
