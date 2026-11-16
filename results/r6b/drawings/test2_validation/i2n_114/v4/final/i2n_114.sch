v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 480 110 480 170 {}
N 480 110 540 110 {}
N 160 110 480 110 {}
N 480 170 620 170 {}
N 620 110 620 170 {}
N 620 110 640 110 {}
N 480 170 480 240 {}
N 410 240 480 240 {}
N 120 140 120 220 {}
N 120 220 190 220 {}
N 190 220 290 220 {}
N 160 460 170 460 {}
N 170 410 170 460 {}
N 190 220 190 320 {}
N 170 320 170 410 {}
N 170 320 190 320 {}
N 120 410 170 410 {}
N 120 410 120 430 {}
N 190 320 190 330 {}
N 510 320 510 330 {}
N 510 320 580 320 {}
N 510 310 510 320 {}
N 280 310 510 310 {}
N 280 260 280 310 {}
N 280 260 290 260 {}
N 580 320 580 330 {}
N 580 140 580 320 {}
N 680 150 750 150 {}
N 680 150 680 330 {}
N 680 140 680 150 {}
N 530 460 540 460 {}
N 530 410 530 460 {}
N 530 410 580 410 {}
N 580 390 580 410 {}
N 580 410 580 430 {}
N 680 70 680 80 {}
N 580 70 580 80 {}
N 120 70 120 80 {}
N 580 490 580 500 {}
N 120 490 120 500 {}
N 680 390 680 400 {}
N 510 390 510 400 {}
N 190 390 190 400 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_opin.sym} 750 150 0 1 {name=n2s_p9 lab=vref sim_pinnumber=2}
C {n2s_pmos3__t1.sym} 160 80 0 1 {name=M1 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 540 80 0 0 {name=M2 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 640 80 0 0 {name=M3 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_bb_OPAMP_SE.sym} 290 190 0 0 {name=X1 format="@name @@p0 @@p1 @@p2 OPAMP_SE"}
C {n2s_res_v__t1.sym} 180 330 0 0 {name=R1 model=res format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 520 330 0 1 {name=R3 model=res format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 570 330 0 0 {name=R2 model=res format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 670 330 0 0 {name=R4 model=res format="@name @@p @@n @model"}
C {n2s_npn__t1.sym} 160 430 0 1 {name=Q2 model=npn format="@name @@c @@b @@e @model"}
C {n2s_npn__t1.sym} 540 430 0 0 {name=Q1 model=npn format="@name @@c @@b @@e @model"}
C {n2s_vdd.sym} 580 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 680 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_gnd.sym} 190 400 0 0 {name=n2s_r4 lab=0}
C {n2s_gnd.sym} 510 400 0 0 {name=n2s_r5 lab=0}
C {n2s_gnd.sym} 680 400 0 0 {name=n2s_r6 lab=0}
C {n2s_gnd.sym} 120 500 0 0 {name=n2s_r7 lab=0}
C {n2s_gnd.sym} 580 500 0 0 {name=n2s_r8 lab=0}
C {n2s_lab.sym} 170 410 0 1 {name=n2s_n10 lab=net3}
C {n2s_lab.sym} 510 320 0 0 {name=n2s_n11 lab=net1}
C {n2s_lab.sym} 480 110 0 0 {name=n2s_n12 lab=net2}
C {n2s_lab.sym} 580 410 0 0 {name=n2s_n13 lab=net4}
