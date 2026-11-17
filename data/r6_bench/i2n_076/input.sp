* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_076 VDD vinn vbias VSS vinp
C1 net17 0 cap
C2 net17 net14 cap
M1 net17 net14 VDD VDD pmos
M2 net14 net9 VDD VDD pmos
M3 net9 net9 VDD VDD pmos
M4 net9 vinn net8 net8 nmos
M5 net17 vbias VSS VSS nmos
M6 net8 vbias VSS VSS nmos
M7 net14 vinp net8 net8 nmos
.ends i2n_076
.end
