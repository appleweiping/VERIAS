* AnalogCoder ac_12_currentmirror
.model nmos_model nmos (kp=0.0001 level=1 vto=0.5)
.subckt ac_12_currentmirror Iref Iout
Vdd Vdd 0 5.0
Iref Vdd Iref 1mA
M1 Iref Iref Source2 Source2 nmos_model l=1e-06 w=5e-05
M2 Source2 Iref 0 0 nmos_model l=1e-06 w=5e-05
M3 Iout Iref Source4 Source4 nmos_model l=1e-06 w=5e-05
M4 Source4 Iref 0 0 nmos_model l=1e-06 w=5e-05
R1 Iout Vdd 1kOhm
.ends ac_12_currentmirror
.end
