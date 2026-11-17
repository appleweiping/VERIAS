* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_029 vdd! Vref
M1 net9 net2 vdd! vdd! pmos
M2 Vref net4 net9 net9 pmos
M3 net2 net4 net8 net8 pmos
M4 net8 net2 vdd! vdd! pmos
M5 net7 net2 vdd! vdd! pmos
M6 net1 net4 net7 net7 pmos
M7 net18 net2 vdd! vdd! pmos
M8 net17 net4 net18 net18 pmos
M9 net4 net4 vdd! vdd! pmos
M10 net13 net4 net16 net16 pmos
M11 net16 net2 vdd! vdd! pmos
M12 net15 0 net14 net14 pmos
M13 net14 0 vdd! vdd! pmos
M14 net10 net1 net11 net11 nmos
M15 net2 net13 net10 net10 nmos
M16 net6 net1 net5 net5 nmos
M17 net1 net13 net6 net6 nmos
M18 net17 net17 0 0 nmos
M19 net4 net17 0 0 nmos
M20 net13 net13 net20 net20 nmos
M21 net15 net1 0 0 nmos
M22 net4 net15 0 0 nmos
M23 net2 net15 0 0 nmos
R1 net11 net12 res
R2 Vref net3 res
Q1 0 0 net20 pnp
Q2 0 0 net5 pnp
Q3 0 0 net12 pnp
Q4 0 0 net3 pnp
.ends i2n_029
.end
