* AnalogCoder ac_03_amplifier
.model nmos_model nmos (kp=0.0001 level=1 vto=0.5)
.subckt ac_03_amplifier Vin Vout
Vdd Vdd 0 5.0
Vin Vin 0 4.0
M1 Vdd Vin Vout 0 nmos_model l=1e-06 w=5e-05
R1 Vout 0 1kOhm
.ends ac_03_amplifier
.end
