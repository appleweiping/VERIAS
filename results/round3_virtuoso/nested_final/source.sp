* Explicit repeated two-level hierarchy, no parameter overrides
.subckt divider vin vout vss
R1 vin vout 1k
R2 vout vss 2k
.ends divider
.subckt middle a b vss
Xstage a b vss divider
.ends middle
.subckt top vin out1 out2 vss
Xleft vin out1 vss middle
Xright vin out2 vss middle
.ends top
