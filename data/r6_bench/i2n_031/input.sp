* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_031 Vin2 Vin1 Vout vdd!
M1 net5 Vin2 net1 net1 pmos
M2 net6 Vin1 net1 net1 pmos
M3 Vout net2 vdd! vdd! pmos
M4 net2 net2 vdd! vdd! pmos
M5 net1 net2 vdd! vdd! pmos
M6 Vout net5 0 0 nmos
M7 net5 net6 0 0 nmos
M8 net6 net6 0 0 nmos
M9 net4 net4 0 0 nmos
C1 Vout 0 cap
C2 Vout net5 cap
R1 net2 net4 res
.ends i2n_031
.end
