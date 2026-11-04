* top
*n2s:version 1
*.iopin VCC
*.iopin GND
*.ipin Ibias_1u
*.ipin plus
*.ipin min
*.opin out
.model sg13_hv_nmos nmos
.model sg13_hv_pmos pmos
.subckt top VCC GND Ibias_1u plus min out
MdummyP VCC vbp VCC VCC sg13_hv_pmos w=1u l=2u ng=1 m=2
M9 tail Ibias_1u GND GND sg13_hv_nmos w=1u l=2u ng=1 m=2
M5 vbp vbp VCC VCC sg13_hv_pmos w=2u l=2u ng=2 m=1
M7 vbp plus tail GND sg13_hv_nmos w=3u l=2u ng=3 m=1
M8 out min tail GND sg13_hv_nmos w=3u l=2u ng=3 m=1
M6 out vbp VCC VCC sg13_hv_pmos w=2u l=2u ng=2 m=1
M10 Ibias_1u Ibias_1u GND GND sg13_hv_nmos w=1u l=2u ng=1 m=1
Mdummy1 tail tail tail GND sg13_hv_nmos w=1u l=2u ng=1 m=4
Mdummy0 GND Ibias_1u GND GND sg13_hv_nmos w=1u l=2u ng=1 m=2
.ends top
.end
