** sch_path: /workspace/n2s-cloud/round7/continuation/align55-review-01/fresh-current-source-replay-05/cdb_tb_single_ended_ota_testbench_5t_ota/saved/bundle/cdb_tb_single_ended_ota_testbench_5t_ota.sch
.subckt cdb_tb_single_ended_ota_testbench_5t_ota vp vn vout vdd vss ibias
*.PININFO vp:B vn:B vout:B vdd:B vss:B ibias:B
m3 vout net3 vdd vdd pch_lvt w='m3_w*1' l=m3_l nf=1 m=1
m1 net3 net3 vdd vdd pch_lvt w='m1_w*1' l=m1_l nf=1 m=1
m2 vout vn net2 net2 nch_lvt w='m2_w*1' l=m2_l nf=1 m=1
m0 net3 vp net2 net2 nch_lvt w='m0_w*1' l=m0_l nf=1 m=1
m4 net2 ibias vss vss nch_lvt w='m4_w*1' l=m4_l nf=1 m=1
m5 ibias ibias vss vss nch_lvt w='m5_w*1' l=m5_l nf=1 m=1
.ends
.end
