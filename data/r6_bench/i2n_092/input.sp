* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_092 Vout_n Vout_p VDD VCMFB Vin_n Vin_p
X1 net11 net13 net14 net19 OPAMP_FD
X2 net18 net7 net15 net17 OPAMP_FD
M1 Vout_n net15 net7 net7 pmos
M2 Vout_p net17 net18 net18 pmos
M3 net18 net22 VDD VDD pmos
M4 net7 net22 VDD VDD pmos
M5 net9 VCMFB 0 0 nmos
M6 net11 Vin_n net9 net9 nmos
M7 net13 Vin_p net9 net9 nmos
M8 Vout_p net19 net11 net11 nmos
M9 Vout_n net14 net13 net13 nmos
.ends i2n_092
.end
