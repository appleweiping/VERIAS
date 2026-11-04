** sch_path: /workspace/n2s-cloud/native-harness/mutation_controls/port/bundle/divider.sch
.subckt divider vin vss
*.PININFO vin:B vss:B
R1 vin net1 1k
R2 net1 vss 2k
C1 net1 vss 1p
.ends
.end
