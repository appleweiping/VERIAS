.subckt base_SISO__SISO_04 VDD VSS Vin Vont
M2 net38 net39 Vont Vont nmos
M1 Vont Vin VSS VSS nmos
M3 VDD net43 net38 net38 nmos
M4 net44 net44 net39 net39 nmos
M5 net45 net45 net43 net43 nmos
C2 net43 Vont
C1 net39 Vont
.ends base_SISO__SISO_04
.end
