* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_058 Vref Vout VDD
X1 Vref net2 net1 OPAMP_SE
R1 net2 0 res
R2 Vout net2 res
M1 Vout net1 VDD VDD pmos
C1 Vout 0 cap
I1 Vout 0 DC 0
.ends i2n_058
.end
