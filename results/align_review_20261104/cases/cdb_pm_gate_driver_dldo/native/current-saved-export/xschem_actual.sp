** sch_path: /workspace/n2s-cloud/continuation/gate-driver-final-delivery-01/positive/native/bundle/cdb_pm_gate_driver_dldo.sch
.subckt cdb_pm_gate_driver_dldo Dout Vb
*.PININFO Dout:B Vb:B
M5 Dout net4 Vdd Vdd pch_hvt w=120.0n l=60n nf=1 m=5
M15 net2 sres_pmos Vdd Vdd pmos w=120.0n l=120.0n nf=1 m=1
M17 Dout lres_pmos Vdd Vdd pmos w=120.0n l=4.8u nf=1 m=1
M6 Dout ss_bar_sres_pmos net2 Vdd pmos lr=60n wr=600n nr=1
M14 Dout net4 net32 __n2s_node_gnd nmos w=120.0n l=60n nf=1 m=1
M11 net32 ss net3 __n2s_node_gnd nmos w=120.0n l=60n nf=1 m=2
M4 net32 ss_bar_sres_nmos net1 __n2s_node_gnd nmos lr=60n wr=600n nr=1
M13 net32 lres_nmos __n2s_node_gnd __n2s_node_gnd nmos w=120.0n l=4.8u nf=1 m=1
M9 net3 Vb __n2s_node_gnd __n2s_node_gnd nmos w=120.0n l=60n nf=1 m=2
M12 net1 sres_nmos __n2s_node_gnd __n2s_node_gnd nmos w=240.0n l=60n nf=1 m=1
.ends
.end
