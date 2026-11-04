* Explicit diagnostic RC divider fixture; not an ALIGN dataset item
.subckt divider vin vout vss
R1 vin vout 1k
R2 vout vss 2k
C1 vout vss 1p
.ends divider
.end
