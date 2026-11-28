* AnalogCoder ac_21_subtractor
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
.subckt ac_21_subtractor Vin1 Vin2 Vout
Vinput1 Vin1 0 2.75V
Vinput2 Vin2 0 5.0V
R1 Vin1 Vinn 10kOhm
R2 Vin2 Vinp 10kOhm
R3 Vinn Vout 10kOhm
R4 Vinp 0 10kOhm
Xopamp Vinp Vinn Vout SingleStageOpamp
.ends ac_21_subtractor
.end
