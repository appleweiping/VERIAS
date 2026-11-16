v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 550 530 560 530 {}
N 120 490 120 500 {}
N 230 490 280 490 {}
N 230 490 230 530 {}
N 970 470 970 530 {}
N 550 470 970 470 {}
N 550 470 550 530 {}
N 970 530 1200 530 {}
N 960 530 970 530 {}
N 160 530 230 530 {}
N 280 490 280 500 {}
N 120 420 120 490 {}
N 330 530 550 530 {}
N 330 460 330 530 {}
N 280 460 330 460 {}
N 280 460 280 490 {}
N 280 360 280 460 {}
N 160 390 180 390 {}
N 180 390 180 490 {}
N 120 490 180 490 {}
N 180 490 230 490 {}
N 230 530 240 530 {}
N 120 300 170 300 {}
N 170 250 170 300 {}
N 120 280 120 300 {}
N 160 250 170 250 {}
N 170 250 1040 250 {}
N 120 300 120 360 {}
N 760 190 960 190 {}
N 960 110 960 190 {}
N 960 110 1200 110 {}
N 760 190 760 360 {}
N 760 140 760 190 {}
N 490 110 700 110 {}
N 800 110 880 110 {}
N 800 110 800 160 {}
N 700 160 800 160 {}
N 700 110 700 160 {}
N 700 110 720 110 {}
N 440 140 440 160 {}
N 490 110 490 160 {}
N 440 160 490 160 {}
N 440 160 440 360 {}
N 480 110 490 110 {}
N 1240 150 1310 150 {}
N 1240 140 1240 150 {}
N 1240 150 1240 430 {}
N 1240 430 1240 500 {}
N 1080 430 1240 430 {}
N 1080 420 1080 430 {}
N 920 220 920 500 {}
N 920 140 920 220 {}
N 920 220 1080 220 {}
N 760 420 760 440 {}
N 600 440 760 440 {}
N 600 440 600 500 {}
N 440 440 600 440 {}
N 440 420 440 440 {}
N 120 140 120 150 {}
N 160 110 170 110 {}
N 170 110 170 150 {}
N 120 150 170 150 {}
N 120 150 120 220 {}
N 1080 280 1080 360 {}
N 800 390 840 390 {}
N 360 390 400 390 {}
N 280 290 280 300 {}
N 1240 70 1240 80 {}
N 920 70 920 80 {}
N 760 70 760 80 {}
N 440 70 440 80 {}
N 120 70 120 80 {}
N 1240 560 1240 570 {}
N 920 560 920 570 {}
N 600 560 600 570 {}
N 280 560 280 570 {}
N 120 560 120 570 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_opin.sym} 1310 150 0 1 {name=n2s_p14 lab=Vo sim_pinnumber=2}
C {n2s_ipin.sym} 360 390 0 0 {name=n2s_p12 lab=Vin_m sim_pinnumber=3}
C {n2s_ipin.sym} 840 390 0 1 {name=n2s_p13 lab=Vin_p sim_pinnumber=4}
C {n2s_pmos3__t1.sym} 160 80 0 1 {name=M3 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 480 80 0 1 {name=M7 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 720 80 0 0 {name=M5 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 880 80 0 0 {name=M6 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 1200 80 0 0 {name=M4 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos_bs3__t1.sym} 160 220 0 1 {name=M2 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_vsrc__t1.sym} 260 300 0 0 {name=V1 value="DC 0" format="@name @@p @@n @value"}
C {n2s_nmos_bs3__t1.sym} 1040 220 0 0 {name=M9 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos_bs3__t1.sym} 160 360 0 1 {name=M1 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 400 360 0 0 {name=M11 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 800 360 0 1 {name=M15 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_cap_v__t1.sym} 1070 360 0 0 {name=C1 model=cap format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 160 500 0 1 {name=M8 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 240 500 0 0 {name=M10 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 560 500 0 0 {name=M14 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 960 500 0 1 {name=M13 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 1200 500 0 0 {name=M12 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 440 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 760 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 920 70 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 1240 70 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 280 290 0 0 {name=n2s_r6 lab=VDD}
C {n2s_gnd.sym} 120 570 0 0 {name=n2s_r7 lab=0}
C {n2s_gnd.sym} 280 570 0 0 {name=n2s_r8 lab=0}
C {n2s_gnd.sym} 600 570 0 0 {name=n2s_r9 lab=0}
C {n2s_gnd.sym} 920 570 0 0 {name=n2s_r10 lab=0}
C {n2s_gnd.sym} 1240 570 0 0 {name=n2s_r11 lab=0}
C {n2s_lab.sym} 120 490 0 0 {name=n2s_n15 lab=net1}
C {n2s_lab.sym} 120 300 0 0 {name=n2s_n16 lab=net2}
C {n2s_lab.sym} 440 160 0 0 {name=n2s_n17 lab=net4}
C {n2s_lab.sym} 680 440 0 0 {name=n2s_n18 lab=net8}
C {n2s_lab.sym} 120 150 0 1 {name=n2s_n19 lab=net6}
C {n2s_lab.sym} 920 220 0 0 {name=n2s_n20 lab=net3}
C {n2s_lab_below.sym} 760 190 0 0 {name=n2s_n21 lab=net7}
C {n2s_note_net.sym} 1085 316 0 0 {name=n2s_t22 txt=net5}
