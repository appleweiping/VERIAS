** Generated for: hspiceD
** Generated on: Jun 19 10:29:58 2019
** Design library name: ALIGN_circuits_ASAP7nm
** Design cell name: switched_capacitor_filter_spice
** Design view name: schematic


.TEMP 25.0
.OPTION INGOLD=2 ARTIST=2 PSF=2 MEASOUT=1 PARHIER=LOCAL PROBE=0 MARCH=2 ACCURACY=1 POST
** Library name: ALIGN_circuits_ASAP7nm
** Cell name: telescopic_ota
** View name: schematic
.subckt sub1 n1 vdd n2 n3 vss n4 n5 n6 n7 n8
M1 n7 n4 n9 vss nmos_rvt w=270e-9 l=20e-9 nfin=9 nf=4
M2 n8 n4 n10 vss nmos_rvt w=270e-9 l=20e-9 nfin=9 nf=4
M3 n1 n1 vss vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=4
M4 n11 n1 vss vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=6
M5 n10 n2 n11 vss nmos_rvt w=270e-9 l=20e-9 nfin=12 nf=6
M6 n9 n3 n11 vss nmos_rvt w=270e-9 l=20e-9 nfin=12 nf=6
M7 n8 n6 n12 n12 pmos_rvt w=270e-9 l=20e-9 nfin=12 nf=2
M8 n7 n6 n13 n13 pmos_rvt w=270e-9 l=20e-9 nfin=12 nf=2
M9 n12 n5 vdd vdd pmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
M10 n13 n5 vdd vdd pmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
.ends sub1
** End of subcircuit definition.

** Library name: ALIGN_circuits_ASAP7nm
** Cell name: switched_capacitor_filter_spice
** View name: schematic

.subckt sub2 n7 n8 n3 n2 n14 agnd vss vdd
M11 n7 n15 n16 vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
M12 n17 n15 n18 vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
M13 n19 n15 n2 vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
M14 agnd n20 n16 vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
M15 agnd n20 n18 vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
M16 n19 n20 agnd vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
M17 n21 n20 agnd vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
M18 agnd n20 n22 vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
M19 agnd n20 n23 vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
M20 n24 n15 n23 vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
M21 n21 n15 n3 vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
M22 n8 n15 n22 vss nmos_rvt w=270e-9 l=20e-9 nfin=6 nf=2
X1 n14 vdd n24 n17 vss n4 n5 n6 n7 n8 sub1
C1 n8 vss 60e-15
C2 n7 vss 60e-15
C3 n23 n22 30e-15
C4 n24 n8 60e-15
C5 n2 n24 30e-15
C6 n21 n23 60e-15
C7 n17 n7 60e-15
C8 n3 n17 30e-15
C9 n18 n16 30e-15
C10 n19 n18 60e-15
.ends sub2
