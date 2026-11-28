.subckt opamp p0 p1 p2 p3
B_bb p0 p1 I=0
.ends opamp
.subckt base_LDO__ldo_easy_03 VSS Vin Vout Vref
MV_1 Vout net3 Vin Vin pmos
XV_2 net3 Vin net4 Vref opamp
RHJ net4 VSS
R1 Vout net4
.ends base_LDO__ldo_easy_03
.end
