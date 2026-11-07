* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt ag_672 VSS IIN1 IOUT1
M3 IIN1 IIN1 net6 VSS nmos4
M2 net6 net6 VSS VSS nmos4
M1 IOUT1 IIN1 net12 VSS nmos4
M0 net12 net6 VSS VSS nmos4
.ends ag_672
.end
