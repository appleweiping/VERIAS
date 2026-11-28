* AnalogCoder ac_16_oscillator
.subckt SingleStageOpamp Vinp Vinn Vout
Vdd Vdd 0 5.0
Vbias Vbias 0 1.5
M1 Voutp Vinp Source3 Source3 nmos_model l=1e-06 w=5e-05
M2 Vout Vinn Source3 Source3 nmos_model l=1e-06 w=5e-05
M3 Source3 Vbias 0 0 nmos_model l=1e-06 w=0.0001
M4 Voutp Voutp Vdd Vdd pmos_model l=1e-06 w=0.0001
M5 Vout Voutp Vdd Vdd pmos_model l=1e-06 w=0.0001
.model nmos_model nmos (kp=0.0001 level=1 vto=0.5)
.model pmos_model pmos (kp=5e-05 level=1 vto=-0.5)
.ends SingleStageOpamp
.subckt ac_16_oscillator Vout
V1 Vdc 0 2.5V
R1 Vout node1 10kOhm
C1 node1 node2 10nF
R2 node2 node3 10kOhm
C2 node3 node4 10nF
R3 node4 node5 10kOhm
C3 node5 Vdc 10nF
R5 node2 0 10kOhm
Xop node5 Vdc Vout SingleStageOpamp
R4 node1 Vdc 10kOhm
.ends ac_16_oscillator
.end
