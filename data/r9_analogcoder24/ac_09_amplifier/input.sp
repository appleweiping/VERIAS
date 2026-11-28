* AnalogCoder ac_09_amplifier
.model nmos_model nmos (kp=0.0001 level=1 vto=0.5)
.model pmos_model pmos (kp=5e-05 level=1 vto=-0.5)
.subckt ac_09_amplifier Vin Vout
Vdd Vdd 0 5V
Vin Vin 0 1.0
Vbias1 Vbias1 0 4V
Vbias2 Vbias2 0 4V
M1 Drain1 Vin 0 0 nmos_model l=1e-06 w=5e-05
M2 Drain1 Vbias1 Vdd Vdd pmos_model l=1e-06 w=0.0001
M3 Vout Drain1 0 0 nmos_model l=1e-06 w=0.0001
M4 Vout Vbias2 Vdd Vdd pmos_model l=1e-06 w=0.0001
Cc Drain1 Vout 10pF
.ends ac_09_amplifier
.end
