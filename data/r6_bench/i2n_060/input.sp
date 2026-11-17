* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_060 Vout _5V _m5V V_p V_m
Q1 Vout net4 _5V pnp
Q2 0 net2 net1 pnp
Q3 net4 net1 _5V pnp
Q4 net2 net1 _5V pnp
Q5 Vout net5 _m5V npn
Q6 net5 net5 _m5V npn
Q7 net3 net5 _m5V npn
Q8 net4 V_p net3 npn
Q9 net2 V_m net3 npn
R1 0 net5 res
.ends i2n_060
.end
