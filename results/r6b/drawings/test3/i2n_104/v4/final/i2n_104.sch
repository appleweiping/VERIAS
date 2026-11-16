v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 850 110 880 110 {}
N 160 110 850 110 {}
N 840 90 850 90 {}
N 850 90 850 110 {}
N 160 560 810 560 {}
N 810 560 810 680 {}
N 740 680 810 680 {}
N 120 670 620 670 {}
N 120 590 120 670 {}
N 120 670 120 780 {}
N 680 310 680 320 {}
N 450 310 680 310 {}
N 450 260 450 310 {}
N 450 260 460 260 {}
N 680 320 680 330 {}
N 920 320 920 330 {}
N 920 140 920 320 {}
N 680 320 920 320 {}
N 580 230 650 230 {}
N 650 170 650 230 {}
N 320 170 650 170 {}
N 320 170 320 360 {}
N 160 360 320 360 {}
N 120 140 120 310 {}
N 120 310 360 310 {}
N 360 220 360 310 {}
N 360 220 460 220 {}
N 360 310 360 330 {}
N 120 310 120 330 {}
N 920 760 920 780 {}
N 920 590 920 760 {}
N 610 760 920 760 {}
N 610 710 610 760 {}
N 610 710 620 710 {}
N 730 360 880 360 {}
N 730 250 730 360 {}
N 580 250 730 250 {}
N 360 420 520 420 {}
N 360 390 360 420 {}
N 520 420 680 420 {}
N 680 390 680 420 {}
N 520 420 520 430 {}
N 520 490 520 780 {}
N 740 700 870 700 {}
N 870 560 870 700 {}
N 870 560 880 560 {}
N 920 390 920 400 {}
N 920 400 920 430 {}
N 920 400 1000 400 {}
N 120 400 120 430 {}
N 40 400 120 400 {}
N 120 390 120 400 {}
N 920 490 920 530 {}
N 120 490 120 530 {}
N 400 360 440 360 {}
N 600 360 640 360 {}
N 40 810 80 810 {}
N 40 460 80 460 {}
N 440 460 480 460 {}
N 440 810 480 810 {}
N 920 70 920 80 {}
N 120 70 120 80 {}
N 960 810 970 810 {}
N 960 460 970 460 {}
N 920 840 920 850 {}
N 520 840 520 850 {}
N 120 840 120 850 {}
C {n2s_opin.sym} 1000 400 0 1 {name=n2s_p12 lab=VOUT_p sim_pinnumber=1}
C {n2s_ipin.sym} 40 460 0 0 {name=n2s_p13 lab=V4 sim_pinnumber=2}
C {n2s_opin.sym} 40 400 0 0 {name=n2s_p11 lab=VOUT_m sim_pinnumber=3}
C {n2s_ipin.sym} 40 810 0 0 {name=n2s_p15 lab=VCMFB sim_pinnumber=4}
C {n2s_ipin.sym} 440 810 0 0 {name=n2s_p6 lab=V1 sim_pinnumber=5}
C {n2s_ipin.sym} 440 460 0 0 {name=n2s_p7 lab=V2 sim_pinnumber=6}
C {n2s_ipin.sym} 440 360 0 1 {name=n2s_p10 lab=VIN_p sim_pinnumber=7}
C {n2s_ipin.sym} 600 360 0 0 {name=n2s_p9 lab=VIN_n sim_pinnumber=8}
C {n2s_ipin.sym} 840 90 0 0 {name=n2s_p8 lab=V3 sim_pinnumber=9}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=10}
C {n2s_pmos3__t1.sym} 160 80 0 1 {name=M14 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 880 80 0 0 {name=M13 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_bb_OPAMP_FD.sym} 460 190 0 0 {name=X2 format="@name @@p0 @@p1 @@p2 @@p3 OPAMP_FD"}
C {n2s_pmos_bs3__t1.sym} 160 330 0 1 {name=M12 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 400 330 0 1 {name=M9 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 640 330 0 0 {name=M10 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos_bs3__t1.sym} 880 330 0 0 {name=M11 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 80 430 0 0 {name=M2 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 480 430 0 0 {name=M8 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 960 430 0 1 {name=M1 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 160 530 0 1 {name=M6 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 880 530 0 0 {name=M5 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_bb_OPAMP_FD.sym} 620 640 0 0 {name=X1 format="@name @@p0 @@p1 @@p2 @@p3 OPAMP_FD"}
C {n2s_nmos3__t1.sym} 80 780 0 0 {name=M3 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 480 780 0 0 {name=M7 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 960 780 0 1 {name=M4 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 920 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd.sym} 120 850 0 0 {name=n2s_r3 lab=0}
C {n2s_gnd.sym} 520 850 0 0 {name=n2s_r4 lab=0}
C {n2s_gnd.sym} 920 850 0 0 {name=n2s_r5 lab=0}
C {n2s_lab.sym} 970 460 0 0 {name=n2s_n14 lab=V4}
C {n2s_lab.sym} 970 810 0 0 {name=n2s_n16 lab=VCMFB}
C {n2s_lab.sym} 680 320 0 0 {name=n2s_n17 lab=net16}
C {n2s_lab.sym} 120 310 0 0 {name=n2s_n18 lab=net4}
C {n2s_lab.sym} 520 420 0 0 {name=n2s_n19 lab=net5}
C {n2s_lab.sym} 920 760 0 0 {name=n2s_n20 lab=net11}
C {n2s_lab.sym} 120 670 0 0 {name=n2s_n21 lab=net8}
C {n2s_note_net.sym} 471 547 0 0 {name=n2s_t22 txt=net12}
C {n2s_note_net.sym} 471 157 0 0 {name=n2s_t23 txt=net14}
C {n2s_note_net.sym} 525 631 0 0 {name=n2s_t24 txt=net3}
C {n2s_note_net.sym} 641 255 0 0 {name=n2s_t25 txt=net15}
C {n2s_note_net.sym} 791 705 0 0 {name=n2s_t26 txt=net13}
C {n2s_note_net.sym} 125 506 0 0 {name=n2s_t27 txt=net1}
C {n2s_note_net.sym} 925 506 0 0 {name=n2s_t28 txt=net10}
