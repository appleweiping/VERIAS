* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_090 Vref IN OUT VDD
X1 net11 Vref net13 OPAMP_SE
M1 net11 IN 0 0 nmos
M2 OUT net13 net11 net11 nmos
C1 OUT 0 cap
I1 VDD OUT DC 0
.ends i2n_090
.end
