* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_057 Vout_n Vout_p Vin_p Vin_n
C1 0 Vout_n cap
C2 0 Vout_p cap
C3 net1 Vout_p cap
C4 net2 Vout_n cap
C5 net2 Vin_p cap
C6 net1 Vin_n cap
X1 net1 net2 Vout_n Vout_p OPAMP_FD
.ends i2n_057
.end
