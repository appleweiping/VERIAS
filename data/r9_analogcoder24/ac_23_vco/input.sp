* AnalogCoder ac_23_vco
.model nmos_model nmos (kp=0.001 level=1 vto=0.4)
.model pmos_model pmos (kp=0.0004 level=1 vto=-0.4)
.subckt op_amp vdd vss in_p in_n vout
M1 v1 v2 vdd vdd pmos_m
M2 v2 v2 vdd vdd pmos_m
M3 vout v2 vdd vdd pmos_m
M4 v3 in_n v1 vdd pmos_m
M5 v4 in_p v1 vdd pmos_m
M6 v3 v3 vss vss nmos_m
M7 v4 v3 vss vss nmos_m
M8 v2 vdd vss vss nmos_m
M9 vout v4 vss vss nmos_m
.model nmos_m nmos (kp=0.00028 level=1 vto=0.4)
.model pmos_m pmos (kp=0.00028 level=1 vto=-0.4)
.ends op_amp
.subckt ac_23_vco vin vout
VVDD vdd 0 1V
Vin vin 0 0.7V
R1 vin op1_n 15kOhm
R2 vin op1_p 30kOhm
R3 nmos_g vout 1kOhm
R4 op1_p 0 30kOhm
R5 nmos_d op1_n 3kOhm
R6 op2_p 0 30kOhm
R7 op2_p vout 30kOhm
C1 op1_n vout_1 0.5nF
M1 nmos_d nmos_g 0 0 nmos_model
X1 vdd 0 op1_p op1_n vout_1 op_amp
X2 vdd 0 op2_p vout_1 vout op_amp
.ends ac_23_vco
.end
