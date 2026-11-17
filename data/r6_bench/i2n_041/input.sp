* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_041 VOUT
R1 VOUT 0 res
R2 net1 net3 res
R3 VOUT net2 res
R4 VOUT net1 res
Q1 0 0 net3 pnp
Q2 0 0 net2 pnp
V1 net2 net4 DC 0
X1 net1 net4 VOUT OPAMP_SE
.ends i2n_041
.end
