* lt_AM_modulator_bjt
V1 vcc 0
V2 vcarrier 0
V3 vmodulating 0
R1 vcc _u1
R2 _u1 0
C1 _u1 vcarrier
Q1 _u2 _u1 _u3 NPN
R3 vcc _u2
R4 _u3 vmodulating
C2 _u3 0
C3 _u4 _u2
R5 _u4 0
.end
