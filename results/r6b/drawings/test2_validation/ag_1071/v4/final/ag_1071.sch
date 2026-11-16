v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 700 570 770 570 {}
N 700 560 700 570 {}
N 510 570 700 570 {}
N 510 600 510 640 {}
N 510 570 510 600 {}
N 510 560 510 570 {}
N 370 600 510 600 {}
N 350 810 370 810 {}
N 370 600 370 810 {}
N 370 530 370 600 {}
N 350 530 370 530 {}
N 450 810 470 810 {}
N 450 570 450 810 {}
N 450 530 450 570 {}
N 450 530 470 530 {}
N 310 570 450 570 {}
N 310 570 310 640 {}
N 310 560 310 570 {}
N 120 570 310 570 {}
N 50 570 120 570 {}
N 120 560 120 570 {}
N 220 280 220 350 {}
N 220 350 250 350 {}
N 250 350 250 530 {}
N 160 530 250 530 {}
N 250 670 270 670 {}
N 250 530 250 670 {}
N 220 350 220 360 {}
N 600 280 600 350 {}
N 600 350 600 360 {}
N 550 670 570 670 {}
N 570 530 570 670 {}
N 570 350 600 350 {}
N 570 350 570 530 {}
N 570 530 660 530 {}
N 220 150 220 220 {}
N 220 150 410 150 {}
N 410 150 600 150 {}
N 600 150 600 220 {}
N 410 140 410 150 {}
N 510 700 510 780 {}
N 310 700 310 780 {}
N 640 250 680 250 {}
N 140 250 180 250 {}
N 140 390 180 390 {}
N 510 840 510 850 {}
N 310 840 310 850 {}
N 600 420 600 430 {}
N 220 420 220 430 {}
N 700 490 700 500 {}
N 510 490 510 500 {}
N 310 490 310 500 {}
N 120 490 120 500 {}
N 410 70 410 80 {}
N 640 390 650 390 {}
N 360 110 370 110 {}
C {n2s_vdd_pin.sym} 410 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 220 430 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 140 250 0 0 {name=n2s_p10 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 680 250 0 1 {name=n2s_p11 lab=VIN2 sim_pinnumber=4}
C {n2s_opin.sym} 50 570 0 0 {name=n2s_p12 lab=VOUT1 sim_pinnumber=5}
C {n2s_opin.sym} 770 570 0 1 {name=n2s_p13 lab=VOUT2 sim_pinnumber=6}
C {n2s_ipin.sym} 140 390 0 0 {name=n2s_p14 lab=VCLK1 sim_pinnumber=7}
C {n2s_pmos3__t1.sym} 370 80 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 180 220 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 640 220 0 1 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 180 360 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 640 360 0 1 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 160 500 0 1 {name=M8 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 350 500 0 1 {name=M7 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 470 500 0 0 {name=M6 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 660 500 0 0 {name=M5 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 270 640 0 0 {name=M10 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 550 640 0 1 {name=M9 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 350 780 0 1 {name=M12 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 470 780 0 0 {name=M11 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_gnd_named.sym} 600 430 0 0 {name=n2s_r3 lab=VSS}
C {n2s_vdd.sym} 120 490 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 310 490 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 510 490 0 0 {name=n2s_r6 lab=VDD}
C {n2s_vdd.sym} 700 490 0 0 {name=n2s_r7 lab=VDD}
C {n2s_gnd_named.sym} 310 850 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 510 850 0 0 {name=n2s_r9 lab=VSS}
C {n2s_lab.sym} 360 110 0 1 {name=n2s_n15 lab=VCLK1}
C {n2s_lab.sym} 650 390 0 0 {name=n2s_n16 lab=VCLK1}
C {n2s_lab.sym} 570 530 0 0 {name=n2s_n17 lab=net17}
C {n2s_lab.sym} 220 350 0 0 {name=n2s_n18 lab=net30}
C {n2s_lab.sym} 410 150 0 0 {name=n2s_n19 lab=net10}
C {n2s_note_net.sym} 315 736 0 0 {name=n2s_t20 txt=net33}
C {n2s_note_net.sym} 515 736 0 0 {name=n2s_t21 txt=net34}
