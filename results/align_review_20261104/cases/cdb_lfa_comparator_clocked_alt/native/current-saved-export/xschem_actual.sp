** sch_path: /workspace/n2s-cloud/round7/continuation/align55-review-01/fresh-supplement-current-05/cdb_lfa_comparator_clocked_alt/native/bundle/cdb_lfa_comparator_clocked_alt.sch
.subckt cdb_lfa_comparator_clocked_alt CLK OUT OUTP VINN VINP
*.PININFO CLK:B OUT:B OUTP:B VINN:B VINP:B
M3 net023 CLK VDD VDD pmos w=300n l=60n nf=1 m=1
M1 net021 VINN net023 VDD pch_25 w=400n l=20u nf=1 m=1
M0 net020 VINP net023 VDD pch_25 w=400n l=20u nf=1 m=1
M10 net020 CLK net021 __n2s_node_gnd nmos l=60n w=120.0n m=1 nf=1
M2 OUT OUTP net021 VDD pmos w=3u l=60n nf=1 m=1
M4 OUTP OUT net020 VDD pmos w=3u l=60n nf=1 m=1
M12 net021 CLK __n2s_node_gnd __n2s_node_gnd nmos w=120.0n l=60n nf=1 m=1
M11 net020 CLK __n2s_node_gnd __n2s_node_gnd nmos w=120.0n l=60n nf=1 m=1
M8 OUTP CLK __n2s_node_gnd __n2s_node_gnd nmos w=200n l=60n nf=1 m=1
M6 OUT OUTP __n2s_node_gnd __n2s_node_gnd nmos w=200n l=60n nf=1 m=1
M7 OUTP OUT __n2s_node_gnd __n2s_node_gnd nmos w=200n l=60n nf=1 m=1
M9 OUT CLK __n2s_node_gnd __n2s_node_gnd nmos w=200n l=60n nf=1 m=1
M.I1.M2 net2 Q VDD VDD pmos w=600n l=60n nf=1 m=1
M.I0.M2 net1 QB VDD VDD pmos w=600n l=60n nf=1 m=1
M.I1.M3 QB OUT net2 VDD pmos w=600n l=60n nf=1 m=1
M.I0.M3 Q OUTP net1 VDD pmos w=600n l=60n nf=1 m=1
M.I1.M0 QB OUT __n2s_node_gnd __n2s_node_gnd nmos w=150.0n l=60n nf=1 m=1
M.I0.M0 Q OUTP __n2s_node_gnd __n2s_node_gnd nmos w=150.0n l=60n nf=1 m=1
M.I0.M1 Q QB __n2s_node_gnd __n2s_node_gnd nmos w=150.0n l=60n nf=1 m=1
M.I1.M1 QB Q __n2s_node_gnd __n2s_node_gnd nmos w=150.0n l=60n nf=1 m=1
.ends
.end
