* audited DUT and explicitly supplied common bench
* Explicit long-channel diagnostic fixture, not a FinFET/PDK translation
.subckt five_transistor_fixture vbias vss vdd von vin vip
MN1 tail vbias vss vss nch W=2u L=1u
MN2 von vin tail vss nch W=4u L=1u
MN3 vop vip tail vss nch W=4u L=1u
MP4 von vop vdd vdd pch W=8u L=1u
MP5 vop vop vdd vdd pch W=8u L=1u
.ends five_transistor_fixture

Vdd vdd 0 1.8
Vbias vbias 0 0.7
Vinn vin 0 DC 0.9 AC 0.5
Vinp vip 0 DC 0.9 AC 0.5 180
Cload von 0 1p
Xdut vbias 0 vdd von vin vip five_transistor_fixture
.end
