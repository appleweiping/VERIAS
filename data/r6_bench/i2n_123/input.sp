* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_123 FCLK_2 COMP FCLK_4 VDD FCLK_3 FCLK_1 VREG VREF
M1 net3 FCLK_2 net2 net2 pmos
M2 net2 net1 COMP COMP pmos
M3 net2 FCLK_4 VDD VDD pmos
M4 COMP net1 VDD VDD pmos
M5 COMP FCLK_4 VDD VDD pmos
M6 net1 COMP VDD VDD pmos
M7 net1 FCLK_3 VDD VDD pmos
M8 net4 FCLK_1 0 0 nmos
M9 net3 VREG net4 net4 nmos
M10 net2 VREF net4 net4 nmos
M11 net1 COMP net3 net3 nmos
M12 VDD FCLK_3 net3 net3 nmos
.ends i2n_123
.end
