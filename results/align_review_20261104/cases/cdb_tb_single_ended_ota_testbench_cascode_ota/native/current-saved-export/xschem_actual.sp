** sch_path: /workspace/n2s-cloud/round7/continuation/align55-review-01/fresh-current-source-replay-05/cdb_tb_single_ended_ota_testbench_cascode_ota/saved/bundle/cdb_tb_single_ended_ota_testbench_cascode_ota.sch
.subckt cdb_tb_single_ended_ota_testbench_cascode_ota vp vn vout vdd vss ibias vb2
*.PININFO vp:B vn:B vout:B vdd:B vss:B ibias:B vb2:B
m7 net2 net2 vdd vdd pch_lvt w='m7_w*1' l=m7_l nf=1 m=1
m8 net4 net2 vdd vdd pch_lvt w='m8_w*1' l=m8_l nf=1 m=1
m5 net6 net6 net2 net2 pch_lvt w='m5_w*1' l=m5_l nf=1 m=1
m6 vout net6 net4 net4 pch_lvt w='m6_w*1' l=m6_l nf=1 m=1
m1 net13 vn net10 net10 nch_lvt w='m1_w*1' l=m1_l nf=1 m=1
m2 net1 vp net10 net10 nch_lvt w='m2_w*1' l=m2_l nf=1 m=1
m3 net6 vb2 net13 net13 nch_lvt w='m3_w*1' l=m3_l nf=1 m=1
m4 vout vb2 net1 net1 nch_lvt w='m4_w*1' l=m4_l nf=1 m=1
m10 ibias ibias vss vss nch_lvt w='m10_w*1' l=m10_l nf=1 m=1
m9 net10 ibias vss vss nch_lvt w='m9_w*1' l=m9_l nf=1 m=1
.ends
.end
