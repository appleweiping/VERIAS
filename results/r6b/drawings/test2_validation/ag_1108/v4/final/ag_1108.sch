v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1110 800 1110 880 {}
N 1340 580 1340 710 {}
N 1110 710 1340 710 {}
N 1110 710 1110 800 {}
N 1010 710 1110 710 {}
N 1340 570 1340 580 {}
N 1340 580 1390 580 {}
N 720 800 1110 800 {}
N 720 800 720 840 {}
N 700 840 720 840 {}
N 350 880 730 880 {}
N 730 840 730 880 {}
N 730 840 760 840 {}
N 120 570 120 580 {}
N 70 580 120 580 {}
N 120 580 120 710 {}
N 120 710 350 710 {}
N 350 710 350 880 {}
N 350 710 450 710 {}
N 1340 240 1390 240 {}
N 970 50 970 80 {}
N 1340 50 1340 240 {}
N 970 50 1340 50 {}
N 700 240 710 240 {}
N 710 50 710 240 {}
N 710 50 970 50 {}
N 1340 240 1340 250 {}
N 70 240 120 240 {}
N 120 240 120 250 {}
N 120 60 120 240 {}
N 120 60 490 60 {}
N 490 60 490 70 {}
N 490 70 490 80 {}
N 730 240 760 240 {}
N 730 70 730 240 {}
N 490 70 730 70 {}
N 700 540 710 540 {}
N 710 380 710 540 {}
N 710 380 970 380 {}
N 970 140 970 380 {}
N 490 140 490 360 {}
N 730 540 760 540 {}
N 730 360 730 540 {}
N 490 360 730 360 {}
N 490 360 490 380 {}
N 970 440 970 670 {}
N 970 670 970 680 {}
N 920 670 970 670 {}
N 920 670 920 840 {}
N 820 840 920 840 {}
N 490 440 490 670 {}
N 490 670 530 670 {}
N 530 670 530 840 {}
N 530 840 640 840 {}
N 490 670 490 680 {}
N 1110 410 1180 410 {}
N 1110 410 1110 540 {}
N 1010 410 1110 410 {}
N 820 540 1110 540 {}
N 1110 540 1110 550 {}
N 1010 110 1110 110 {}
N 1110 240 1110 250 {}
N 1110 110 1110 240 {}
N 820 240 1110 240 {}
N 1110 110 1180 110 {}
N 350 110 350 240 {}
N 350 110 450 110 {}
N 280 110 350 110 {}
N 350 240 350 250 {}
N 350 240 640 240 {}
N 350 410 450 410 {}
N 280 410 350 410 {}
N 350 540 640 540 {}
N 350 410 350 540 {}
N 350 540 350 550 {}
N 120 310 120 510 {}
N 1340 310 1340 510 {}
N 350 940 350 950 {}
N 310 950 350 950 {}
N 180 110 220 110 {}
N 180 410 220 410 {}
N 970 740 970 750 {}
N 490 740 490 750 {}
N 1110 610 1110 620 {}
N 350 610 350 620 {}
N 1110 310 1110 320 {}
N 350 310 350 320 {}
N 1240 110 1250 110 {}
N 1240 410 1250 410 {}
N 1110 940 1110 950 {}
C {n2s_gnd_named_pin.sym} 350 320 0 0 {name=n2s_p1 lab=VSS sim_pinnumber=1}
C {n2s_ipin.sym} 70 580 0 0 {name=n2s_p7 lab=VIN1 sim_pinnumber=2}
C {n2s_ipin.sym} 1390 580 0 1 {name=n2s_p8 lab=VIN2 sim_pinnumber=3}
C {n2s_opin.sym} 70 240 0 0 {name=n2s_p9 lab=VOUT1 sim_pinnumber=4}
C {n2s_opin.sym} 1390 240 0 1 {name=n2s_p10 lab=VOUT2 sim_pinnumber=5}
C {n2s_ipin.sym} 310 950 0 0 {name=n2s_p11 lab=VB1 sim_pinnumber=6}
C {n2s_ipin.sym} 180 410 0 0 {name=n2s_p12 lab=VB2 sim_pinnumber=7}
C {n2s_ipin.sym} 180 110 0 0 {name=n2s_p13 lab=VB3 sim_pinnumber=8}
C {n2s_res_h__t1.sym} 280 100 0 1 {name=R3 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 450 80 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 1010 80 0 1 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_h__t1.sym} 1240 100 0 1 {name=R5 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 110 250 0 0 {name=R6 model=resistor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 340 250 0 0 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 640 230 0 0 {name=C11 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 820 230 0 1 {name=C10 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 1120 250 0 1 {name=C2 model=capacitor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 1350 250 0 1 {name=R7 model=resistor format="@name @@p @@n @model"}
C {n2s_res_h__t1.sym} 280 400 0 1 {name=R2 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 450 380 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 1010 380 0 1 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_h__t1.sym} 1240 400 0 1 {name=R4 model=resistor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 110 510 0 0 {name=C8 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 340 550 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 640 530 0 0 {name=C7 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 820 530 0 1 {name=C6 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 1120 550 0 1 {name=C3 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 1350 510 0 1 {name=C9 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 450 680 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 1010 680 0 1 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 340 880 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 700 830 0 1 {name=C4 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 760 830 0 0 {name=C5 model=capacitor format="@name @@p @@n @model"}
C {n2s_res_v_fv__t1.sym} 1120 880 0 1 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_gnd_named.sym} 1110 320 0 0 {name=n2s_r2 lab=VSS}
C {n2s_gnd_named.sym} 350 620 0 0 {name=n2s_r3 lab=VSS}
C {n2s_gnd_named.sym} 1110 620 0 0 {name=n2s_r4 lab=VSS}
C {n2s_gnd_named.sym} 490 750 0 0 {name=n2s_r5 lab=VSS}
C {n2s_gnd_named.sym} 970 750 0 0 {name=n2s_r6 lab=VSS}
C {n2s_lab_below.sym} 1110 950 0 0 {name=n2s_n14 lab=VB1}
C {n2s_lab.sym} 1250 410 0 0 {name=n2s_n15 lab=VB2}
C {n2s_lab.sym} 1250 110 0 0 {name=n2s_n16 lab=VB3}
C {n2s_lab.sym} 350 410 0 0 {name=n2s_n17 lab=net10}
C {n2s_lab.sym} 350 110 0 0 {name=n2s_n18 lab=net11}
C {n2s_lab.sym} 1110 110 0 0 {name=n2s_n19 lab=net30}
C {n2s_lab.sym} 1110 410 0 0 {name=n2s_n20 lab=net31}
C {n2s_lab.sym} 490 670 0 0 {name=n2s_n21 lab=net13}
C {n2s_lab.sym} 490 360 0 0 {name=n2s_n22 lab=net14}
C {n2s_lab.sym} 970 670 0 0 {name=n2s_n23 lab=net21}
C {n2s_lab.sym} 970 370 0 0 {name=n2s_n24 lab=net22}
C {n2s_note_net.sym} 1345 406 0 0 {name=n2s_t25 txt=net33}
C {n2s_note_net.sym} 87 406 0 0 {name=n2s_t26 txt=net34}
