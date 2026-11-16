v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 530 110 550 110 {}
N 530 110 530 150 {}
N 210 150 530 150 {}
N 180 150 210 150 {}
N 180 110 180 150 {}
N 160 110 180 110 {}
N 210 210 210 220 {}
N 210 150 210 210 {}
N 210 140 210 150 {}
N 210 210 270 210 {}
N 620 110 640 110 {}
N 620 110 620 170 {}
N 590 170 620 170 {}
N 270 170 590 170 {}
N 270 110 270 170 {}
N 250 110 270 110 {}
N 590 210 590 220 {}
N 590 170 590 210 {}
N 590 140 590 170 {}
N 530 210 590 210 {}
N 300 410 400 410 {}
N 300 390 300 410 {}
N 300 380 300 390 {}
N 210 390 300 390 {}
N 210 380 210 390 {}
N 500 380 500 390 {}
N 400 400 400 410 {}
N 400 400 500 400 {}
N 500 390 500 400 {}
N 590 380 590 390 {}
N 500 390 590 390 {}
N 400 410 400 420 {}
N 120 140 120 420 {}
N 680 140 680 420 {}
N 400 210 440 210 {}
N 440 210 470 210 {}
N 440 190 440 210 {}
N 430 190 440 190 {}
N 330 210 400 210 {}
N 400 210 400 220 {}
N 420 370 430 370 {}
N 430 350 430 370 {}
N 430 350 460 350 {}
N 340 350 430 350 {}
N 210 280 210 310 {}
N 210 310 300 310 {}
N 300 310 300 320 {}
N 210 310 210 320 {}
N 590 280 590 310 {}
N 590 310 590 320 {}
N 500 310 590 310 {}
N 500 310 500 320 {}
N 320 450 360 450 {}
N 680 480 680 490 {}
N 400 480 400 490 {}
N 120 480 120 490 {}
N 400 280 400 290 {}
N 680 70 680 80 {}
N 590 70 590 80 {}
N 210 70 210 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 400 290 0 0 {name=n2s_p5 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 320 450 0 0 {name=n2s_p9 lab=VB1 sim_pinnumber=3}
C {n2s_ipin.sym} 430 190 0 0 {name=n2s_p10 lab=VCONT1 sim_pinnumber=4}
C {n2s_ipin.sym} 420 370 0 0 {name=n2s_p11 lab=VCONT2 sim_pinnumber=5}
C {n2s_pmos3__t1.sym} 160 80 0 1 {name=M5 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 250 80 0 1 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 550 80 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 640 80 0 0 {name=M6 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_ind_v__t1.sym} 200 220 0 0 {name=L0 model=inductor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 330 200 0 1 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 390 220 0 0 {name=C2 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 470 200 0 0 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 600 220 0 1 {name=L2 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 200 320 0 0 {name=L1 model=inductor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 340 320 0 1 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 460 320 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_ind_v__t1.sym} 600 320 0 1 {name=L3 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 110 420 0 0 {name=L4 model=inductor format="@name @@p @@n @model"}
C {n2s_pmos3__t1.sym} 360 420 0 0 {name=M4 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_ind_v__t1.sym} 690 420 0 1 {name=L5 model=inductor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 210 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 590 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 680 70 0 0 {name=n2s_r4 lab=VDD}
C {n2s_gnd_named.sym} 120 490 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 400 490 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 680 490 0 0 {name=n2s_r8 lab=VSS}
C {n2s_lab.sym} 540 210 0 0 {name=n2s_n12 lab=net23}
C {n2s_lab.sym} 300 390 0 1 {name=n2s_n13 lab=net26}
C {n2s_lab.sym} 210 150 0 1 {name=n2s_n14 lab=net9}
C {n2s_lab.sym} 590 310 0 0 {name=n2s_n15 lab=net27}
C {n2s_lab.sym} 210 310 0 0 {name=n2s_n16 lab=net8}
C {n2s_note_net.sym} 685 276 0 0 {name=n2s_t17 txt=net28}
C {n2s_note_net.sym} 125 276 0 0 {name=n2s_t18 txt=net29}
