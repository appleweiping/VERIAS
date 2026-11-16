v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 890 320 1060 320 {}
N 520 290 890 290 {}
N 500 530 520 530 {}
N 520 290 520 530 {}
N 520 110 520 290 {}
N 500 110 520 110 {}
N 830 390 890 390 {}
N 830 250 890 250 {}
N 820 440 890 440 {}
N 820 440 820 530 {}
N 750 530 820 530 {}
N 820 200 890 200 {}
N 820 110 820 200 {}
N 750 110 820 110 {}
N 890 480 980 480 {}
N 980 480 980 500 {}
N 890 160 980 160 {}
N 980 140 980 160 {}
N 890 480 890 500 {}
N 890 440 890 480 {}
N 890 390 890 440 {}
N 890 320 890 390 {}
N 890 290 890 320 {}
N 890 250 890 290 {}
N 890 200 890 250 {}
N 890 160 890 200 {}
N 890 140 890 160 {}
N 60 530 80 530 {}
N 60 110 80 110 {}
N 680 320 710 320 {}
N 710 390 770 390 {}
N 710 250 770 250 {}
N 840 530 850 530 {}
N 840 460 840 530 {}
N 710 460 840 460 {}
N 840 110 850 110 {}
N 840 110 840 180 {}
N 710 180 840 180 {}
N 620 490 710 490 {}
N 620 490 620 500 {}
N 620 150 710 150 {}
N 620 140 620 150 {}
N 710 490 710 500 {}
N 710 460 710 490 {}
N 710 390 710 460 {}
N 710 320 710 390 {}
N 710 250 710 320 {}
N 710 180 710 250 {}
N 710 150 710 180 {}
N 710 140 710 150 {}
N 380 320 410 320 {}
N 320 390 380 390 {}
N 320 250 380 250 {}
N 310 440 380 440 {}
N 310 440 310 530 {}
N 240 530 310 530 {}
N 310 200 380 200 {}
N 310 110 310 200 {}
N 240 110 310 110 {}
N 460 480 460 500 {}
N 550 530 580 530 {}
N 550 480 550 530 {}
N 460 480 550 480 {}
N 380 480 460 480 {}
N 460 140 460 160 {}
N 550 110 580 110 {}
N 550 110 550 160 {}
N 460 160 550 160 {}
N 380 160 460 160 {}
N 380 480 380 500 {}
N 380 440 380 480 {}
N 380 390 380 440 {}
N 380 320 380 390 {}
N 380 250 380 320 {}
N 380 200 380 250 {}
N 380 160 380 200 {}
N 380 140 380 160 {}
N 1020 530 1040 530 {}
N 1020 110 1040 110 {}
N 40 320 200 320 {}
N 200 390 260 390 {}
N 200 250 260 250 {}
N 330 530 340 530 {}
N 330 460 330 530 {}
N 200 460 330 460 {}
N 330 110 340 110 {}
N 330 110 330 180 {}
N 200 180 330 180 {}
N 120 490 200 490 {}
N 120 490 120 500 {}
N 120 150 200 150 {}
N 120 140 120 150 {}
N 200 490 200 500 {}
N 200 460 200 490 {}
N 200 390 200 460 {}
N 200 320 200 390 {}
N 200 250 200 320 {}
N 200 180 200 250 {}
N 200 150 200 180 {}
N 200 140 200 150 {}
N 980 560 980 570 {}
N 890 560 890 570 {}
N 710 560 710 570 {}
N 620 560 620 570 {}
N 460 560 460 570 {}
N 380 560 380 570 {}
N 200 560 200 570 {}
N 120 560 120 570 {}
N 980 70 980 80 {}
N 890 70 890 80 {}
N 710 70 710 80 {}
N 620 70 620 80 {}
N 460 70 460 80 {}
N 380 70 380 80 {}
N 200 70 200 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 570 0 0 {name=n2s_p9 lab=VSS sim_pinnumber=2}
C {n2s_opin.sym} 40 320 0 0 {name=n2s_p17 lab=VOUT1 sim_pinnumber=3}
C {n2s_opin.sym} 410 320 0 1 {name=n2s_p18 lab=VOUT2 sim_pinnumber=4}
C {n2s_opin.sym} 1060 320 0 1 {name=n2s_p20 lab=VOUT3 sim_pinnumber=5}
C {n2s_opin.sym} 680 320 0 0 {name=n2s_p19 lab=VOUT4 sim_pinnumber=6}
C {n2s_pmos3__t1.sym} 80 80 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 240 80 0 1 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 340 80 0 0 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 500 80 0 1 {name=M3 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 580 80 0 0 {name=M10 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 750 80 0 1 {name=M9 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 850 80 0 0 {name=M8 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 1020 80 0 1 {name=M15 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_ind_h__t1.sym} 260 240 0 0 {name=L0 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_h__t1.sym} 830 240 0 1 {name=L1 model=inductor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 320 380 0 1 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 770 380 0 0 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 80 500 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 240 500 0 1 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 340 500 0 0 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 500 500 0 1 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 580 500 0 0 {name=M14 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 750 500 0 1 {name=M13 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 850 500 0 0 {name=M11 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 1020 500 0 1 {name=M12 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 200 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 380 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 460 70 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 620 70 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 710 70 0 0 {name=n2s_r6 lab=VDD}
C {n2s_vdd.sym} 890 70 0 0 {name=n2s_r7 lab=VDD}
C {n2s_vdd.sym} 980 70 0 0 {name=n2s_r8 lab=VDD}
C {n2s_gnd_named.sym} 200 570 0 0 {name=n2s_r10 lab=VSS}
C {n2s_gnd_named.sym} 380 570 0 0 {name=n2s_r11 lab=VSS}
C {n2s_gnd_named.sym} 460 570 0 0 {name=n2s_r12 lab=VSS}
C {n2s_gnd_named.sym} 620 570 0 0 {name=n2s_r13 lab=VSS}
C {n2s_gnd_named.sym} 710 570 0 0 {name=n2s_r14 lab=VSS}
C {n2s_gnd_named.sym} 890 570 0 0 {name=n2s_r15 lab=VSS}
C {n2s_gnd_named.sym} 980 570 0 0 {name=n2s_r16 lab=VSS}
C {n2s_lab.sym} 1040 110 0 0 {name=n2s_n21 lab=VOUT1}
C {n2s_lab.sym} 1040 530 0 0 {name=n2s_n22 lab=VOUT1}
C {n2s_lab.sym} 60 110 0 1 {name=n2s_n23 lab=VOUT4}
C {n2s_lab.sym} 60 530 0 1 {name=n2s_n24 lab=VOUT4}
