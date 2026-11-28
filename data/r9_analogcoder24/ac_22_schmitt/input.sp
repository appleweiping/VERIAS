* AnalogCoder ac_22_schmitt
.model nmos_model nmos (kp=0.0001 level=1 vto=0.5)
.model pmos_model pmos (kp=5e-05 level=1 vto=-0.5)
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
.subckt ac_22_schmitt Vin Vout
Xopamp non_inverting inverting Vout SingleStageOpamp
Rf non_inverting Vout 20kOhm
R1 Vin non_inverting 10kOhm
R2 inverting 0 10kOhm
R3 Vdd inverting 10kOhm
Vdd Vdd 0 5.0V
Vin Vin 0 1.0V
.ends ac_22_schmitt
.end
