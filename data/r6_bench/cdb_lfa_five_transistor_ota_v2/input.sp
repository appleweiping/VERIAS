* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt c_2018_11_09_ASAP7_ota net17 net15 vout vdd
m5 net2 net2 0 0 nmos w=270e-9 l=20e-9 nfin=10
m4 net10 net2 0 0 nmos w=270e-9 l=20e-9 nfin=40
m3 vout net15 net10 0 nmos w=270e-9 l=20e-9 nfin=160
m0 net8 net17 net10 0 nmos w=270e-9 l=20e-9 nfin=160
m2 vout net8 vdd vdd pmos w=270e-9 l=20e-9 nfin=100
m1 net8 net8 vdd vdd pmos w=270e-9 l=20e-9 nfin=100
i5 vdd net2 DC=10e-6
c1 vout 0 175e-15
.ends c_2018_11_09_ASAP7_ota
.end
