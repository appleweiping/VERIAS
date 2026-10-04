* lt_Logic_gates_diodes_transistors
D1 signal_1 or_out
D2 signal_2 or_out
R1 or_out 0
D3 and_out signal_1
D4 and_out signal_2
R2 vcc and_out
V1 vcc 0
V2 signal_1 0
V3 signal_2 0
R3 vcc not_out
Q1 not_out _u1 0 NPN
R4 _u1 signal_1
R12 vcc xor_out
Q6 xor_out _u2 0 NPN
R13 _u2 _u3
Q7 _u3 _u4 signal_2 NPN
Q8 _u3 _u5 signal_1 NPN
R14 _u5 signal_2
R15 _u4 signal_1
R16 vcc _u3
.end
