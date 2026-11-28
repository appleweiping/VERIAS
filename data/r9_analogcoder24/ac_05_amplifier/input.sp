* AnalogCoder ac_05_amplifier
.model nmos_model nmos (kp=0.0001 level=1 vto=0.5)
.subckt ac_05_amplifier Vin Vbias Vout
Vdd Vdd 0 5.0
Vin Vin 0 1.5
Vbias Vbias 0 2.5
M1 Drain1 Vin 0 0 nmos_model l=1e-06 w=5e-05
M2 Vout Vbias Drain1 0 nmos_model l=1e-06 w=5e-05
R1 Vout Vdd 1kOhm
.ends ac_05_amplifier
.end
