.subckt opamp p0 p1 p2
B_bb p0 p1 I=0
.ends opamp
.subckt base_Bandgap__Bandgap_01 VSS Vref
XU1 net28 net27 net26 opamp
M5 net29 net28 net30 net30 pmos
Rptat net31 net27
M3 net26 net28 net30 net30 pmos
M2 net30 net32 net26 net26 nmos
M1 net32 net32 VSS VSS nmos
M7 net37 net35 net30 net30 pmos
Rs net30 net32
R1 Vref net37
M8 Vref net28 net30 net30 pmos
M4 net27 net28 net30 net30 pmos
Q6 net30 net29 net38 npn
Q7 net35 net38 VSS npn
Q2 VSS VSS net31 pnp
Q5 net29 net29 net39 npn
Rctat net38 VSS
Q1 VSS VSS net26 pnp
M6 net35 net35 net30 net30 pmos
Q3 net39 net39 VSS npn
R2 net37 net40
Q4 net38 net39 VSS npn
Q8 VSS VSS net40 pnp
.ends base_Bandgap__Bandgap_01
.end
