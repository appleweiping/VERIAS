v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 150 230 150 {}
N 120 140 120 150 {}
N 40 150 120 150 {}
N 230 110 230 150 {}
N 230 110 240 110 {}
N 230 150 230 200 {}
N 230 200 440 200 {}
N 700 250 720 250 {}
N 700 170 700 250 {}
N 440 170 700 170 {}
N 440 200 440 220 {}
N 440 170 440 200 {}
N 440 140 440 170 {}
N 970 150 1080 150 {}
N 1080 140 1080 150 {}
N 1080 150 1160 150 {}
N 970 150 970 180 {}
N 760 180 970 180 {}
N 480 250 680 250 {}
N 680 210 680 250 {}
N 680 210 760 210 {}
N 760 210 760 220 {}
N 760 180 760 210 {}
N 760 140 760 180 {}
N 970 110 970 150 {}
N 960 110 970 110 {}
N 920 320 920 500 {}
N 920 150 920 320 {}
N 920 140 920 150 {}
N 880 150 920 150 {}
N 880 110 880 150 {}
N 800 110 880 110 {}
N 280 320 280 500 {}
N 280 150 280 320 {}
N 280 140 280 150 {}
N 320 110 400 110 {}
N 320 110 320 150 {}
N 280 150 320 150 {}
N 760 420 760 490 {}
N 600 490 760 490 {}
N 600 490 600 500 {}
N 440 490 600 490 {}
N 440 420 440 490 {}
N 440 280 440 360 {}
N 760 280 760 360 {}
N 800 390 840 390 {}
N 360 390 400 390 {}
N 200 530 240 530 {}
N 40 110 80 110 {}
N 920 560 920 570 {}
N 600 560 600 570 {}
N 280 560 280 570 {}
N 1080 70 1080 80 {}
N 920 70 920 80 {}
N 760 70 760 80 {}
N 440 70 440 80 {}
N 280 70 280 80 {}
N 120 70 120 80 {}
N 960 530 970 530 {}
N 550 530 560 530 {}
N 1120 110 1130 110 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 280 570 0 0 {name=n2s_p7 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 360 390 0 0 {name=n2s_p10 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 840 390 0 1 {name=n2s_p11 lab=VIN2 sim_pinnumber=4}
C {n2s_opin.sym} 1160 150 0 1 {name=n2s_p12 lab=VOUT1 sim_pinnumber=5}
C {n2s_opin.sym} 40 150 0 0 {name=n2s_p13 lab=VOUT2 sim_pinnumber=6}
C {n2s_ipin.sym} 40 110 0 0 {name=n2s_p14 lab=VCLK1 sim_pinnumber=7}
C {n2s_ipin.sym} 200 530 0 0 {name=n2s_p15 lab=VCLK2 sim_pinnumber=8}
C {n2s_pmos3__t1.sym} 80 80 0 0 {name=M6 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 240 80 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 400 80 0 0 {name=M7 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 800 80 0 1 {name=M4 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 960 80 0 1 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 1120 80 0 1 {name=M5 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos_bs3__t1.sym} 480 220 0 1 {name=M9 model=nmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 720 220 0 0 {name=M8 model=nmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 400 360 0 0 {name=M11 model=nmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 800 360 0 1 {name=M10 model=nmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos3__t1.sym} 240 500 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 560 500 0 0 {name=M12 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 960 500 0 1 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 280 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 440 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 760 70 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 920 70 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 1080 70 0 0 {name=n2s_r6 lab=VDD}
C {n2s_gnd_named.sym} 600 570 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 920 570 0 0 {name=n2s_r9 lab=VSS}
C {n2s_lab.sym} 1130 110 0 0 {name=n2s_n16 lab=VCLK1}
C {n2s_lab.sym} 550 530 0 1 {name=n2s_n17 lab=VCLK1}
C {n2s_lab.sym} 970 530 0 0 {name=n2s_n18 lab=VCLK2}
C {n2s_lab.sym} 600 490 0 0 {name=n2s_n19 lab=net22}
C {n2s_lab.sym} 280 320 0 0 {name=n2s_n20 lab=net13}
C {n2s_lab.sym} 920 320 0 1 {name=n2s_n21 lab=net39}
C {n2s_note_net.sym} 765 316 0 0 {name=n2s_t22 txt=net17}
C {n2s_note_net.sym} 445 316 0 0 {name=n2s_t23 txt=net27}
