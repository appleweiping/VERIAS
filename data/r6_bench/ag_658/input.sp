* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt ag_658 VDD VSS VIN1 VIN2 VOUT1 VOUT2 VB1 IB1
Q6 net05 VSS net010 0 npn
Q5 net04 VIN1 net09 0 npn
Q4 VOUT2 VB1 net011 0 npn
Q3 VOUT1 VIN2 net012 0 npn
Q1 VOUT1 VB1 net014 0 npn
Q2 VOUT2 VIN2 net013 0 npn
R8 IB1 net010 resistor
R7 net09 IB1 resistor
R6 net012 net04 resistor
R5 net011 net04 resistor
R4 net013 net05 resistor
R3 net014 net05 resistor
R2 VDD VOUT1 resistor
R1 VDD VOUT2 resistor
.ends ag_658
.end
