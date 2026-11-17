* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt c_2019_10_01_5t_OTA net17 net15 vout vdd
m5 net2 net2 net5s 0 nmos w=270e-9 l=20e-9 nfin=10
m5s net5s net2 0 0 nmos w=270e-9 l=20e-9 nfin=10
m4 net10 net2 net4s 0 nmos w=270e-9 l=20e-9 nfin=40
m4s net4s net2 0 0 nmos w=270e-9 l=20e-9 nfin=40
m3 vout net15 net3s 0 nmos w=270e-9 l=20e-9 nfin=160
m3s net3s net15 net10 0 nmos w=270e-9 l=20e-9 nfin=160
m0 net8 net17 net0s 0 nmos w=270e-9 l=20e-9 nfin=160
m0s net0s net17 net10 0 nmos w=270e-9 l=20e-9 nfin=160
m2 vout net8 net2s vdd pmos w=270e-9 l=20e-9 nfin=100
m2s net2s net8 vdd vdd pmos w=270e-9 l=20e-9 nfin=100
m1 net8 net8 net1s vdd pmos w=270e-9 l=20e-9 nfin=100
m1s net1s net8 vdd vdd pmos w=270e-9 l=20e-9 nfin=100
i5 vdd net2 DC=10e-6
c1 vout 0 175e-15
.ends c_2019_10_01_5t_OTA
.end
