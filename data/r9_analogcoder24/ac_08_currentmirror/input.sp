* AnalogCoder ac_08_currentmirror
.model nmos_model nmos (kp=0.0001 level=1 vto=0.5)
.subckt ac_08_currentmirror Vbias Vout
Vdd Vdd 0 5.0
Vbias Vbias 0 1.5
M1 Vout Vbias 0 0 nmos_model l=1e-06 w=5e-05
R1 Vout Vdd 1kOhm
.ends ac_08_currentmirror
.end
