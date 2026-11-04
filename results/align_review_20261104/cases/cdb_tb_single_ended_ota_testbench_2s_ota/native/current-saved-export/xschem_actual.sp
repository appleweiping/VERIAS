** sch_path: /workspace/n2s-cloud/round7/continuation/align55-review-01/fresh-current-source-replay-05/cdb_tb_single_ended_ota_testbench_2s_ota/saved/bundle/cdb_tb_single_ended_ota_testbench_2s_ota.sch
.subckt cdb_tb_single_ended_ota_testbench_2s_ota vp vn vout vdd vss ibias
*.PININFO vp:B vn:B vout:B vdd:B vss:B ibias:B
m3 net3 net1 vdd vdd pch_lvt w='m3_w*1' l=m3_l nf=1 m=1
m2 net1 net1 vdd vdd pch_lvt w='m2_w*1' l=m2_l nf=1 m=1
m1 net3 vp net4 net4 nch_lvt w='m1_w*1' l=m1_l nf=1 m=1
m0 net1 vn net4 net4 nch_lvt w='m0_w*1' l=m0_l nf=1 m=1
m5 net4 ibias vss vss nch_lvt w='m5_w*1' l=m5_l nf=1 m=1
m4 ibias ibias vss vss nch_lvt w='m4_w*1' l=m4_l nf=1 m=1
m7 vout net3 vdd vdd pch_lvt w='m7_w*1' l=m7_l nf=1 m=1
c0 net3 net2 c0
r0 net2 vout r0
m6 vout ibias vss vss nch_lvt w='m6_w*1' l=m6_l nf=1 m=1
**** begin user architecture code

.param c0=0.5p
.param cl=500f
.param dut_has_vb2=0
.param ibias=5u
.param m0_l=2.4e-07
.param m0_w=8e-06
.param m10_l=180n
.param m10_w=1u
.param m1_l=3e-07
.param m1_w=1.05e-05
.param m2_l=2.4e-07
.param m2_w=8e-06
.param m3_l=3e-07
.param m3_w=1.05e-05
.param m4_l=3.6e-07
.param m4_w=1.4e-05
.param m5_l=3.6e-07
.param m5_w=1.05e-05
.param m6_l=180n
.param m6_w=1u
.param m7_l=180n
.param m7_w=1u
.param m8_l=180n
.param m8_w=1u
.param m9_l=180n
.param m9_w=1u
.param r0=2.5k
.param rleak=100Meg
.param ugf_default=50Meg
.param vdd=1.0
.param vss=0.0

**** end user architecture code
.ends
.end
