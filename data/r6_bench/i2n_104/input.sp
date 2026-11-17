* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_104 VOUT_p V4 VOUT_m VCMFB V1 V2 VIN_p VIN_n V3 VDD
M1 VOUT_p V4 net10 net10 nmos
M2 VOUT_m V4 net1 net1 nmos
M3 net8 VCMFB 0 0 nmos
M4 net11 VCMFB 0 0 nmos
M5 net10 net13 net11 net11 nmos
M6 net1 net12 net8 net8 nmos
M7 net3 V1 0 0 nmos
M8 net5 V2 net3 net3 nmos
M9 net4 VIN_p net5 net5 nmos
M10 net16 VIN_n net5 net5 nmos
M11 VOUT_p net15 net16 net16 pmos
M12 VOUT_m net14 net4 net4 pmos
M13 net16 V3 VDD VDD pmos
M14 net4 V3 VDD VDD pmos
X1 net11 net8 net12 net13 OPAMP_FD
X2 net16 net4 net14 net15 OPAMP_FD
.ends i2n_104
.end
