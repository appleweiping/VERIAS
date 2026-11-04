** sch_path: /workspace/n2s-cloud/native-harness/five_transistor_numeric/bundle/five_transistor_fixture.sch
.subckt five_transistor_fixture vbias vss vdd von vin vip
*.PININFO vbias:B vss:B vdd:B von:B vin:B vip:B
MP5 net1 net1 vdd vdd pch w=8u l=1u
MP4 von net1 vdd vdd pch w=8u l=1u
MN3 net1 vip net2 vss nch w=4u l=1u
MN2 von vin net2 vss nch w=4u l=1u
MN1 net2 vbias vss vss nch w=2u l=1u
.ends
.end
