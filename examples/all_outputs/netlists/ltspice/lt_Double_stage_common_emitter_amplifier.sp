* lt_Double_stage_common_emitter_amplifier
C1 _u1 _u2
R1 vcc _u1
R2 _u1 0
R3 vcc vout_stage1
R4 _u3 0
C2 _u3 0
Q1 vout_stage1 _u1 _u3 NPN
V_signal _u2 0
V2 vcc 0
C3 _u4 vout_stage1
R5 vcc _u4
R6 _u4 0
R7 vcc vout
Q2 vout _u4 _u5 NPN
R8 _u5 0
R9 _u6 0
C4 _u5 _u6
.end
