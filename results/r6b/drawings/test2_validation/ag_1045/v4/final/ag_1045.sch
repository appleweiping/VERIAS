v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 240 150 240 670 {}
N 240 670 350 670 {}
N 240 150 290 150 {}
N 240 670 240 950 {}
N 240 950 450 950 {}
N 210 150 240 150 {}
N 210 140 210 150 {}
N 290 150 290 220 {}
N 290 140 290 150 {}
N 290 150 840 150 {}
N 840 110 840 150 {}
N 840 110 850 110 {}
N 890 150 890 180 {}
N 890 140 890 150 {}
N 820 180 890 180 {}
N 820 110 820 180 {}
N 330 110 820 110 {}
N 890 180 890 220 {}
N 890 150 940 150 {}
N 940 670 940 950 {}
N 730 950 940 950 {}
N 940 150 940 670 {}
N 830 670 940 670 {}
N 940 150 970 150 {}
N 970 140 970 150 {}
N 890 280 890 440 {}
N 890 440 890 500 {}
N 690 440 890 440 {}
N 690 430 690 440 {}
N 690 420 690 430 {}
N 650 430 690 430 {}
N 650 390 650 430 {}
N 620 390 650 390 {}
N 650 430 650 490 {}
N 450 490 650 490 {}
N 450 490 450 530 {}
N 330 530 450 530 {}
N 490 430 490 440 {}
N 470 440 490 440 {}
N 470 530 850 530 {}
N 470 440 470 530 {}
N 290 280 290 440 {}
N 290 440 470 440 {}
N 290 440 290 500 {}
N 490 430 530 430 {}
N 530 390 530 430 {}
N 530 390 560 390 {}
N 490 420 490 430 {}
N 690 760 690 780 {}
N 550 760 690 760 {}
N 540 760 550 760 {}
N 540 670 540 760 {}
N 530 670 540 670 {}
N 690 710 690 760 {}
N 690 700 690 710 {}
N 550 760 550 810 {}
N 530 810 550 810 {}
N 690 710 790 710 {}
N 790 700 790 710 {}
N 790 710 800 710 {}
N 490 740 490 780 {}
N 560 670 630 670 {}
N 560 670 560 740 {}
N 490 740 560 740 {}
N 490 710 490 740 {}
N 630 670 650 670 {}
N 390 710 490 710 {}
N 390 700 390 710 {}
N 380 710 390 710 {}
N 630 670 630 810 {}
N 630 810 650 810 {}
N 490 700 490 710 {}
N 690 290 690 360 {}
N 590 290 690 290 {}
N 590 280 590 290 {}
N 490 290 590 290 {}
N 490 290 490 360 {}
N 590 410 590 470 {}
N 550 470 590 470 {}
N 690 840 690 920 {}
N 490 840 490 920 {}
N 730 390 770 390 {}
N 410 390 450 390 {}
N 130 110 170 110 {}
N 40 250 80 250 {}
N 690 980 690 990 {}
N 490 980 490 990 {}
N 890 560 890 570 {}
N 290 560 290 570 {}
N 790 630 790 640 {}
N 690 630 690 640 {}
N 490 630 490 640 {}
N 390 630 390 640 {}
N 590 210 590 220 {}
N 120 210 120 220 {}
N 970 70 970 80 {}
N 890 70 890 80 {}
N 290 70 290 80 {}
N 210 70 210 80 {}
N 840 250 850 250 {}
N 330 250 340 250 {}
N 1010 110 1020 110 {}
N 540 250 550 250 {}
N 120 280 120 290 {}
C {n2s_vdd_pin.sym} 210 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 290 570 0 0 {name=n2s_p7 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 410 390 0 0 {name=n2s_p17 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 770 390 0 1 {name=n2s_p18 lab=VIN2 sim_pinnumber=4}
C {n2s_ipin.sym} 40 250 0 0 {name=n2s_p19 lab=IB1 sim_pinnumber=5}
C {n2s_ipin.sym} 130 110 0 0 {name=n2s_p20 lab=VCLK1 sim_pinnumber=6}
C {n2s_ipin.sym} 550 470 0 0 {name=n2s_p21 lab=VCLK2 sim_pinnumber=7}
C {n2s_opin.sym} 380 710 0 0 {name=n2s_p15 lab=LOGICQ1 sim_pinnumber=8}
C {n2s_opin.sym} 800 710 0 1 {name=n2s_p16 lab=LOGICQ2 sim_pinnumber=9}
C {n2s_pmos3__t1.sym} 170 80 0 0 {name=M5 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 330 80 0 1 {name=M4 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 850 80 0 0 {name=M3 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 1010 80 0 1 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 80 220 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 330 220 0 1 {name=M11 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 550 220 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 850 220 0 0 {name=M10 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 450 360 0 0 {name=M8 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_sw_n3_h__t1.sym} 620 370 0 1 {name=M16 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 730 360 0 1 {name=M9 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 330 500 0 1 {name=M18 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 850 500 0 0 {name=M17 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 350 640 0 0 {name=M6 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 530 640 0 1 {name=M7 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 650 640 0 0 {name=M12 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 830 640 0 1 {name=M13 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 530 780 0 1 {name=M14 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 650 780 0 0 {name=M15 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 450 920 0 0 {name=M19 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 730 920 0 1 {name=M20 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 290 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 890 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 970 70 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 120 210 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 590 210 0 0 {name=n2s_r6 lab=VDD}
C {n2s_gnd_named.sym} 890 570 0 0 {name=n2s_r8 lab=VSS}
C {n2s_vdd.sym} 390 630 0 0 {name=n2s_r9 lab=VDD}
C {n2s_vdd.sym} 490 630 0 0 {name=n2s_r10 lab=VDD}
C {n2s_vdd.sym} 690 630 0 0 {name=n2s_r11 lab=VDD}
C {n2s_vdd.sym} 790 630 0 0 {name=n2s_r12 lab=VDD}
C {n2s_gnd_named.sym} 490 990 0 0 {name=n2s_r13 lab=VSS}
C {n2s_gnd_named.sym} 690 990 0 0 {name=n2s_r14 lab=VSS}
C {n2s_lab_below.sym} 120 290 0 0 {name=n2s_n22 lab=IB1}
C {n2s_lab.sym} 540 250 0 1 {name=n2s_n23 lab=IB1}
C {n2s_lab.sym} 1020 110 0 0 {name=n2s_n24 lab=VCLK1}
C {n2s_lab.sym} 340 250 0 0 {name=n2s_n25 lab=VCLK1}
C {n2s_lab.sym} 840 250 0 1 {name=n2s_n26 lab=VCLK1}
C {n2s_lab.sym} 850 670 0 0 {name=n2s_n27 lab=net21}
C {n2s_lab.sym} 240 150 0 0 {name=n2s_n28 lab=net33}
C {n2s_lab.sym} 290 440 0 0 {name=n2s_n29 lab=net26}
C {n2s_lab.sym} 650 430 0 0 {name=n2s_n30 lab=net51}
C {n2s_lab.sym} 590 290 0 0 {name=n2s_n31 lab=net13}
C {n2s_note_net.sym} 495 876 0 0 {name=n2s_t32 txt=net57}
C {n2s_note_net.sym} 695 876 0 0 {name=n2s_t33 txt=net58}
