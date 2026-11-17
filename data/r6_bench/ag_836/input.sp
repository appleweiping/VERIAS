* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt ag_836 VSS IIN1 IOUT1
M5 net15 net6 VSS VSS nmos4
M4 net6 net6 VSS VSS nmos4
M3 net16 net7 net15 VSS nmos4
M2 net7 net7 net6 VSS nmos4
M1 IOUT1 IIN1 net16 VSS nmos4
M0 IIN1 IIN1 net7 VSS nmos4
.ends ag_836
.end
