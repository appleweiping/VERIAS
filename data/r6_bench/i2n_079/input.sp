* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_079 vref vin
X1 vref net9 net10 OPAMP_SE
M1 net7 net10 vin vin pmos
R1 net9 0 res
R2 net7 net9 res
I1 net7 0 DC 0
C1 net7 0 cap
.ends i2n_079
.end
