* audited DUT and explicitly supplied common bench
* Explicit diagnostic RC divider fixture; not an ALIGN dataset item
.subckt divider vin vout vss
R1 vin vout 1k
R2 vout vss 2k
C1 vout vss 1p
.ends divider

Vdrive vin 0 DC 1.8 AC 1 PULSE(1.8 0 10n 1n 1n 30n 60n)
Xdut vin vout 0 divider
.end
