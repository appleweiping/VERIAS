v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 890 210 910 210 {}
N 790 230 890 230 {}
N 890 210 890 230 {}
N 890 150 890 210 {}
N 790 110 810 110 {}
N 810 110 810 150 {}
N 810 150 850 150 {}
N 850 150 890 150 {}
N 850 140 850 150 {}
N 890 150 960 150 {}
N 220 210 240 210 {}
N 240 230 330 230 {}
N 240 210 240 230 {}
N 240 150 240 210 {}
N 310 110 330 110 {}
N 310 110 310 150 {}
N 270 150 310 150 {}
N 240 150 270 150 {}
N 270 140 270 150 {}
N 160 150 240 150 {}
N 660 150 720 150 {}
N 660 140 660 150 {}
N 660 150 660 300 {}
N 720 110 720 150 {}
N 720 110 730 110 {}
N 720 150 720 230 {}
N 720 230 730 230 {}
N 400 150 460 150 {}
N 400 150 400 230 {}
N 390 230 400 230 {}
N 400 110 400 150 {}
N 390 110 400 110 {}
N 460 140 460 150 {}
N 460 150 460 300 {}
N 660 460 660 480 {}
N 560 480 660 480 {}
N 560 480 560 490 {}
N 460 460 460 490 {}
N 460 490 560 490 {}
N 560 490 560 500 {}
N 310 530 520 530 {}
N 360 460 360 470 {}
N 360 470 430 470 {}
N 430 390 430 470 {}
N 430 390 460 390 {}
N 460 390 460 400 {}
N 460 360 460 390 {}
N 760 460 760 470 {}
N 690 470 760 470 {}
N 690 390 690 470 {}
N 660 390 690 390 {}
N 660 360 660 390 {}
N 660 390 660 400 {}
N 760 330 820 330 {}
N 700 330 760 330 {}
N 760 330 760 400 {}
N 360 330 420 330 {}
N 300 330 360 330 {}
N 360 330 360 400 {}
N 880 330 1060 330 {}
N 60 330 240 330 {}
N 320 170 360 170 {}
N 360 130 360 170 {}
N 120 180 120 200 {}
N 1000 180 1000 200 {}
N 360 250 360 260 {}
N 320 260 360 260 {}
N 560 560 560 570 {}
N 1000 260 1000 270 {}
N 120 260 120 270 {}
N 1000 70 1000 120 {}
N 850 70 850 80 {}
N 660 70 660 80 {}
N 460 70 460 80 {}
N 270 70 270 80 {}
N 120 70 120 120 {}
N 760 130 760 140 {}
N 760 250 760 260 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 270 0 0 {name=n2s_p7 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 60 330 0 0 {name=n2s_p11 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 1060 330 0 1 {name=n2s_p12 lab=VIN2 sim_pinnumber=4}
C {n2s_opin.sym} 220 210 0 0 {name=n2s_p13 lab=VOUT1 sim_pinnumber=5}
C {n2s_opin.sym} 910 210 0 1 {name=n2s_p14 lab=VOUT2 sim_pinnumber=6}
C {n2s_ipin.sym} 310 530 0 0 {name=n2s_p10 lab=VB1 sim_pinnumber=7}
C {n2s_ipin.sym} 320 260 0 0 {name=n2s_p15 lab=VCLK1 sim_pinnumber=8}
C {n2s_ipin.sym} 320 170 0 0 {name=n2s_p16 lab=VCLK2 sim_pinnumber=9}
C {n2s_nmos3__t1.sym} 160 120 0 1 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_v__t1.sym} 260 80 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_sw_p3_h__t1.sym} 390 90 0 1 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_ind_v__t1.sym} 450 80 0 0 {name=L0 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 670 80 0 1 {name=L3 model=inductor format="@name @@p @@n @model"}
C {n2s_sw_p3_h__t1.sym} 730 90 0 0 {name=M5 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_v__t1.sym} 860 80 0 1 {name=C2 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 960 120 0 0 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 110 200 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_sw_n3_h__t1.sym} 390 210 0 1 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_sw_n3_h__t1.sym} 730 210 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 1010 200 0 1 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_ind_h__t1.sym} 240 320 0 0 {name=L1 model=inductor format="@name @@p @@n @model"}
C {n2s_nmos_bs3__t1.sym} 420 300 0 0 {name=M0 model=nmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 700 300 0 1 {name=M7 model=nmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_ind_h__t1.sym} 880 320 0 1 {name=L4 model=inductor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 350 400 0 0 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 450 400 0 0 {name=L2 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 670 400 0 1 {name=L5 model=inductor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 770 400 0 1 {name=C3 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 520 500 0 0 {name=M8 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 270 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 460 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 660 70 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 850 70 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 1000 70 0 0 {name=n2s_r6 lab=VDD}
C {n2s_gnd_named.sym} 1000 270 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 560 570 0 0 {name=n2s_r9 lab=VSS}
C {n2s_lab_below.sym} 760 260 0 0 {name=n2s_n17 lab=VCLK1}
C {n2s_lab_below.sym} 760 140 0 0 {name=n2s_n18 lab=VCLK2}
C {n2s_lab.sym} 400 150 0 0 {name=n2s_n19 lab=net12}
C {n2s_lab_below.sym} 660 150 0 0 {name=n2s_n20 lab=net24}
C {n2s_lab.sym} 660 390 0 0 {name=n2s_n21 lab=net38}
C {n2s_lab.sym} 460 390 0 0 {name=n2s_n22 lab=net39}
C {n2s_lab.sym} 360 330 0 0 {name=n2s_n23 lab=net10}
C {n2s_lab.sym} 560 490 0 1 {name=n2s_n24 lab=net19}
C {n2s_lab.sym} 760 330 0 0 {name=n2s_n25 lab=net27}
C {n2s_note_net.sym} 1005 186 0 0 {name=n2s_t26 txt=net36}
C {n2s_note_net.sym} 125 186 0 0 {name=n2s_t27 txt=net37}
