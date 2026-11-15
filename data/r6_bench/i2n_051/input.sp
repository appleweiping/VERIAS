* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_051 VDD_x Vip Vin Vbp Vbp_1 Vbn_1 Vbn VDD
M1 net1 net21 VDD_x VDD_x pmos
M2 net18 net21 net19 net19 pmos
M3 net2 net18 net9 net9 pmos
M4 net21 net17 net9 net9 pmos
M5 net8 Vip net12 net12 pmos
M6 net7 Vin net12 net12 pmos
M7 net6 net17 net14 net14 pmos
M8 net16 net16 VDD_x VDD_x pmos
M9 net20 net20 VDD_x VDD_x pmos
M10 net19 Vbp VDD_x VDD_x pmos
M11 net9 net6 VDD_x VDD_x pmos
M12 net14 net6 VDD_x VDD_x pmos
M13 net12 Vbp_1 VDD_x VDD_x pmos
M14 net1 net2 0 0 nmos
M15 net3 net2 net4 net4 nmos
M16 net4 Vbn_1 0 0 nmos
M17 net11 net11 0 0 nmos
M18 net8 Vbn 0 0 nmos
M19 net7 Vbn 0 0 nmos
M20 net10 net10 0 0 nmos
M21 net2 net5 net8 net8 nmos
M22 net21 net3 net8 net8 nmos
M23 net6 net5 net7 net7 nmos
R1 net20 net18 res
R2 net3 net11 res
R3 net5 net10 res
R4 net16 net17 res
I1 VDD net3 DC 0
I2 VDD net5 DC 0
I3 net17 0 DC 0
I4 net18 0 DC 0
.ends i2n_051
.end
