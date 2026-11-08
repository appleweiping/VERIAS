v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 280 140 280 150 {}
N 280 150 280 220 {}
N 240 150 280 150 {}
N 240 110 240 150 {}
N 480 110 560 110 {}
N 480 10 480 110 {}
N 240 10 480 10 {}
N 240 10 240 110 {}
N 160 110 240 110 {}
N 600 280 600 290 {}
N 600 290 640 290 {}
N 640 190 640 290 {}
N 600 190 640 190 {}
N 480 250 490 250 {}
N 490 190 600 190 {}
N 490 190 490 250 {}
N 600 140 600 190 {}
N 490 250 490 320 {}
N 440 320 490 320 {}
N 440 320 440 360 {}
N 190 250 190 320 {}
N 190 250 240 250 {}
N 190 320 280 320 {}
N 280 320 280 360 {}
N 190 320 190 330 {}
N 120 330 190 330 {}
N 120 330 120 360 {}
N 120 140 120 330 {}
N 390 110 400 110 {}
N 440 160 440 220 {}
N 390 110 390 160 {}
N 390 160 440 160 {}
N 440 140 440 160 {}
N 320 110 390 110 {}
N 280 280 280 300 {}
N 280 300 280 310 {}
N 280 310 440 310 {}
N 440 280 440 310 {}
N 240 300 280 300 {}
N 600 210 600 220 {}
N 560 210 600 210 {}
N 560 210 560 310 {}
N 560 310 600 310 {}
N 600 310 600 360 {}
N 280 250 340 250 {}
N 340 250 340 260 {}
N 400 250 440 250 {}
N 400 250 400 260 {}
N 540 390 540 400 {}
N 540 390 560 390 {}
N 60 390 80 390 {}
N 60 390 60 400 {}
N 600 420 600 430 {}
N 440 420 440 430 {}
N 280 420 280 430 {}
N 120 420 120 430 {}
N 600 70 600 80 {}
N 440 70 440 80 {}
N 280 70 280 80 {}
N 120 70 120 80 {}
N 580 420 580 430 {}
N 100 420 100 430 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 340 260 0 0 {name=n2s_p5 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 240 300 0 0 {name=n2s_p15 lab=IB1 sim_pinnumber=3}
C {n2s_pmos3.sym} 160 80 0 1 {name=M7 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 320 80 0 1 {name=M8 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 400 80 0 0 {name=M9 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 560 80 0 0 {name=M6 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 240 220 0 0 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 480 220 0 1 {name=M5 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 590 220 0 0 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp4.sym} 80 360 0 0 {name=Q1 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 270 360 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 450 360 0 1 {name=R2 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp4.sym} 560 360 0 0 {name=Q0 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 280 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 440 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 600 70 0 0 {name=n2s_r4 lab=VDD}
C {n2s_gnd_named.sym} 400 260 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 120 430 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 60 400 0 0 {name=n2s_r8 lab=VSS}
C {n2s_lab.sym} 100 430 0 0 {name=n2s_n9 lab=0}
C {n2s_gnd_named.sym} 280 430 0 0 {name=n2s_r10 lab=VSS}
C {n2s_gnd_named.sym} 440 430 0 0 {name=n2s_r11 lab=VSS}
C {n2s_gnd_named.sym} 600 430 0 0 {name=n2s_r12 lab=VSS}
C {n2s_gnd_named.sym} 540 400 0 0 {name=n2s_r13 lab=VSS}
C {n2s_lab.sym} 580 430 0 0 {name=n2s_n14 lab=0}
C {n2s_lab.sym} 120 330 0 0 {name=n2s_n16 lab=net018}
C {n2s_lab.sym} 240 110 0 0 {name=n2s_n17 lab=net019}
C {n2s_lab.sym} 390 110 0 0 {name=n2s_n18 lab=net021}
C {n2s_lab.sym} 490 250 0 0 {name=n2s_n19 lab=net027}
C {n2s_note_net.sym} 553 315 0 0 {name=n2s_t20 txt=net028}
