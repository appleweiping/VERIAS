v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 560 150 600 150 {}
N 560 110 560 150 {}
N 560 10 560 110 {}
N 560 10 960 10 {}
N 960 10 960 110 {}
N 960 110 1200 110 {}
N 600 150 600 220 {}
N 600 140 600 150 {}
N 320 110 560 110 {}
N 620 310 620 320 {}
N 920 280 920 310 {}
N 620 310 920 310 {}
N 600 310 620 310 {}
N 600 280 600 310 {}
N 1400 280 1400 290 {}
N 1400 290 1440 290 {}
N 1440 190 1440 290 {}
N 1240 190 1440 190 {}
N 1240 140 1240 190 {}
N 1240 210 1240 220 {}
N 960 250 1210 250 {}
N 1210 210 1210 250 {}
N 1210 210 1240 210 {}
N 1240 190 1240 210 {}
N 120 210 280 210 {}
N 120 210 120 220 {}
N 280 210 280 220 {}
N 280 200 280 210 {}
N 280 140 280 200 {}
N 330 250 560 250 {}
N 330 200 330 250 {}
N 280 200 330 200 {}
N 870 110 880 110 {}
N 870 110 870 160 {}
N 870 160 920 160 {}
N 920 160 920 220 {}
N 920 140 920 160 {}
N 640 110 870 110 {}
N 1400 310 1400 360 {}
N 1360 310 1400 310 {}
N 1360 210 1360 310 {}
N 1360 210 1400 210 {}
N 1400 210 1400 220 {}
N 660 250 660 260 {}
N 600 250 660 250 {}
N 880 250 880 260 {}
N 880 250 920 250 {}
N 1340 390 1360 390 {}
N 1340 390 1340 400 {}
N 60 250 60 260 {}
N 60 250 80 250 {}
N 1400 420 1400 430 {}
N 1240 280 1240 290 {}
N 280 280 280 290 {}
N 120 280 120 290 {}
N 1240 70 1240 80 {}
N 920 70 920 80 {}
N 600 70 600 80 {}
N 280 70 280 80 {}
N 1380 420 1380 430 {}
N 100 280 100 290 {}
C {n2s_vdd_pin.sym} 280 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 290 0 0 {name=n2s_p5 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 260 0 0 {name=n2s_p15 lab=IB1 sim_pinnumber=3}
C {n2s_pmos3.sym} 320 80 0 1 {name=M7 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 640 80 0 1 {name=M8 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 880 80 0 0 {name=M9 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1200 80 0 0 {name=M6 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp4.sym} 80 220 0 0 {name=Q1 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 270 220 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 560 220 0 0 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 960 220 0 1 {name=M5 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 1230 220 0 0 {name=R2 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 1390 220 0 0 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp4.sym} 1360 360 0 0 {name=Q0 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 600 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 920 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 1240 70 0 0 {name=n2s_r4 lab=VDD}
C {n2s_gnd_named.sym} 60 260 0 0 {name=n2s_r6 lab=VSS}
C {n2s_lab.sym} 100 290 0 0 {name=n2s_n7 lab=0}
C {n2s_gnd_named.sym} 280 290 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 660 260 0 0 {name=n2s_r9 lab=VSS}
C {n2s_gnd_named.sym} 880 260 0 0 {name=n2s_r10 lab=VSS}
C {n2s_gnd_named.sym} 1240 290 0 0 {name=n2s_r11 lab=VSS}
C {n2s_gnd_named.sym} 1400 430 0 0 {name=n2s_r12 lab=VSS}
C {n2s_gnd_named.sym} 1340 400 0 0 {name=n2s_r13 lab=VSS}
C {n2s_lab.sym} 1380 430 0 0 {name=n2s_n14 lab=0}
C {n2s_lab.sym} 620 320 0 0 {name=n2s_n16 lab=IB1}
C {n2s_lab.sym} 280 200 0 0 {name=n2s_n17 lab=net018}
C {n2s_lab.sym} 560 110 0 0 {name=n2s_n18 lab=net019}
C {n2s_lab.sym} 870 110 0 0 {name=n2s_n19 lab=net021}
C {n2s_lab.sym} 1240 190 0 0 {name=n2s_n20 lab=net027}
C {n2s_note_net.sym} 1353 315 0 0 {name=n2s_t21 txt=net028}
