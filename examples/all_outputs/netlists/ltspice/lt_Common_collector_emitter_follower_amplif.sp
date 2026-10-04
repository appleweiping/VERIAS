* lt_Common_collector_emitter_follower_amplif
Q1 vcc _u1 vout_1 NPN
R1 vout_1 0
V1 v_signal 0
V2 vcc 0
R2 vcc _u1
C1 _u1 v_signal
Q2 vcc _u2 vout_2 NPN
R3 vout_2 0
C2 _u2 v_signal
R4 vcc _u2
R5 _u2 0
R6 _u3 v_signal
R7 _u4 _u3
R8 0 _u5
R10 _u6 _u7
R11 0 _u6
F1 0 _u5
V3 _u4 _u5
V4 _u8 _u7
F2 0 _u6
C3 _u9 vout_1
R9 _u9 0
R12 _u8 v_signal
R13 _u8 0
R14 _u8 0
.end
