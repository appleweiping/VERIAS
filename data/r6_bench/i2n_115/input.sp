* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_115 netx VDD1 VDD2 VDD3
X1 net2 net3 net1 OPAMP_SE
D1 net4 0 diode
D2 net3 0 diode
R1 net2 net4 res
M1 netx net1 VDD1 VDD1 pmos
M2 net3 net1 VDD2 VDD2 pmos
M3 net2 net1 VDD3 VDD3 pmos
.ends i2n_115
.end
