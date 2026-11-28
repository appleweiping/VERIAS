.subckt base_Bandgap__Bandgap_15 VDD VSS ref1 ref2
Iptat net72 VSS
M2 net74 net75 net71 net71 pmos
Mp4 net72 net72 VDD VDD pmos
Mp3 net77 net72 VDD VDD pmos
R22 ref2 ref1
Mp6 net71 net72 VDD VDD pmos
Mn2 net69 net74 VSS VSS nmos
M7 net77 net69 VSS VSS nmos
R11 VSS ref1
Mn1 net74 net74 VSS VSS nmos
R3_1 net84 ref2
R1 net84 net70
Q1 net70 net70 VSS npn
Rz net86 net77
Mp5 net84 net72 VDD VDD pmos
Q3 VSS net77 net84 pnp
Q2 net88 net88 VSS npn
R2 net75 net84
Cc net69 net86
R3_2 net75 net88
Mp2 net69 net70 net71 net71 pmos
.ends base_Bandgap__Bandgap_15
.end
