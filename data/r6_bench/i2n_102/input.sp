* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_102 VREF VDD VOUT VBIAS
X1 VREF net1 net3 OPAMP_SE
M1 net2 net2 VDD VDD pmos
M2 net4 net2 VDD VDD pmos
M3 VOUT net4 VDD VDD pmos
R1 net1 0 res
R2 VOUT net1 res
M4 net2 net3 0 0 nmos
M5 net4 VBIAS 0 0 nmos
I1 VOUT 0 DC 0
.ends i2n_102
.end
