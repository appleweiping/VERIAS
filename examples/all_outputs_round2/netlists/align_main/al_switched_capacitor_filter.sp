* switched_capacitor_filter
m0 voutn phi1 net67 vss NMOS
m7 net66 phi1 net63 vss NMOS
m6 net72 phi1 vinn vss NMOS
m3 agnd phi2 net67 vss NMOS
m5 agnd phi2 net63 vss NMOS
m4 net72 phi2 agnd vss NMOS
m8 net60 phi2 agnd vss NMOS
m11 agnd phi2 net68 vss NMOS
m9 agnd phi2 net62 vss NMOS
m10 net64 phi1 net62 vss NMOS
m12 net60 phi1 vinp vss NMOS
m14 voutp phi1 net68 vss NMOS
Mxi0_m9 voutn vbiasn xi0_net8 vss NMOS
Mxi0_m8 voutp vbiasn xi0_net014 vss NMOS
Mxi0_m5 id id vss vss NMOS
Mxi0_m4 xi0_net10 id vss vss NMOS
Mxi0_m3 xi0_net014 net64 xi0_net10 vss NMOS
Mxi0_m0 xi0_net8 net66 xi0_net10 vss NMOS
Mxi0_m7 voutp vbiasp2 xi0_net012 xi0_net012 PMOS
Mxi0_m6 voutn vbiasp2 xi0_net06 xi0_net06 PMOS
Mxi0_m2 xi0_net012 vbiasp1 vdd vdd PMOS
Mxi0_m1 xi0_net06 vbiasp1 vdd vdd PMOS
c9 voutp vss 60e-15
c8 voutn vss 60e-15
c7 net62 net68 30e-15
c6 net64 voutp 60e-15
c5 vinn net64 30e-15
c4 net60 net62 60e-15
c3 net66 voutn 60e-15
c2 vinp net66 30e-15
c1 net63 net67 30e-15
c0 net72 net63 60e-15
.end
