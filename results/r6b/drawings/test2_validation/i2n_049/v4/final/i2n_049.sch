v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 140 120 160 {}
N 120 160 120 500 {}
N 500 110 720 110 {}
N 500 110 500 170 {}
N 170 170 500 170 {}
N 170 160 170 170 {}
N 120 160 170 160 {}
N 160 110 170 110 {}
N 170 110 170 160 {}
N 760 150 800 150 {}
N 800 110 800 150 {}
N 800 110 880 110 {}
N 760 140 760 150 {}
N 760 150 760 500 {}
N 920 150 920 500 {}
N 920 140 920 150 {}
N 920 150 990 150 {}
N 440 280 440 290 {}
N 600 290 600 360 {}
N 440 290 600 290 {}
N 280 290 440 290 {}
N 280 290 280 360 {}
N 160 530 230 530 {}
N 230 480 230 530 {}
N 230 480 280 480 {}
N 280 480 280 500 {}
N 280 420 280 480 {}
N 230 530 240 530 {}
N 600 420 600 480 {}
N 600 480 600 500 {}
N 650 530 720 530 {}
N 640 530 650 530 {}
N 600 480 650 480 {}
N 650 480 650 530 {}
N 440 140 440 220 {}
N 200 390 240 390 {}
N 640 390 680 390 {}
N 360 250 400 250 {}
N 920 70 920 80 {}
N 760 70 760 80 {}
N 440 70 440 80 {}
N 120 70 120 80 {}
N 920 560 920 570 {}
N 760 560 760 570 {}
N 600 560 600 570 {}
N 280 560 280 570 {}
N 120 560 120 570 {}
C {n2s_gnd_named_pin.sym} 120 570 0 0 {name=n2s_p5 lab=AGND sim_pinnumber=1}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=AVDD sim_pinnumber=2}
C {n2s_opin.sym} 990 150 0 1 {name=n2s_p10 lab=VOUT sim_pinnumber=3}
C {n2s_ipin.sym} 360 250 0 0 {name=n2s_p11 lab=enb sim_pinnumber=4}
C {n2s_ipin.sym} 200 390 0 0 {name=n2s_p13 lab=vp sim_pinnumber=5}
C {n2s_ipin.sym} 680 390 0 1 {name=n2s_p12 lab=vn sim_pinnumber=6}
C {n2s_pmos3__t1.sym} 160 80 0 1 {name=M5 body=AVDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_isrc__t2.sym} 420 80 0 0 {name=I1 value="DC 0" format="@name @@p @@n @value" n2s_t1=0}
C {n2s_pmos3__t1.sym} 720 80 0 0 {name=M6 body=AVDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 880 80 0 0 {name=M7 body=AVDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos_bs3__t1.sym} 400 220 0 0 {name=M8 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos_bs3__t1.sym} 240 360 0 0 {name=M9 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos_bs3__t1.sym} 640 360 0 1 {name=M10 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos3__t1.sym} 160 500 0 1 {name=M2 body=AGND model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 240 500 0 0 {name=M3 body=AGND model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 640 500 0 1 {name=M4 body=AGND model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 720 500 0 0 {name=M1 body=AGND model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 910 500 0 0 {name=R1 model=res format="@name @@p @@n @model"}
C {n2s_vdd.sym} 440 70 0 0 {name=n2s_r2 lab=AVDD}
C {n2s_vdd.sym} 760 70 0 0 {name=n2s_r3 lab=AVDD}
C {n2s_vdd.sym} 920 70 0 0 {name=n2s_r4 lab=AVDD}
C {n2s_gnd_named.sym} 280 570 0 0 {name=n2s_r6 lab=AGND}
C {n2s_gnd_named.sym} 600 570 0 0 {name=n2s_r7 lab=AGND}
C {n2s_gnd_named.sym} 760 570 0 0 {name=n2s_r8 lab=AGND}
C {n2s_gnd_named.sym} 920 570 0 0 {name=n2s_r9 lab=AGND}
C {n2s_lab.sym} 440 290 0 0 {name=n2s_n14 lab=net4}
C {n2s_lab.sym} 120 160 0 0 {name=n2s_n15 lab=net1}
C {n2s_lab.sym} 600 480 0 0 {name=n2s_n16 lab=net2}
C {n2s_lab.sym} 230 530 0 1 {name=n2s_n17 lab=net5}
C {n2s_lab.sym} 760 150 0 0 {name=n2s_n18 lab=net6}
C {n2s_note_net.sym} 445 196 0 0 {name=n2s_t19 txt=net3}
