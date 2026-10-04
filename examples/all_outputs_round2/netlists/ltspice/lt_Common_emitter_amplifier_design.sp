* lt_Common_emitter_amplifier_design
V1 vcc 0
V2 v_signal 0
R1 vcc _u1
R2 _u1 0
R3 _u2 0
R4 vcc _u3
Q1 _u3 _u1 _u2 NPN
C2 _u1 v_signal
R5 vcc _u4
R6 _u4 0
R7 _u5 0
R8 vcc _u6
Q2 _u6 _u4 _u5 NPN
C1 _u4 v_signal
Cb _u5 0
C4 vout_2 _u6
R9 vout_2 0
C5 vout_1 _u3
R10 vout_1 0
R11 vcc _u7
R12 _u7 0
R14 vcc _u8
Q3 _u8 _u7 0 NPN
C3 _u7 v_signal
C6 vout_3 _u8
R15 vout_3 0
R13 v_signal _u9
V3 _u9 0
F1 _u10 0
R16 _u10 0
R17 v_signal _u11
V4 _u11 _u12
F2 _u13 _u12
R18 _u13 0
R19 _u12 0
R20 v_signal 0
R21 v_signal 0
R22 v_signal 0
R23 v_signal 0
.end
