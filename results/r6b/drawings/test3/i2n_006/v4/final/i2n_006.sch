v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 440 140 440 310 {}
N 440 310 440 430 {}
N 170 310 440 310 {}
N 170 260 170 310 {}
N 170 260 180 260 {}
N 470 110 490 110 {}
N 470 110 470 170 {}
N 370 170 470 170 {}
N 370 110 370 170 {}
N 370 170 370 240 {}
N 300 240 370 240 {}
N 370 110 400 110 {}
N 160 110 370 110 {}
N 120 220 180 220 {}
N 120 140 120 220 {}
N 120 220 120 330 {}
N 530 320 600 320 {}
N 600 320 600 430 {}
N 530 320 530 330 {}
N 530 140 530 320 {}
N 530 390 530 430 {}
N 120 390 120 430 {}
N 470 460 470 480 {}
N 470 460 490 460 {}
N 380 460 400 460 {}
N 380 460 380 470 {}
N 160 460 180 460 {}
N 180 460 180 470 {}
N 530 70 530 80 {}
N 440 70 440 80 {}
N 120 70 120 80 {}
N 530 490 530 500 {}
N 440 490 440 500 {}
N 120 490 120 500 {}
N 600 490 600 500 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_pmos3__t1.sym} 160 80 0 1 {name=M3 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 400 80 0 0 {name=M1 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 490 80 0 0 {name=M2 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_bb_OPAMP_SE.sym} 180 190 0 0 {name=X1 format="@name @@p0 @@p1 @@p2 OPAMP_SE"}
C {n2s_res_v_fv__t1.sym} 110 330 0 0 {name=R3 model=res format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 520 330 0 0 {name=R2 model=res format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 590 430 0 0 {name=R1 model=res format="@name @@p @@n @model"}
C {n2s_npn__t1.sym} 160 430 0 1 {name=Q3 model=npn format="@name @@c @@b @@e @model"}
C {n2s_npn__t1.sym} 400 430 0 0 {name=Q2 model=npn format="@name @@c @@b @@e @model"}
C {n2s_npn__t1.sym} 490 430 0 0 {name=Q1 model=npn format="@name @@c @@b @@e @model"}
C {n2s_vdd.sym} 440 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 530 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_gnd.sym} 600 500 0 0 {name=n2s_r4 lab=0}
C {n2s_gnd.sym} 180 470 0 0 {name=n2s_r5 lab=0}
C {n2s_gnd.sym} 120 500 0 0 {name=n2s_r6 lab=0}
C {n2s_gnd.sym} 380 470 0 0 {name=n2s_r7 lab=0}
C {n2s_gnd.sym} 440 500 0 0 {name=n2s_r8 lab=0}
C {n2s_gnd.sym} 470 480 0 0 {name=n2s_r9 lab=0}
C {n2s_gnd.sym} 530 500 0 0 {name=n2s_r10 lab=0}
C {n2s_lab.sym} 390 110 0 1 {name=n2s_n11 lab=net8}
C {n2s_lab.sym} 440 310 0 0 {name=n2s_n12 lab=net2}
C {n2s_lab.sym} 120 220 0 0 {name=n2s_n13 lab=net5}
C {n2s_lab.sym} 530 320 0 0 {name=n2s_n14 lab=net6}
C {n2s_note_net.sym} 125 406 0 0 {name=n2s_t15 txt=net4}
C {n2s_note_net.sym} 535 406 0 0 {name=n2s_t16 txt=net7}
