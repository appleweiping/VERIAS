* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_087 Vin_p OUT Vin_n VDD VB
M1 net32 Vin_p net19 net19 nmos
M2 net41 net22 0 0 nmos
M3 OUT net23 net41 net41 nmos
M4 net28 net23 net37 net37 nmos
M5 net35 net24 0 0 nmos
M6 net44 net22 0 0 nmos
M7 net22 net23 net44 net44 nmos
M8 net48 net10 0 0 nmos
M9 net19 net23 net45 net45 nmos
M10 net30 Vin_n net19 net19 nmos
M11 net45 net10 0 0 nmos
M12 net24 net23 net35 net35 nmos
M13 net37 net24 0 0 nmos
M14 net10 net23 net48 net48 nmos
M15 net47 net10 0 0 nmos
M16 net15 net23 net47 net47 nmos
M17 OUT net39 net42 net42 pmos
M18 net28 net39 net43 net43 pmos
M19 net42 net28 VDD VDD pmos
M20 net43 net28 VDD VDD pmos
M21 net22 net39 net32 net32 pmos
M22 net16 net15 net46 net46 pmos
M23 net24 net39 net30 net30 pmos
M24 net30 net40 VDD VDD pmos
M25 net32 net40 VDD VDD pmos
M26 net46 net16 VDD VDD pmos
M27 net23 VB VDD VDD pmos
R1 net23 net10 res
R2 net16 net15 res
.ends i2n_087
.end
