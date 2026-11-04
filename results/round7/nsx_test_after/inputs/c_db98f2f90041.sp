* top
*n2s:version 1
*.ipin Vs
*.opin Vg
*.iopin VDIG
*.iopin VSS
.model sg13_hv_nmos nmos
.model sg13_hv_pmos pmos
.subckt top Vs Vg VDIG VSS
MD7 net4 net3 VDIG VDIG sg13_hv_pmos w=1u l=0.45u ng=1 m=32
M2 VDIG VDIG VDIG VDIG sg13_hv_pmos w=1.0u l=0.45u ng=1 m=16
MD9 VSS net1 net2 VSS sg13_hv_nmos w=1u l=0.45u ng=1 m=4
MD11 VSS net3 net4 VSS sg13_hv_nmos w=1u l=0.45u ng=1 m=16
MD12 VSS Vs VgM1M2 VSS sg13_hv_nmos w=1u l=0.45u ng=1 m=1
M3 VgM1M2 VSS VSS VSS sg13_hv_nmos w=1.0u l=0.45u ng=1 m=1
MD1 VSS net2 net3 VSS sg13_hv_nmos w=1u l=0.45u ng=1 m=8
MD5 net1 VgM1M2 VDIG VDIG sg13_hv_pmos w=1u l=0.45u ng=1 m=4
MD2 Vg net4 VDIG VDIG sg13_hv_pmos w=1u l=0.45u ng=1 m=64
MD3 net3 net2 VDIG VDIG sg13_hv_pmos w=1u l=0.45u ng=1 m=16
MD10 VSS VgM1M2 net1 VSS sg13_hv_nmos w=1u l=0.45u ng=1 m=2
M1 VSS VSS VSS VSS sg13_hv_nmos w=1.0u l=0.45u ng=1 m=78
MD6 VSS net4 Vg VSS sg13_hv_nmos w=1u l=0.45u ng=1 m=32
MD4 net2 net1 VDIG VDIG sg13_hv_pmos w=1u l=0.45u ng=1 m=8
MD8 VgM1M2 Vs VDIG VDIG sg13_hv_pmos w=1u l=0.45u ng=1 m=2
.ends top
.end
