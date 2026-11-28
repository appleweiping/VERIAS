* AnalogCoder ac_14_opamp
.model nmos_model nmos (kp=0.0001 level=1 vto=0.5)
.model pmos_model pmos (kp=5e-05 level=1 vto=-0.5)
.subckt ac_14_opamp Vinp Vinn Vbias1 Vbias2 Vbias3 Voutp Vout
Vdd Vdd 0 5.0
Vbias1 Vbias1 0 1.0
Vbias2 Vbias2 0 4.0
Vbias3 Vbias3 0 4.0
Vinp Vinp 0 1.25
Vinn Vinn 0 1.25
M1 Drain1 Vinp Source1 Source1 nmos_model l=1e-06 w=5e-05
M2 Drain2 Vinn Source1 Source1 nmos_model l=1e-06 w=5e-05
M5 Source1 Vbias1 0 0 nmos_model l=1e-06 w=5e-05
M6 Drain1 Drain1 Vdd Vdd pmos_model l=1e-06 w=5e-05
M7 Drain2 Drain1 Vdd Vdd pmos_model l=1e-06 w=5e-05
M3 Voutp Drain1 0 0 nmos_model l=1e-06 w=5e-05
M8 Voutp Vbias2 Vdd Vdd pmos_model l=1e-06 w=5e-05
M4 Vout Drain2 0 0 nmos_model l=1e-06 w=5e-05
M9 Vout Vbias3 Vdd Vdd pmos_model l=1e-06 w=5e-05
.ends ac_14_opamp
.end
