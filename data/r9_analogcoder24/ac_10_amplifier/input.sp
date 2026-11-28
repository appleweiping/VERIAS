* AnalogCoder ac_10_amplifier
.model nmos_model nmos (kp=0.0001 level=1 vto=0.5)
.model pmos_model pmos (kp=5e-05 level=1 vto=-0.5)
.subckt ac_10_amplifier Vin Vout
Vdd Vdd 0 5.0
Vin Vin 0 2.5
M1 Vout Vin 0 0 nmos_model l=1e-06 w=5e-05
M2 Vout Vout Vdd Vdd pmos_model l=1e-06 w=0.0001
.ends ac_10_amplifier
.end
