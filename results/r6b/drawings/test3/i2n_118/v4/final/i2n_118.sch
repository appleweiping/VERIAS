v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 540 120 570 {}
N 120 570 470 570 {}
N 470 570 820 570 {}
N 820 540 820 570 {}
N 470 570 470 580 {}
N 730 280 730 290 {}
N 730 280 900 280 {}
N 570 280 730 280 {}
N 430 280 570 280 {}
N 570 280 570 290 {}
N 570 240 570 280 {}
N 410 320 430 320 {}
N 430 280 430 320 {}
N 430 210 430 280 {}
N 410 210 430 210 {}
N 510 320 530 320 {}
N 510 250 510 320 {}
N 510 210 510 250 {}
N 510 210 530 210 {}
N 370 250 510 250 {}
N 210 250 370 250 {}
N 210 250 210 280 {}
N 210 280 210 290 {}
N 40 280 210 280 {}
N 370 250 370 290 {}
N 370 240 370 250 {}
N 40 610 430 610 {}
N 570 150 570 180 {}
N 470 150 570 150 {}
N 370 150 470 150 {}
N 370 150 370 180 {}
N 470 140 470 150 {}
N 820 450 820 480 {}
N 820 440 820 450 {}
N 780 450 820 450 {}
N 780 320 780 450 {}
N 770 320 780 320 {}
N 150 320 170 320 {}
N 150 320 150 450 {}
N 120 450 150 450 {}
N 120 450 120 480 {}
N 120 440 120 450 {}
N 40 110 430 110 {}
N 860 510 900 510 {}
N 40 510 80 510 {}
N 40 410 80 410 {}
N 470 70 470 80 {}
N 820 370 820 380 {}
N 120 370 120 380 {}
N 860 410 870 410 {}
N 470 640 470 650 {}
N 730 350 730 360 {}
N 570 350 570 360 {}
N 370 350 370 360 {}
N 210 350 210 360 {}
C {n2s_ipin.sym} 40 410 0 0 {name=n2s_p15 lab=CLK_2 sim_pinnumber=1}
C {n2s_vdd_pin.sym} 120 370 0 0 {name=n2s_p6 lab=VDD1 sim_pinnumber=2}
C {n2s_opin.sym} 40 280 0 0 {name=n2s_p13 lab=VOUT1 sim_pinnumber=3}
C {n2s_opin.sym} 900 280 0 1 {name=n2s_p14 lab=VOUT2 sim_pinnumber=4}
C {n2s_ipin.sym} 40 110 0 0 {name=n2s_p10 lab=CLK_3_ sim_pinnumber=5}
C {n2s_vdd_pin.sym} 470 70 0 0 {name=n2s_p1 lab=VDD2 sim_pinnumber=6}
C {n2s_ipin.sym} 40 610 0 0 {name=n2s_p9 lab=CLK_1 sim_pinnumber=7}
C {n2s_ipin.sym} 40 510 0 0 {name=n2s_p11 lab=VIN1 sim_pinnumber=8}
C {n2s_ipin.sym} 900 510 0 1 {name=n2s_p12 lab=VIN2 sim_pinnumber=9}
C {n2s_pmos_bs3__t1.sym} 430 80 0 0 {name=M5 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos_bs3__t1.sym} 410 180 0 1 {name=M3 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos_bs3__t1.sym} 530 180 0 0 {name=M4 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos3__t1.sym} 170 290 0 0 {name=M9 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 410 290 0 1 {name=M11 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 530 290 0 0 {name=M12 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 770 290 0 1 {name=M10 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos_bs3__t1.sym} 80 380 0 0 {name=M1 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos_bs3__t1.sym} 860 380 0 1 {name=M2 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 80 480 0 0 {name=M7 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 860 480 0 1 {name=M8 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos3__t1.sym} 430 580 0 0 {name=M6 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_gnd.sym} 210 360 0 0 {name=n2s_r2 lab=0}
C {n2s_gnd.sym} 370 360 0 0 {name=n2s_r3 lab=0}
C {n2s_gnd.sym} 570 360 0 0 {name=n2s_r4 lab=0}
C {n2s_gnd.sym} 730 360 0 0 {name=n2s_r5 lab=0}
C {n2s_vdd.sym} 820 370 0 0 {name=n2s_r7 lab=VDD1}
C {n2s_gnd.sym} 470 650 0 0 {name=n2s_r8 lab=0}
C {n2s_lab.sym} 870 410 0 0 {name=n2s_n16 lab=CLK_2}
C {n2s_lab.sym} 470 150 0 0 {name=n2s_n17 lab=net1}
C {n2s_lab.sym} 470 570 0 0 {name=n2s_n18 lab=net4}
C {n2s_lab.sym} 120 450 0 0 {name=n2s_n19 lab=net2}
C {n2s_lab.sym} 820 450 0 1 {name=n2s_n20 lab=net3}
