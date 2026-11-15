* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_061 Va VDD Vb
M1 Va net1 VDD VDD pmos
M2 Vb net1 VDD VDD pmos
X1 net4 Va net1 OPAMP_SE
R1 Vb 0 res
R2 Vb net2 res
R3 Va 0 res
D1 net2 0 diode
D2 Va 0 diode
V1 net4 Vb DC 0
.ends i2n_061
.end
