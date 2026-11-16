v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1220 490 1220 500 {}
N 1220 140 1220 150 {}
N 920 250 940 250 {}
N 1220 490 1280 490 {}
N 1280 490 1280 500 {}
N 900 250 920 250 {}
N 1220 150 1280 150 {}
N 1280 140 1280 150 {}
N 920 250 920 270 {}
N 920 270 1220 270 {}
N 1220 270 1220 490 {}
N 1220 150 1220 270 {}
N 120 490 180 490 {}
N 120 490 120 500 {}
N 480 250 480 270 {}
N 180 270 480 270 {}
N 180 270 180 490 {}
N 480 250 500 250 {}
N 180 490 180 500 {}
N 120 140 120 150 {}
N 120 150 180 150 {}
N 180 140 180 150 {}
N 180 150 180 270 {}
N 460 250 480 250 {}
N 860 490 860 500 {}
N 1020 490 1020 500 {}
N 860 490 1020 490 {}
N 860 430 860 490 {}
N 860 420 860 430 {}
N 610 430 860 430 {}
N 580 530 610 530 {}
N 610 430 610 530 {}
N 610 390 610 430 {}
N 610 390 620 390 {}
N 580 390 610 390 {}
N 540 490 540 500 {}
N 540 460 800 460 {}
N 540 460 540 490 {}
N 540 420 540 460 {}
N 800 530 820 530 {}
N 800 460 800 530 {}
N 800 390 800 460 {}
N 800 390 820 390 {}
N 780 390 800 390 {}
N 380 490 540 490 {}
N 380 490 380 500 {}
N 540 150 540 220 {}
N 540 150 570 150 {}
N 700 140 700 150 {}
N 570 150 700 150 {}
N 570 150 570 320 {}
N 520 320 570 320 {}
N 520 320 520 390 {}
N 520 390 540 390 {}
N 700 150 700 160 {}
N 700 160 830 160 {}
N 860 390 880 390 {}
N 880 320 880 390 {}
N 830 320 880 320 {}
N 830 160 830 320 {}
N 860 160 860 220 {}
N 830 160 860 160 {}
N 1340 110 1360 110 {}
N 1320 110 1340 110 {}
N 1320 530 1340 530 {}
N 1340 110 1340 530 {}
N 40 110 60 110 {}
N 60 110 80 110 {}
N 60 110 60 530 {}
N 60 530 80 530 {}
N 860 290 1020 290 {}
N 1020 290 1020 360 {}
N 860 290 860 360 {}
N 860 280 860 290 {}
N 380 290 540 290 {}
N 380 290 380 360 {}
N 540 290 540 360 {}
N 540 280 540 290 {}
N 320 530 340 530 {}
N 320 390 320 530 {}
N 300 390 320 390 {}
N 320 390 340 390 {}
N 1060 390 1070 390 {}
N 1070 390 1070 460 {}
N 1060 530 1070 530 {}
N 1070 460 1070 530 {}
N 1070 460 1080 460 {}
N 1280 560 1280 570 {}
N 1220 560 1220 570 {}
N 1020 560 1020 570 {}
N 860 560 860 570 {}
N 540 560 540 570 {}
N 380 560 380 570 {}
N 180 560 180 570 {}
N 120 560 120 570 {}
N 1020 420 1020 430 {}
N 380 420 380 430 {}
N 1280 70 1280 80 {}
N 1220 70 1220 80 {}
N 700 70 700 80 {}
N 180 70 180 80 {}
N 120 70 120 80 {}
N 1170 530 1180 530 {}
N 220 530 230 530 {}
N 1170 110 1180 110 {}
N 220 110 230 110 {}
N 650 110 660 110 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 380 430 0 0 {name=n2s_p6 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 110 0 0 {name=n2s_p16 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 1360 110 0 1 {name=n2s_p17 lab=VIN2 sim_pinnumber=4}
C {n2s_opin.sym} 780 390 0 0 {name=n2s_p18 lab=VOUT1 sim_pinnumber=5}
C {n2s_opin.sym} 620 390 0 1 {name=n2s_p19 lab=VOUT2 sim_pinnumber=6}
C {n2s_opin.sym} 460 250 0 0 {name=n2s_p20 lab=VOUT3 sim_pinnumber=7}
C {n2s_opin.sym} 940 250 0 1 {name=n2s_p21 lab=VOUT4 sim_pinnumber=8}
C {n2s_ipin.sym} 300 390 0 0 {name=n2s_p22 lab=VCLK1 sim_pinnumber=9}
C {n2s_pmos3__t1.sym} 80 80 0 0 {name=M11 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 220 80 0 1 {name=M12 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 660 80 0 0 {name=M10 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 1180 80 0 0 {name=M13 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 1320 80 0 1 {name=M14 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos_bs3__t1.sym} 500 220 0 0 {name=M0 model=pmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos_bs3__t1.sym} 900 220 0 1 {name=M1 model=pmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos3__t1.sym} 340 360 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos4__t1.sym} 580 360 0 1 {name=M2 model=pmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_pmos4__t1.sym} 820 360 0 0 {name=M3 model=pmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_nmos3__t1.sym} 1060 360 0 1 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 80 500 0 0 {name=M15 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 220 500 0 1 {name=M16 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 340 500 0 0 {name=M9 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 580 500 0 1 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 820 500 0 0 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 1060 500 0 1 {name=M8 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 1180 500 0 0 {name=M17 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 1320 500 0 1 {name=M18 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 180 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 700 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 1220 70 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 1280 70 0 0 {name=n2s_r5 lab=VDD}
C {n2s_gnd_named.sym} 1020 430 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 120 570 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 180 570 0 0 {name=n2s_r9 lab=VSS}
C {n2s_gnd_named.sym} 380 570 0 0 {name=n2s_r10 lab=VSS}
C {n2s_gnd_named.sym} 540 570 0 0 {name=n2s_r11 lab=VSS}
C {n2s_gnd_named.sym} 860 570 0 0 {name=n2s_r12 lab=VSS}
C {n2s_gnd_named.sym} 1020 570 0 0 {name=n2s_r13 lab=VSS}
C {n2s_gnd_named.sym} 1220 570 0 0 {name=n2s_r14 lab=VSS}
C {n2s_gnd_named.sym} 1280 570 0 0 {name=n2s_r15 lab=VSS}
C {n2s_lab.sym} 650 110 0 1 {name=n2s_n23 lab=VCLK1}
C {n2s_lab.sym} 230 110 0 0 {name=n2s_n24 lab=VCM1}
C {n2s_lab.sym} 1170 110 0 1 {name=n2s_n25 lab=VCM1}
C {n2s_lab.sym} 230 530 0 0 {name=n2s_n26 lab=VCM1}
C {n2s_lab.sym} 1170 530 0 1 {name=n2s_n27 lab=VCM1}
C {n2s_lab.sym} 1080 460 0 0 {name=n2s_n28 lab=VCLK1}
C {n2s_lab.sym} 570 150 0 0 {name=n2s_n29 lab=net81}
C {n2s_lab.sym} 440 290 0 0 {name=n2s_n30 lab=net36}
C {n2s_lab.sym} 960 290 0 1 {name=n2s_n31 lab=net55}
