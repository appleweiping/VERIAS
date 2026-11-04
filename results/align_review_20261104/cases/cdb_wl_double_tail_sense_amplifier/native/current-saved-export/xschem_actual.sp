** sch_path: /workspace/n2s-cloud/round7/continuation/align55-review-01/fresh-current-source-replay-05/cdb_wl_double_tail_sense_amplifier/saved/bundle/cdb_wl_double_tail_sense_amplifier.sch
.subckt cdb_wl_double_tail_sense_amplifier clk clkb in1 in2 out1 out2 vps vgnd
*.PININFO clk:B clkb:B in1:B in2:B out1:B out2:B vps:B vgnd:B
MP1 net8 clkb vps vps pmos l=14e-9 nfin=12
M.xI2.xI1.MP0 out2 out1 net8 net8 pmos l=14e-9 nfin=12
M.xI2.xI1.MP1 out1 out2 net8 net8 pmos l=14e-9 nfin=12
MN2 out2 n2 vgnd vgnd nmos l=14e-9 nfin=12
M.xI2.xI0.MN0 out2 out1 vgnd vgnd nmos l=14e-9 nfin=12
M.xI2.xI0.MN1 out1 out2 vgnd vgnd nmos l=14e-9 nfin=12
MN1 out1 n1 vgnd vgnd nmos l=14e-9 nfin=12
MP3 n2 clk vps vps pmos l=14e-9 nfin=12
MP2 n1 clk vps vps pmos l=14e-9 nfin=12
MN4 n2 in2 net6 net6 nmos l=14e-9 nfin=12
MN3 n1 in1 net6 net6 nmos l=14e-9 nfin=12
MN5 net6 clk vgnd vgnd nmos l=14e-9 nfin=12
.ends
.end
