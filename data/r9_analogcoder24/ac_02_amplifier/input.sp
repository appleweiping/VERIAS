* AnalogCoder ac_02_amplifier
.model nmos_model nmos (kp=0.0001 level=1 vto=0.5)
.subckt ac_02_amplifier Vin Vout
Vdd Vdd 0 5.0
Vin Vin 0 1.65
M1 Drain1 Vin 0 0 nmos_model l=1e-06 w=5e-05
R1 Drain1 Vdd 1kOhm
M2 Drain2 Drain1 0 0 nmos_model l=1e-06 w=5e-05
R2 Drain2 Vdd 1kOhm
M3 Vout Drain2 0 0 nmos_model l=1e-06 w=5e-05
R3 Vout Vdd 1kOhm
.ends ac_02_amplifier
.end
