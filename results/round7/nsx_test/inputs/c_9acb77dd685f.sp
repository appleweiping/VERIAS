* top
*n2s:version 1
*.iopin vdd
*.opin vout
*.ipin vinp
*.ipin vinn
*.ipin ibias_20u
*.iopin vss
*.ipin d_ena
.model sg13_hv_nmos nmos
.model sg13_hv_pmos pmos
.subckt top vdd vout vinp vinn ibias_20u vss d_ena
M28 net1 d_ena vdd vdd sg13_hv_pmos w=1.5u l=1u ng=1 m=1
M23 net1 vinp net2 vss sg13_hv_nmos w=0.53u l=1u ng=1 m=4
M19 vss vss vss vss sg13_hv_nmos w=0.53u l=0.5u ng=1 m=1
M4 net2 net3 vss vss sg13_hv_nmos w=0.76u l=1u ng=1 m=1
M21 vout net1 vdd vdd sg13_hv_pmos w=1.45u l=1u ng=1 m=1
M34 ibias_20u net3 vss vss sg13_hv_nmos w=3.075u l=1u ng=5 m=1
M5 vss vss vss vss sg13_hv_nmos w=0.76u l=0.5u ng=1 m=1
M26 vss vss vss vss sg13_hv_nmos w=0.53u l=0.5u ng=1 m=1
M11 net1 net1 vdd vdd sg13_hv_pmos w=1.45u l=1u ng=1 m=1
M14 net4 d_ena vdd vdd sg13_hv_pmos w=1.5u l=1u ng=1 m=1
M1 net4 d_ena vss vss sg13_hv_nmos w=0.5u l=1u ng=1 m=1
M22 vout vinn net2 vss sg13_hv_nmos w=0.53u l=1u ng=1 m=4
M25 net3 net4 vss vss sg13_hv_nmos w=0.5u l=1u ng=1 m=1
M10 vss vss vss vss sg13_hv_nmos w=0.5u l=1u ng=1 m=1
M37 vss vss vss vss sg13_hv_nmos w=0.615u l=0.5u ng=1 m=1
M27 vss vss vss vss sg13_hv_nmos w=0.53u l=0.5u ng=1 m=1
M7 vss vss vss vss sg13_hv_nmos w=0.5u l=0.5u ng=1 m=1
M15 vss vss vss vss sg13_hv_nmos w=0.53u l=0.5u ng=1 m=1
M35 vss vss vss vss sg13_hv_nmos w=0.5u l=1u ng=1 m=1
M30 vss vss vss vss sg13_hv_nmos w=0.5u l=0.5u ng=1 m=1
M8 ibias_20u net4 net3 vss sg13_hv_nmos w=0.5u l=1u ng=1 m=1
M16 vss vss vss vss sg13_hv_nmos w=0.5u l=0.5u ng=1 m=1
M33 vss vss vss vss sg13_hv_nmos w=0.5u l=1u ng=1 m=1
M12 vss vss vss vss sg13_hv_nmos w=0.615u l=0.5u ng=1 m=1
M32 vss vss vss vss sg13_hv_nmos w=0.76u l=0.5u ng=1 m=1
M18 vss vss vss vss sg13_hv_nmos w=0.5u l=0.5u ng=1 m=1
M13 vdd vdd vdd vdd sg13_hv_pmos w=1.45u l=0.5u ng=1 m=1
M31 vss vss vss vss sg13_hv_nmos w=0.53u l=0.5u ng=1 m=1
M3 vss vss vss vss sg13_hv_nmos w=0.53u l=0.5u ng=1 m=1
M29 vdd vdd vdd vdd sg13_hv_pmos w=1.45u l=0.5u ng=1 m=1
M36 vss vss vss vss sg13_hv_nmos w=0.5u l=0.5u ng=1 m=1
M2 vss vss vss vss sg13_hv_nmos w=0.5u l=1u ng=1 m=1
M6 vdd vdd vdd vdd sg13_hv_pmos w=1.45u l=0.5u ng=1 m=1
M9 vss vss vss vss sg13_hv_nmos w=0.53u l=0.5u ng=1 m=1
M24 vss vss vss vss sg13_hv_nmos w=0.5u l=0.5u ng=1 m=1
M17 vss vss vss vss sg13_hv_nmos w=0.53u l=0.5u ng=1 m=1
M20 vdd vdd vdd vdd sg13_hv_pmos w=1.45u l=0.5u ng=1 m=1
.ends top
.end
