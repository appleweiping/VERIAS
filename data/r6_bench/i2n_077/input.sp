* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_077 VEE VCC vin vip
Q1 VEE net31 net22 pnp
Q2 net32 net32 VCC pnp
Q3 net17 net9 VCC pnp
Q4 net10 net28 net29 pnp
Q5 net9 net9 VCC pnp
Q6 net28 net32 VCC pnp
Q7 net1 net28 net30 pnp
Q8 net17 net13 net31 npn
Q9 net17 net18 net38 npn
Q10 VCC net17 net18 npn
Q11 net31 net12 net14 npn
Q12 net7 net7 VEE npn
Q13 net28 net7 net23 npn
Q14 net10 net14 VEE npn
Q15 net32 vin net30 npn
Q16 net10 net2 net24 npn
Q17 net32 vip net29 npn
Q18 VCC net1 net2 npn
Q19 net1 net2 net25 npn
Q20 net31 net10 net12 npn
R1 net17 net13 res
R2 net31 net13 res
R3 net9 net7 res
R4 net18 net38 res
R5 net38 net22 res
R6 net14 VEE res
R7 net12 VEE res
R8 net25 VEE res
R9 net23 VEE res
R10 net2 VEE res
R11 net24 VEE res
C1 net17 net10 cap
.ends i2n_077
.end
