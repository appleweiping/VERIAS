* n2s round-5 generation input for cdb_lfa_five_transistor_ota_stacked_single_ended
* source: data/align_pairs/cdb_lfa_five_transistor_ota_stacked_single_ended/2019_10_01_5t_OTA.sp (ALIGN-public 8d3cc2e, BSD-3-Clause)
* recipe: strip; stimulus sources v0-v2 removed; bias source i5 and load c1 kept (drawn)
.subckt five_transistor_ota vdd net17 net15 vout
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
.ends five_transistor_ota
