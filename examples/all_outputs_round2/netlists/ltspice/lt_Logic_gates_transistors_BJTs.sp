* lt_Logic_gates_transistors_BJTs
V1 vcc 0
V2 signal_1 0
V3 signal_2 0
Q1 vcc _u1 _u2 NPN
Q2 _u2 _u3 and_out NPN
R1 and_out 0
R2 _u1 signal_1
R3 _u3 signal_2
Q3 vcc _u4 or_out NPN
Q4 vcc _u5 or_out NPN
R4 or_out 0
R5 _u4 signal_1
R6 _u5 signal_2
Q5 nand_out _u6 _u7 NPN
Q6 _u7 _u8 0 NPN
R7 vcc nand_out
R8 _u6 signal_1
R9 _u8 signal_2
R10 _u9 signal_1
R11 _u9 signal_2
Q7 nor_out _u9 0 NPN
R12 vcc nor_out
.end
