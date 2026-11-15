* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt i2n_049 AGND AVDD VOUT enb vp vn
M1 net6 net2 AGND AGND nmos
M2 net1 net5 AGND AGND nmos
M3 net5 net5 AGND AGND nmos
M4 net2 net2 AGND AGND nmos
I1 AVDD net3 DC 0
R1 VOUT AGND res
M5 net1 net1 AVDD AVDD pmos
M6 net6 net1 AVDD AVDD pmos
M7 VOUT net6 AVDD AVDD pmos
M8 net4 enb net3 net3 pmos
M9 net5 vp net4 net4 pmos
M10 net2 vn net4 net4 pmos
.ends i2n_049
.end
