* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_120 Vo Vin
X1 net2 Vo AMP1
X2 net1 net2 AMP1
X3 Vin net1 AMP1
C1 Vo 0 cap
C2 net2 0 cap
C3 net1 0 cap
C4 net1 Vo cap
C5 net2 Vo cap
R1 Vo 0 res
R2 net2 0 res
R3 net1 0 res
.ends i2n_120
.end
