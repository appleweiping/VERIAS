* audited DUT and explicitly supplied common bench
** sch_path: /workspace/n2s-cloud/native-harness/mutation_controls/resistor/bundle/divider.sch
.subckt divider vin vout vss
*.PININFO vin:B vout:B vss:B
R1 vin vout 1k
R2 vout vss 2.1k
C1 vout vss 1p
.ends

Vdrive vin 0 DC 1.8 AC 1 PULSE(1.8 0 10n 1n 1n 30n 60n)
Xdut vin vout 0 divider
.end
