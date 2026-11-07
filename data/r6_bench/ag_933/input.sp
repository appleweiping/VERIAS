* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt ag_933 VSS IOUT1 IREF1 IREF2
M3 IREF2 IREF2 VSS VSS nmos4
M2 net13 IREF2 VSS VSS nmos4
M1 IOUT1 IREF1 net13 VSS nmos4
M0 IREF1 IREF1 VSS VSS nmos4
.ends ag_933
.end
