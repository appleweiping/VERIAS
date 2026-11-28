* AnalogCoder ac_17_oscillator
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
.subckt ac_17_oscillator Vout
Xop1 Vinp Vinn Vout SingleStageOpamp
R1 Vout n1 10kOhm
C1 n1 Vinp 10nF
R2 Vinp Vbias 10kOhm
C2 Vinp Vbias 10nF
Rf Vout Vinn 10kOhm
Rb Vinn Vbias 1.0kOhm
Vbias Vbias 0 2.5V
.ends ac_17_oscillator
.end
