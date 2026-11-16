v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 380 530 440 530 {}
N 440 110 440 530 {}
N 160 110 440 110 {}
N 440 110 480 110 {}
N 210 550 260 550 {}
N 210 330 210 550 {}
N 120 330 210 330 {}
N 120 330 120 340 {}
N 120 270 120 330 {}
N 520 460 520 480 {}
N 250 510 260 510 {}
N 250 460 250 510 {}
N 250 460 520 460 {}
N 520 400 520 460 {}
N 520 150 520 210 {}
N 520 150 590 150 {}
N 520 140 520 150 {}
N 120 400 120 480 {}
N 520 270 520 340 {}
N 120 140 120 210 {}
N 460 510 480 510 {}
N 460 510 460 520 {}
N 160 510 180 510 {}
N 180 510 180 520 {}
N 520 70 520 80 {}
N 120 70 120 80 {}
N 520 540 520 550 {}
N 120 540 120 550 {}
C {n2s_opin.sym} 590 150 0 1 {name=n2s_p7 lab=Vref sim_pinnumber=1}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=2}
C {n2s_pmos3__t1.sym} 160 80 0 1 {name=M2 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 480 80 0 0 {name=M1 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 110 210 0 0 {name=R4 model=res format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 530 210 0 1 {name=R3 model=res format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 110 340 0 0 {name=R1 model=res format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 530 340 0 1 {name=R2 model=res format="@name @@p @@n @model"}
C {n2s_pnp__t1.sym} 160 480 0 1 {name=Q2 model=pnp format="@name @@c @@b @@e @model"}
C {n2s_bb_OPAMP_SE.sym} 260 480 0 0 {name=X1 format="@name @@p0 @@p1 @@p2 OPAMP_SE"}
C {n2s_pnp__t1.sym} 480 480 0 0 {name=Q1 model=pnp format="@name @@c @@b @@e @model"}
C {n2s_vdd.sym} 520 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd.sym} 120 550 0 0 {name=n2s_r3 lab=0}
C {n2s_gnd.sym} 180 520 0 0 {name=n2s_r4 lab=0}
C {n2s_gnd.sym} 520 550 0 0 {name=n2s_r5 lab=0}
C {n2s_gnd.sym} 460 520 0 0 {name=n2s_r6 lab=0}
C {n2s_lab.sym} 440 110 0 0 {name=n2s_n8 lab=net1}
C {n2s_lab.sym} 520 460 0 0 {name=n2s_n9 lab=net3}
C {n2s_lab.sym} 120 330 0 0 {name=n2s_n10 lab=net4}
C {n2s_note_net.sym} 125 436 0 0 {name=n2s_t11 txt=net2}
C {n2s_note_net.sym} 125 171 0 0 {name=n2s_t12 txt=net5}
C {n2s_note_net.sym} 525 301 0 0 {name=n2s_t13 txt=net6}
