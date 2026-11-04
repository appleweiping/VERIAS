** sch_path: /workspace/n2s-cloud/round7/continuation/align55-review-01/fresh-current-source-replay-05/cdb_lfa_telescopic_ota_stacked_single_ended/saved/bundle/cdb_lfa_telescopic_ota_stacked_single_ended.sch
.subckt cdb_lfa_telescopic_ota_stacked_single_ended d1 vdd vinn vinp vss vout
*.PININFO d1:B vdd:B vinn:B vinp:B vss:B vout:B
m1s net22 vpgate vdd vdd pmos w=270e-9 l=20e-9 nfin=45
m2s net23 vpgate vdd vdd pmos w=270e-9 l=20e-9 nfin=45
m10 vbiasn vbiasn net8 vss nmos w=270e-9 l=20e-9 nfin=5
m1 net5 vpgate net22 vdd pmos w=270e-9 l=20e-9 nfin=45
m2 net1 vpgate net23 vdd pmos w=270e-9 l=20e-9 nfin=45
m10s net8 vbiasn net7 vss nmos w=270e-9 l=20e-9 nfin=5
m6s net6 vbiasp net5 vdd pmos w=270e-9 l=20e-9 nfin=110
m7s net2 vbiasp net1 vdd pmos w=270e-9 l=20e-9 nfin=110
m11 net7 vbiasn net15 vss nmos w=270e-9 l=20e-9 nfin=10
m6 vpgate vbiasp net6 vdd pmos w=270e-9 l=20e-9 nfin=110
m7 vout vbiasp net2 vdd pmos w=270e-9 l=20e-9 nfin=110
m11s net15 vbiasn net10 vss nmos w=270e-9 l=20e-9 nfin=10
m9 vpgate vbiasn net13 vss nmos w=270e-9 l=20e-9 nfin=70
m8 vout vbiasn net4 vss nmos w=270e-9 l=20e-9 nfin=70
m9s net13 vbiasn net12 vss nmos w=270e-9 l=20e-9 nfin=70
m8s net4 vbiasn net3 vss nmos w=270e-9 l=20e-9 nfin=70
m0 net12 vinp net14 vss nmos w=270e-9 l=20e-9 nfin=140
m3 net3 vinn net24 vss nmos w=270e-9 l=20e-9 nfin=140
m0s net14 vinp net10 vss nmos w=270e-9 l=20e-9 nfin=140
m3s net24 vinn net10 vss nmos w=270e-9 l=20e-9 nfin=140
m4 net10 d1 net25 vss nmos w=270e-9 l=20e-9 nfin=100
m4s net25 d1 vss vss nmos w=270e-9 l=20e-9 nfin=100
m14s net18 vbiasp vdd vdd pmos w=270e-9 l=20e-9 nfin=10
m16s net20 net9 vdd vdd pmos w=270e-9 l=20e-9 nfin=10
m17s net21 net9 vdd vdd pmos w=270e-9 l=20e-9 nfin=10
m14 net11 vbiasp net18 vdd pmos w=270e-9 l=20e-9 nfin=10
m16 net9 net9 net20 vdd pmos w=270e-9 l=20e-9 nfin=10
m17 vbiasn net9 net21 vdd pmos w=270e-9 l=20e-9 nfin=10
m13s net17 vbiasp net11 vdd pmos w=270e-9 l=20e-9 nfin=5
m13 vbiasp vbiasp net17 vdd pmos w=270e-9 l=20e-9 nfin=5
m12 vbiasp d1 net16 vss nmos w=270e-9 l=20e-9 nfin=10
m15 net9 d1 net19 vss nmos w=270e-9 l=20e-9 nfin=10
m5 d1 d1 net26 vss nmos w=270e-9 l=20e-9 nfin=20
m12s net16 d1 vss vss nmos w=270e-9 l=20e-9 nfin=10
m15s net19 d1 vss vss nmos w=270e-9 l=20e-9 nfin=10
m5s net26 d1 vss vss nmos w=270e-9 l=20e-9 nfin=20
.ends
.end
