* top
*n2s:version 1
*.iopin vdd
*.ipin en_n
*.iopin inout_1
*.iopin inout_2
*.ipin en_p
*.iopin vss
.model ntap1 r
.model ptap1 r
.model sg13_lv_nmos nmos
.model sg13_lv_pmos pmos
.subckt top vdd en_n inout_1 inout_2 en_p vss
M1 inout_1 en_n inout_2 net2 sg13_lv_pmos w=200.0u l=0.130u ng=20 m=1
M2 inout_1 en_p inout_2 net1 sg13_lv_nmos w=200.0u l=0.130u ng=20 m=1
R1 vss net1 ptap1 r=262.8 w=0.78e-6 l=0.78e-6
R2 vdd net2 ntap1 r=262.8 w=0.78e-6 l=0.78e-6
.ends top
.end
