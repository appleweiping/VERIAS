** Generated for: hspiceD
** Generated on: Jun 19 10:29:58 2019
** Design library name: ALIGN_circuits_ASAP7nm
** Design cell name: switched_capacitor_filter_spice
** Design view name: schematic

** Library name: ALIGN_circuits_ASAP7nm
** Cell name: telescopic_ota
** View name: schematic
.subckt sub1 n1 vdd n2 n3 vss n4
M1 n5 n6 n7 vss nmos_rvt w=270e-9 l=20e-9 nfin=12 nf=6
M2 n7 n6 n8 vss nmos_rvt w=270e-9 l=20e-9 nfin=12 nf=6
M3 n4 n6 n9 vss nmos_rvt w=270e-9 l=20e-9 nfin=12 nf=6
M4 n9 n6 n10 vss nmos_rvt w=270e-9 l=20e-9 nfin=12 nf=6
M5 n1 n1 n11 vss nmos_rvt w=270e-9 l=20e-9 nfin=5 nf=4
M6 n11 n1 vss vss nmos_rvt w=270e-9 l=20e-9 nfin=5 nf=4
M7 n12 n1 n13 vss nmos_rvt w=270e-9 l=20e-9 nfin=5 nf=20
M8 n13 n1 vss vss nmos_rvt w=270e-9 l=20e-9 nfin=5 nf=20
M9 n10 n2 n14 vss nmos_rvt w=270e-9 l=20e-9 nfin=10 nf=14
M10 n14 n2 n12 vss nmos_rvt w=270e-9 l=20e-9 nfin=10 nf=14
M11 n8 n3 n15 vss nmos_rvt w=270e-9 l=20e-9 nfin=10 nf=14
M12 n15 n3 n12 vss nmos_rvt w=270e-9 l=20e-9 nfin=10 nf=14
M13 n4 n16 n17 vdd pmos_rvt w=270e-9 l=20e-9 nfin=8 nf=12
M14 n17 n16 n18 vdd pmos_rvt w=270e-9 l=20e-9 nfin=8 nf=12
M15 n5 n16 n19 vdd pmos_rvt w=270e-9 l=20e-9 nfin=8 nf=12
M16 n19 n16 n20 vdd pmos_rvt w=270e-9 l=20e-9 nfin=8 nf=12
M17 n18 n5 n21 vdd pmos_rvt w=270e-9 l=20e-9 nfin=12 nf=4
M18 n21 n5 vdd vdd pmos_rvt w=270e-9 l=20e-9 nfin=12 nf=4
M19 n20 n5 n22 vdd pmos_rvt w=270e-9 l=20e-9 nfin=12 nf=4
M20 n22 n5 vdd vdd pmos_rvt w=270e-9 l=20e-9 nfin=12 nf=4
M21 n6 n6 n23 vss nmos_rvt w=270e-9 l=20e-9 nfin=3 nf=2
M22 n23 n6 n24 vss nmos_rvt w=270e-9 l=20e-9 nfin=3 nf=2
M23 n24 n6 n25 vss nmos_rvt w=270e-9 l=20e-9 nfin=5 nf=2
M24 n25 n6 n12 vss nmos_rvt w=270e-9 l=20e-9 nfin=5 nf=2
M25 n26 n1 n27 vss nmos_rvt w=270e-9 l=20e-9 nfin=5 nf=2
M26 n27 n1 vss vss nmos_rvt w=270e-9 l=20e-9 nfin=5 nf=2
M27 n26 n26 n28 vdd pmos_rvt w=270e-9 l=20e-9 nfin=5 nf=2
M28 n28 n26 vdd vdd pmos_rvt w=270e-9 l=20e-9 nfin=5 nf=2
M29 n6 n26 n29 vdd pmos_rvt w=270e-9 l=20e-9 nfin=5 nf=2
M30 n29 n26 vdd vdd pmos_rvt w=270e-9 l=20e-9 nfin=5 nf=2
M31 n16 n1 n30 vss nmos_rvt w=270e-9 l=20e-9 nfin=5 nf=2
M32 n30 n1 vss vss nmos_rvt w=270e-9 l=20e-9 nfin=5 nf=2
M33 n16 n16 n31 vdd pmos_rvt w=270e-9 l=20e-9 nfin=3 nf=2
M34 n31 n16 n32 vdd pmos_rvt w=270e-9 l=20e-9 nfin=3 nf=2
M35 n32 n16 n33 vdd pmos_rvt w=270e-9 l=20e-9 nfin=5 nf=2
M36 n33 n16 vdd vdd pmos_rvt w=270e-9 l=20e-9 nfin=5 nf=2
.ends sub1
** End of subcircuit definition.

.END
