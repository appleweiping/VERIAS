* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_105 VOUT_p VOUT_n V2 VDD VIN_p VIN_n V1 VCMFB
M1 VOUT_p net7 net4 net4 pmos
M2 VOUT_n net6 net3 net3 pmos
M3 net4 V2 VDD VDD pmos
M4 net3 V2 VDD VDD pmos
M5 net1 VIN_p net5 net5 pmos
M6 net2 VIN_n net5 net5 pmos
M7 net5 V1 VDD VDD pmos
M8 net2 VCMFB 0 0 nmos
M9 net1 VCMFB 0 0 nmos
M10 VOUT_p net9 net2 net2 nmos
M11 VOUT_n net8 net1 net1 nmos
X1 net2 net1 net8 net9 OPAMP_FD
X2 net4 net3 net6 net7 OPAMP_FD
.ends i2n_105
.end
