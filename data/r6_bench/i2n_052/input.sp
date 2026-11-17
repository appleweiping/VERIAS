* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_052 OUT VDD VINN VINM VSS VSS1 VSS2 IBIAS
M1 OUT net1 VDD VDD pmos
M2 net3 net6 net5 net5 pmos
M3 net9 net6 net4 net4 pmos
M4 net5 VINN net8 net8 pmos
M5 net4 VINM net8 net8 pmos
M6 net6 net6 net1 net1 pmos
M7 net8 net1 VDD VDD pmos
M8 net1 net1 VDD VDD pmos
M9 OUT net3 VSS VSS nmos
M10 net3 net9 net10 VSS1 nmos
M11 net9 net9 net11 VSS2 nmos
M12 net6 IBIAS VSS VSS nmos
M13 IBIAS IBIAS VSS VSS nmos
R1 net2 net3 res
R2 net10 VSS res
R3 net11 VSS res
C1 net2 OUT cap
.ends i2n_052
.end
