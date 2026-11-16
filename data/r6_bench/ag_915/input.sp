* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt ag_915 VSS VIN1 VIN2 VIN3 VIN4 IOUT1 IOUT2
Q5 net13 VIN2 net11 0 npn
Q4 net10 VIN1 net11 0 npn
Q3 IOUT2 VIN3 net13 0 npn
Q2 IOUT1 VIN4 net13 0 npn
Q1 IOUT2 VIN4 net10 0 npn
Q0 IOUT1 VIN3 net10 0 npn
R0 net11 VSS resistor
.ends ag_915
.end
