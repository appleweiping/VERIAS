.param VDD = 1.0
.param VSS = 0.0
.param IBIAS = 5u
.param DUT_HAS_VB2 = 0 
.param CL = 500f
.param c0 = 0.5p
.param r0 = 2.5k
.param RLEAK = 100Meg
.param UGF_DEFAULT = 50Meg
.param m0_w=8e-06
.param m2_w=8e-06
.param m0_l=2.4e-07
.param m2_l=2.4e-07
.param m1_w=1.05e-05
.param m3_w=1.05e-05
.param m1_l=3e-07
.param m3_l=3e-07
.param m4_w=1.4e-05
.param m4_l=3.6e-07
.param m5_w=1.05e-05
.param m5_l=3.6e-07
.param m6_l=180n
.param m6_w=1u
.param m7_l=180n
.param m7_w=1u
.param m8_l=180n
.param m8_w=1u
.param m9_l=180n
.param m9_w=1u
.param m10_l=180n
.param m10_w=1u
.subckt DUT vp vn vout vdd vss ibias
m6 vout ibias vss vss nch_lvt l=m6_l w='m6_w*1' m=1 nf=1
m4 ibias ibias vss vss nch_lvt l=m4_l w='m4_w*1' m=1 nf=1
m5 net4 ibias vss vss nch_lvt l=m5_l w='m5_w*1' m=1 nf=1
m1 net3 vp net4 net4 nch_lvt l=m1_l w='m1_w*1' m=1 nf=1
m0 net1 vn net4 net4 nch_lvt l=m0_l w='m0_w*1' m=1 nf=1
m7 vout net3 vdd vdd pch_lvt l=m7_l w='m7_w*1' m=1 nf=1
m3 net3 net1 vdd vdd pch_lvt l=m3_l w='m3_w*1' m=1 nf=1
m2 net1 net1 vdd vdd pch_lvt l=m2_l w='m2_w*1' m=1 nf=1
c0 net3 net2 c0
r0 net2 vout r0
.ends DUT
