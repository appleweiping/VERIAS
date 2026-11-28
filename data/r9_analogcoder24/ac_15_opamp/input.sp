* AnalogCoder ac_15_opamp
.model nmos_model nmos (kp=0.0001 level=1 vto=0.5)
.model pmos_model pmos (kp=5e-05 level=1 vto=-0.5)
.subckt ac_15_opamp Vinp Vinn Vbias1 Vbias2 Vbias3 Vbias4 Voutp Vout
Vdd Vdd 0 5.0
Vbias1 Vbias1 0 1.5
Vbias2 Vbias2 0 3.5
Vbias3 Vbias3 0 4.0
Vbias4 Vbias4 0 1.0
Vinp Vinp 0 1.48
Vinn Vinn 0 1.48
M1 Drain1 Vinp Source1 Source1 nmos_model l=1e-06 w=5e-05
M2 Drain2 Vinn Source1 Source1 nmos_model l=1e-06 w=5e-05
M3 Voutp Vbias1 Drain1 Drain1 nmos_model l=1e-06 w=5e-05
M4 Vout Vbias1 Drain2 Drain2 nmos_model l=1e-06 w=5e-05
M5 Voutp Vbias2 Source3 Source3 pmos_model l=1e-06 w=0.0001
M6 Vout Vbias2 Source4 Source4 pmos_model l=1e-06 w=0.0001
M7 Source3 Vbias3 Vdd Vdd pmos_model l=1e-06 w=0.0001
M8 Source4 Vbias3 Vdd Vdd pmos_model l=1e-06 w=0.0001
M9 Source1 Vbias4 0 0 nmos_model l=1e-06 w=5e-05
.ends ac_15_opamp
.end
