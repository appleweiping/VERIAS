.subckt base_Comparator__Comparator_14 VSS P4 Vin+ Vin- Vlatch1 Vlatch2 Vlatch3 Vlatch4 Vout+ Vout- Vref+ Vref-
M8 Vout- Vout+ net156 net156 nmos
M1 net156 Vin+ net158 net158 nmos
M7 Vout+ Vout- net160 net160 nmos
M4 net160 Vref+ net162 net162 nmos
M6 net162 Vlatch1 VSS VSS nmos
M5 net158 Vlatch2 VSS VSS nmos
M3 net156 Vref- net162 net162 nmos
M11 Vout- Vout+ P4 P4 pmos
M10 Vout+ Vout- P4 P4 pmos
M2 net160 Vin- net158 net158 nmos
M12 Vout- Vlatch3 P4 P4 pmos
M9 Vout+ Vlatch4 P4 P4 pmos
.ends base_Comparator__Comparator_14
.end
