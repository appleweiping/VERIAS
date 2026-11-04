* audited DUT and explicitly supplied common bench
** sch_path: /workspace/n2s-cloud/native-harness/five_transistor_numeric/bundle/five_transistor_fixture.sch
.subckt five_transistor_fixture vbias vss vdd von vin vip
*.PININFO vbias:B vss:B vdd:B von:B vin:B vip:B
MP5 net1 net1 vdd vdd pch w=8u l=1u
MP4 von net1 vdd vdd pch w=8u l=1u
MN3 net1 vip net2 vss nch w=4u l=1u
MN2 von vin net2 vss nch w=4u l=1u
MN1 net2 vbias vss vss nch w=2u l=1u
.ends

Vdd vdd 0 1.8
Vbias vbias 0 0.7
Vinn vin 0 DC 0.9 AC 0.5
Vinp vip 0 DC 0.9 AC 0.5 180
Cload von 0 1p
Xdut vbias 0 vdd von vin vip five_transistor_fixture
.end
