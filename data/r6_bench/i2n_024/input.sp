* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_024 vdd!
M1 net1 net10 0 0 nmos
M2 net9 net10 0 0 nmos
M3 net10 net8 0 0 nmos
M4 net9 net8 0 0 nmos
M5 net8 net8 0 0 nmos
M6 net7 net7 0 0 nmos
M7 net6 net7 0 0 nmos
M8 net5 net5 0 0 nmos
M9 net3 net5 0 0 nmos
M10 net1 net3 0 0 nmos
M11 net36 net9 net33 net33 pmos
M12 net33 net1 vdd! vdd! pmos
M13 net29 net1 vdd! vdd! pmos
M14 net28 net9 net29 net29 pmos
M15 net25 net9 net23 net23 pmos
M16 net23 net1 vdd! vdd! pmos
M17 net1 net6 vdd! vdd! pmos
M18 net18 net6 vdd! vdd! pmos
M19 net3 net21 net18 net18 pmos
M20 net5 net19 net18 net18 pmos
M21 net6 net6 vdd! vdd! pmos
M22 net7 net9 net16 net16 pmos
M23 net16 net1 vdd! vdd! pmos
M24 net15 net1 vdd! vdd! pmos
M25 net8 net9 net15 net15 pmos
M26 net9 net9 vdd! vdd! pmos
M27 net13 0 vdd! vdd! pmos
M28 net10 0 net13 net13 pmos
R1 net3 net4 res
R2 net25 net21 res
R3 net21 0 res
R4 net25 net2 res
R5 net19 0 res
R6 net28 net19 res
R7 net36 0 res
C1 net4 net1 cap
Q1 0 0 net2 pnp
Q2 0 0 net28 pnp
.ends i2n_024
.end
