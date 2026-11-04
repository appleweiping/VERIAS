* top
*n2s:version 1
*.ipin vtrim0
*.ipin vtrim1
*.ipin vtrim2
*.ipin vtrim3
*.ipin vtrim4
*.opin vfb
*.iopin vout
*.iopin vss
.model rhigh r
.model sg13_lv_nmos nmos
.subckt top vtrim0 vtrim1 vtrim2 vtrim3 vtrim4 vfb vout vss
Rt4 t0 t1 rhigh w=1u l=6.8u m=1 b=0 n2s_b=sub!
Rt1 t2 t3 rhigh w=1u l=27.3u m=1 b=0 n2s_b=sub!
Rt2 t1 t2 rhigh w=1u l=13.6u m=1 b=0 n2s_b=sub!
Msw0 t2 vtrim2 t3 vss sg13_lv_nmos w=20u l=0.13u ng=1 m=1
Msw2 t1 vtrim1 t2 vss sg13_lv_nmos w=20u l=0.13u ng=1 m=1
Rbase vfb t0 rhigh w=1u l=106u m=1 b=0 n2s_b=sub!
Msw4 t4 vtrim4 vss vss sg13_lv_nmos w=20u l=0.13u ng=1 m=1
Rtop vout vfb rhigh w=1u l=212u m=1 b=0 n2s_b=sub!
Rt3 t4 vss rhigh w=1u l=109.1u m=1 b=0 n2s_b=sub!
Rt0 t3 t4 rhigh w=1u l=54.6u m=1 b=0 n2s_b=sub!
Msw3 t0 vtrim0 t1 vss sg13_lv_nmos w=20u l=0.13u ng=1 m=1
Msw1 t3 vtrim3 t4 vss sg13_lv_nmos w=20u l=0.13u ng=1 m=1
.ends top
.end
