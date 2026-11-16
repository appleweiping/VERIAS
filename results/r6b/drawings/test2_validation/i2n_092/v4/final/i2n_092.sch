v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 210 250 220 250 {}
N 210 200 210 250 {}
N 210 200 440 200 {}
N 440 140 440 200 {}
N 440 200 440 360 {}
N 210 670 220 670 {}
N 210 620 210 670 {}
N 210 620 440 620 {}
N 440 620 440 780 {}
N 440 560 440 620 {}
N 280 910 280 920 {}
N 440 840 440 910 {}
N 280 910 440 910 {}
N 120 840 120 910 {}
N 120 910 280 910 {}
N 340 700 360 700 {}
N 360 700 360 760 {}
N 170 760 360 760 {}
N 170 530 170 760 {}
N 160 530 170 530 {}
N 120 290 220 290 {}
N 120 140 120 290 {}
N 120 290 120 360 {}
N 120 710 220 710 {}
N 120 560 120 710 {}
N 120 710 120 780 {}
N 160 390 350 390 {}
N 350 280 350 390 {}
N 340 280 350 280 {}
N 160 110 400 110 {}
N 390 530 400 530 {}
N 390 530 390 680 {}
N 340 680 390 680 {}
N 40 950 240 950 {}
N 370 390 400 390 {}
N 370 260 370 390 {}
N 340 260 370 260 {}
N 120 430 120 500 {}
N 50 430 120 430 {}
N 120 420 120 430 {}
N 440 430 440 500 {}
N 440 430 510 430 {}
N 440 420 440 430 {}
N 480 810 520 810 {}
N 40 810 80 810 {}
N 440 70 440 80 {}
N 120 70 120 80 {}
N 280 980 280 990 {}
C {n2s_opin.sym} 510 430 0 1 {name=n2s_p7 lab=Vout_n sim_pinnumber=1}
C {n2s_opin.sym} 50 430 0 0 {name=n2s_p8 lab=Vout_p sim_pinnumber=2}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=3}
C {n2s_ipin.sym} 40 950 0 0 {name=n2s_p4 lab=VCMFB sim_pinnumber=4}
C {n2s_ipin.sym} 40 810 0 0 {name=n2s_p5 lab=Vin_n sim_pinnumber=5}
C {n2s_ipin.sym} 520 810 0 1 {name=n2s_p6 lab=Vin_p sim_pinnumber=6}
C {n2s_pmos3__t1.sym} 160 80 0 1 {name=M3 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 400 80 0 0 {name=M4 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_bb_OPAMP_FD.sym} 220 220 0 0 {name=X2 format="@name @@p0 @@p1 @@p2 @@p3 OPAMP_FD"}
C {n2s_pmos_bs3__t1.sym} 160 360 0 1 {name=M2 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos_bs3__t1.sym} 400 360 0 0 {name=M1 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 160 500 0 1 {name=M8 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 400 500 0 0 {name=M9 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_bb_OPAMP_FD.sym} 220 640 0 0 {name=X1 format="@name @@p0 @@p1 @@p2 @@p3 OPAMP_FD"}
C {n2s_nmos_bs3__t1.sym} 80 780 0 0 {name=M6 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 480 780 0 1 {name=M7 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos3__t1.sym} 240 920 0 0 {name=M5 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 440 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd.sym} 280 990 0 0 {name=n2s_r3 lab=0}
C {n2s_lab.sym} 280 910 0 0 {name=n2s_n9 lab=net9}
C {n2s_lab.sym} 120 710 0 0 {name=n2s_n10 lab=net11}
C {n2s_lab.sym} 440 620 0 0 {name=n2s_n11 lab=net13}
C {n2s_lab.sym} 120 290 0 0 {name=n2s_n12 lab=net18}
C {n2s_lab.sym} 440 200 0 0 {name=n2s_n13 lab=net7}
C {n2s_note_net.sym} 266 97 0 0 {name=n2s_t14 txt=net22}
C {n2s_note_net.sym} 251 747 0 0 {name=n2s_t15 txt=net19}
C {n2s_note_net.sym} 241 377 0 0 {name=n2s_t16 txt=net17}
C {n2s_note_net.sym} 395 601 0 0 {name=n2s_t17 txt=net14}
C {n2s_note_net.sym} 364 395 0 0 {name=n2s_t18 txt=net15}
