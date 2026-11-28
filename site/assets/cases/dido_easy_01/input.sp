.subckt base_DIDO__dido_easy_01 VDD VSS VIN- VIN+ OUT1 OUT2
I1 TAIL VSS
Q1 OUT2 VIN- TAIL npn
R1 VDD OUT2
R2 VDD OUT1
Q2 OUT1 VIN+ TAIL npn
.ends base_DIDO__dido_easy_01
.end
