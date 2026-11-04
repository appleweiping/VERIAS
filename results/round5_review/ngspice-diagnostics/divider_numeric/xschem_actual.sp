** sch_path: /workspace/n2s-cloud/native-harness/divider_numeric/bundle/divider.sch
.subckt divider vin vout vss
*.PININFO vin:B vout:B vss:B
R1 vin vout 1k
R2 vout vss 2k
C1 vout vss 1p
.ends
.end
