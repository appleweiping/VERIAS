v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 370 110 380 110 {}
N 370 110 370 200 {}
N 360 200 370 200 {}
N 360 250 380 250 {}
N 360 200 360 250 {}
N 120 150 220 150 {}
N 120 140 120 150 {}
N 40 150 120 150 {}
N 220 200 360 200 {}
N 220 150 220 200 {}
N 220 200 220 220 {}
N 220 140 220 150 {}
N 220 440 340 440 {}
N 340 410 340 440 {}
N 120 440 220 440 {}
N 120 420 120 440 {}
N 220 390 290 390 {}
N 220 440 220 500 {}
N 220 390 220 440 {}
N 220 280 220 390 {}
N 280 110 280 250 {}
N 260 250 280 250 {}
N 280 110 350 110 {}
N 350 110 350 180 {}
N 350 180 420 180 {}
N 420 140 420 150 {}
N 420 150 420 180 {}
N 420 180 420 220 {}
N 420 150 520 150 {}
N 520 140 520 150 {}
N 260 110 280 110 {}
N 420 330 520 330 {}
N 520 280 520 330 {}
N 420 390 420 500 {}
N 420 330 420 390 {}
N 420 280 420 330 {}
N 350 390 420 390 {}
N 320 630 320 640 {}
N 320 630 420 630 {}
N 420 560 420 630 {}
N 220 630 320 630 {}
N 220 560 220 630 {}
N 460 530 600 530 {}
N 40 530 180 530 {}
N 140 670 280 670 {}
N 300 470 320 470 {}
N 320 410 320 470 {}
N 40 110 80 110 {}
N 560 110 600 110 {}
N 520 210 520 220 {}
N 120 350 120 360 {}
N 520 70 520 80 {}
N 420 70 420 80 {}
N 220 70 220 80 {}
N 120 70 120 80 {}
N 70 390 80 390 {}
N 560 250 570 250 {}
N 320 700 320 710 {}
C {n2s_ipin.sym} 300 470 0 0 {name=n2s_p10 lab=FCLK_2 sim_pinnumber=1}
C {n2s_opin.sym} 40 150 0 0 {name=n2s_p8 lab=COMP sim_pinnumber=2}
C {n2s_ipin.sym} 40 110 0 0 {name=n2s_p14 lab=FCLK_4 sim_pinnumber=3}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=4}
C {n2s_ipin.sym} 600 110 0 1 {name=n2s_p13 lab=FCLK_3 sim_pinnumber=5}
C {n2s_ipin.sym} 140 670 0 0 {name=n2s_p9 lab=FCLK_1 sim_pinnumber=6}
C {n2s_ipin.sym} 600 530 0 1 {name=n2s_p12 lab=VREG sim_pinnumber=7}
C {n2s_ipin.sym} 40 530 0 0 {name=n2s_p11 lab=VREF sim_pinnumber=8}
C {n2s_pmos3__t1.sym} 80 80 0 0 {name=M5 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 260 80 0 1 {name=M4 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 380 80 0 0 {name=M6 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 560 80 0 1 {name=M7 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos_bs3__t1.sym} 260 220 0 1 {name=M2 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 380 220 0 0 {name=M11 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos3__t1.sym} 80 360 0 0 {name=M3 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_sw_p4_h__t1.sym} 290 370 0 0 {name=M1 model=pmos format="@name @@d @@g @@s @@b @model"}
C {n2s_nmos_bs3__t1.sym} 560 220 0 1 {name=M12 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 180 500 0 0 {name=M10 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 460 500 0 1 {name=M9 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos3__t1.sym} 280 640 0 0 {name=M8 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 220 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 420 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 520 70 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 120 350 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 520 210 0 0 {name=n2s_r6 lab=VDD}
C {n2s_gnd.sym} 320 710 0 0 {name=n2s_r7 lab=0}
C {n2s_lab.sym} 570 250 0 0 {name=n2s_n15 lab=FCLK_3}
C {n2s_lab.sym} 70 390 0 1 {name=n2s_n16 lab=FCLK_4}
C {n2s_lab.sym} 420 390 0 0 {name=n2s_n17 lab=net3}
C {n2s_lab.sym} 280 110 0 0 {name=n2s_n18 lab=net1}
C {n2s_lab.sym} 160 440 0 0 {name=n2s_n19 lab=net2}
C {n2s_lab.sym} 320 630 0 0 {name=n2s_n20 lab=net4}
