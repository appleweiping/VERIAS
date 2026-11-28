* AnalogCoder ac_04_amplifier
.model nmos_model nmos (kp=0.0001 level=1 vto=0.5)
.subckt ac_04_amplifier Vin Vbias Vout
Vdd Vdd 0 5.0
Vbias Vbias 0 1.5
Vin Vin 0 0.0
M1 Vout Vbias Vin Vin nmos_model l=1e-06 w=5e-05
R1 Vout Vdd 1kOhm
.ends ac_04_amplifier
.end
