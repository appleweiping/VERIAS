v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 760 570 800 570 {}
N 800 300 800 570 {}
N 600 300 800 300 {}
N 600 280 600 300 {}
N 760 560 760 570 {}
N 370 710 380 710 {}
N 370 710 370 760 {}
N 370 760 760 760 {}
N 760 570 760 760 {}
N 760 760 760 780 {}
N 120 560 120 570 {}
N 120 570 120 670 {}
N 80 570 120 570 {}
N 80 300 80 570 {}
N 80 300 280 300 {}
N 280 280 280 300 {}
N 120 670 380 670 {}
N 120 670 120 780 {}
N 690 340 760 340 {}
N 690 340 690 480 {}
N 370 480 690 480 {}
N 370 430 370 480 {}
N 370 430 380 430 {}
N 760 340 760 360 {}
N 760 140 760 340 {}
N 690 810 720 810 {}
N 680 790 690 790 {}
N 690 790 690 810 {}
N 160 810 690 810 {}
N 120 140 120 320 {}
N 120 320 360 320 {}
N 360 320 360 390 {}
N 360 390 380 390 {}
N 120 320 120 360 {}
N 500 680 570 680 {}
N 570 530 570 680 {}
N 160 530 570 530 {}
N 440 140 440 150 {}
N 600 150 600 220 {}
N 440 150 600 150 {}
N 280 150 440 150 {}
N 280 150 280 220 {}
N 500 700 710 700 {}
N 710 530 710 700 {}
N 710 530 720 530 {}
N 160 390 170 390 {}
N 170 340 170 390 {}
N 170 340 560 340 {}
N 560 340 560 400 {}
N 500 400 560 400 {}
N 500 420 570 420 {}
N 570 390 570 420 {}
N 570 390 720 390 {}
N 760 420 760 430 {}
N 760 430 760 500 {}
N 760 430 840 430 {}
N 120 430 120 500 {}
N 40 430 120 430 {}
N 120 420 120 430 {}
N 200 250 240 250 {}
N 640 250 680 250 {}
N 40 110 80 110 {}
N 360 110 400 110 {}
N 760 70 760 80 {}
N 440 70 440 80 {}
N 120 70 120 80 {}
N 800 110 810 110 {}
N 760 840 760 850 {}
N 120 840 120 850 {}
C {n2s_opin.sym} 840 430 0 1 {name=n2s_p11 lab=VOUT_p sim_pinnumber=1}
C {n2s_opin.sym} 40 430 0 0 {name=n2s_p10 lab=VOUT_n sim_pinnumber=2}
C {n2s_ipin.sym} 40 110 0 0 {name=n2s_p12 lab=V2 sim_pinnumber=3}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=4}
C {n2s_ipin.sym} 200 250 0 0 {name=n2s_p9 lab=VIN_p sim_pinnumber=5}
C {n2s_ipin.sym} 680 250 0 1 {name=n2s_p8 lab=VIN_n sim_pinnumber=6}
C {n2s_ipin.sym} 360 110 0 0 {name=n2s_p6 lab=V1 sim_pinnumber=7}
C {n2s_ipin.sym} 680 790 0 0 {name=n2s_p7 lab=VCMFB sim_pinnumber=8}
C {n2s_pmos3__t1.sym} 80 80 0 0 {name=M4 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 400 80 0 0 {name=M7 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 800 80 0 1 {name=M3 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos_bs3__t1.sym} 240 220 0 0 {name=M5 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos_bs3__t1.sym} 640 220 0 1 {name=M6 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos_bs3__t1.sym} 160 360 0 1 {name=M2 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_bb_OPAMP_FD.sym} 380 360 0 0 {name=X2 format="@name @@p0 @@p1 @@p2 @@p3 OPAMP_FD"}
C {n2s_pmos_bs3__t1.sym} 720 360 0 0 {name=M1 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 160 500 0 1 {name=M11 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 720 500 0 0 {name=M10 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_bb_OPAMP_FD.sym} 380 640 0 0 {name=X1 format="@name @@p0 @@p1 @@p2 @@p3 OPAMP_FD"}
C {n2s_nmos3__t1.sym} 160 780 0 1 {name=M9 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 720 780 0 0 {name=M8 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 440 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 760 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_gnd.sym} 120 850 0 0 {name=n2s_r4 lab=0}
C {n2s_gnd.sym} 760 850 0 0 {name=n2s_r5 lab=0}
C {n2s_lab.sym} 810 110 0 0 {name=n2s_n13 lab=V2}
C {n2s_lab.sym} 120 570 0 1 {name=n2s_n14 lab=net1}
C {n2s_lab.sym} 760 570 0 0 {name=n2s_n15 lab=net2}
C {n2s_lab.sym} 440 150 0 0 {name=n2s_n16 lab=net5}
C {n2s_lab.sym} 120 320 0 0 {name=n2s_n17 lab=net3}
C {n2s_lab.sym} 760 340 0 0 {name=n2s_n18 lab=net4}
C {n2s_note_net.sym} 354 517 0 0 {name=n2s_t19 txt=net8}
C {n2s_note_net.sym} 452 327 0 0 {name=n2s_t20 txt=net6}
C {n2s_note_net.sym} 594 687 0 0 {name=n2s_t21 txt=net9}
C {n2s_note_net.sym} 634 377 0 0 {name=n2s_t22 txt=net7}
