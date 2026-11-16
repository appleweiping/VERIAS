v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 610 110 630 110 {}
N 610 110 610 170 {}
N 530 170 610 170 {}
N 470 170 530 170 {}
N 470 170 470 270 {}
N 410 270 470 270 {}
N 530 110 540 110 {}
N 160 110 530 110 {}
N 530 110 530 170 {}
N 510 210 580 210 {}
N 510 210 510 220 {}
N 580 140 580 210 {}
N 580 210 580 500 {}
N 260 250 290 250 {}
N 260 250 260 340 {}
N 260 340 510 340 {}
N 510 340 510 360 {}
N 510 280 510 340 {}
N 120 140 120 210 {}
N 120 210 190 210 {}
N 190 210 190 220 {}
N 120 210 120 360 {}
N 670 140 670 360 {}
N 190 280 190 290 {}
N 190 290 290 290 {}
N 190 290 190 360 {}
N 120 420 120 500 {}
N 520 530 520 540 {}
N 520 530 540 530 {}
N 160 530 180 530 {}
N 180 530 180 540 {}
N 670 70 670 80 {}
N 580 70 580 80 {}
N 120 70 120 80 {}
N 580 560 580 570 {}
N 120 560 120 570 {}
N 670 420 670 430 {}
N 510 420 510 430 {}
N 190 420 190 430 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=vdd! sim_pinnumber=1}
C {n2s_pmos3__t1.sym} 160 80 0 1 {name=M3 body=vdd! model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 540 80 0 0 {name=M2 body=vdd! model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 630 80 0 0 {name=M1 body=vdd! model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 180 220 0 0 {name=R4 model=res format="@name @@p @@n @model"}
C {n2s_bb_OPAMP_SE.sym} 290 220 0 0 {name=X1 format="@name @@p0 @@p1 @@p2 OPAMP_SE"}
C {n2s_res_v__t1.sym} 520 220 0 1 {name=R6 model=res format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 110 360 0 0 {name=R1 model=res format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 180 360 0 0 {name=R3 model=res format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 520 360 0 1 {name=R5 model=res format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 660 360 0 0 {name=R2 model=res format="@name @@p @@n @model"}
C {n2s_pnp__t1.sym} 160 500 0 1 {name=Q1 model=pnp format="@name @@c @@b @@e @model"}
C {n2s_pnp__t1.sym} 540 500 0 0 {name=Q2 model=pnp format="@name @@c @@b @@e @model"}
C {n2s_vdd.sym} 580 70 0 0 {name=n2s_r2 lab=vdd!}
C {n2s_vdd.sym} 670 70 0 0 {name=n2s_r3 lab=vdd!}
C {n2s_gnd.sym} 190 430 0 0 {name=n2s_r4 lab=0}
C {n2s_gnd.sym} 510 430 0 0 {name=n2s_r5 lab=0}
C {n2s_gnd.sym} 670 430 0 0 {name=n2s_r6 lab=0}
C {n2s_gnd.sym} 120 570 0 0 {name=n2s_r7 lab=0}
C {n2s_gnd.sym} 180 540 0 0 {name=n2s_r8 lab=0}
C {n2s_gnd.sym} 580 570 0 0 {name=n2s_r9 lab=0}
C {n2s_gnd.sym} 520 540 0 0 {name=n2s_r10 lab=0}
C {n2s_lab.sym} 530 110 0 1 {name=n2s_n11 lab=net1}
C {n2s_lab_below.sym} 190 290 0 0 {name=n2s_n12 lab=net3}
C {n2s_lab.sym} 120 210 0 0 {name=n2s_n13 lab=net4}
C {n2s_lab.sym} 510 340 0 0 {name=n2s_n14 lab=net6}
C {n2s_lab.sym} 580 210 0 0 {name=n2s_n15 lab=net7}
C {n2s_note_net.sym} 675 246 0 0 {name=n2s_t16 txt=net2}
C {n2s_note_net.sym} 125 456 0 0 {name=n2s_t17 txt=net5}
