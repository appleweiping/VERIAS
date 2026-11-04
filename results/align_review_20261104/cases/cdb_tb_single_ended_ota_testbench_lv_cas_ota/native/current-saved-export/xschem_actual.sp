** sch_path: /workspace/n2s-cloud/round7/continuation/align55-review-01/fresh-current-source-replay-05/cdb_tb_single_ended_ota_testbench_lv_cas_ota/saved/bundle/cdb_tb_single_ended_ota_testbench_lv_cas_ota.sch
.subckt cdb_tb_single_ended_ota_testbench_lv_cas_ota vp vn vout vdd vss ibias vb2
*.PININFO vp:B vn:B vout:B vdd:B vss:B ibias:B vb2:B
m5 net1 net2 vdd vdd pch_lvt w='m5_w*1' l=m5_l nf=1 m=1
m6 net3 net2 vdd vdd pch_lvt w='m6_w*1' l=m6_l nf=1 m=1
m3 net2 vb2 net1 vdd pch_lvt w='m3_w*1' l=m3_l nf=1 m=1
m4 vout vb2 net3 vdd pch_lvt w='m4_w*1' l=m4_l nf=1 m=1
m1 net2 vn net5 net5 nch_lvt w='m1_w*1' l=m1_l nf=1 m=1
m2 vout vp net5 net5 nch_lvt w='m2_w*1' l=m2_l nf=1 m=1
m8 ibias ibias vss vss nch_lvt w='m8_w*1' l=m8_l nf=1 m=1
m7 net5 ibias vss vss nch_lvt w='m7_w*1' l=m7_l nf=1 m=1
.ends
.end
