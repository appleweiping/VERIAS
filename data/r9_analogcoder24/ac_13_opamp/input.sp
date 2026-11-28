* AnalogCoder ac_13_opamp
.model nmos_model nmos (kp=0.0001 level=1 vto=0.5)
.subckt ac_13_opamp Vinp Vinn Vout
Vdd Vdd 0 5.0
Vbias Vbias 0 1.0
Vinp Vinp 0 0.93
Vinn Vinn 0 0.93
M1 Drain1 Vinp SourceCommon SourceCommon nmos_model l=1e-06 w=5e-05
M2 Drain2 Vinn SourceCommon SourceCommon nmos_model l=1e-06 w=5e-05
M3 SourceCommon Vbias 0 0 nmos_model l=1e-06 w=0.0001
R1 Drain1 Vdd 10kOhm
R2 Drain2 Vdd 10kOhm
Rload Vout Drain1 1Ohm
.ends ac_13_opamp
.end
