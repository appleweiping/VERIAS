* Public minimal divider for native handoff
.subckt divider vin vout vss
V1 vin vss 1.8
R1 vin vout 1k
R2 vout vss 2k
.ends divider
