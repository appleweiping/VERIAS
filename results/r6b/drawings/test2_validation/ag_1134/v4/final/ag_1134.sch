v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1040 220 1040 240 {}
N 820 270 840 270 {}
N 420 410 480 410 {}
N 480 350 480 410 {}
N 480 350 840 350 {}
N 840 270 840 350 {}
N 840 220 840 270 {}
N 1040 220 1100 220 {}
N 940 220 1040 220 {}
N 840 220 940 220 {}
N 940 220 940 240 {}
N 940 140 940 220 {}
N 720 200 720 240 {}
N 860 270 900 270 {}
N 860 200 860 270 {}
N 780 200 860 200 {}
N 720 200 780 200 {}
N 670 200 720 200 {}
N 170 410 180 410 {}
N 170 170 170 410 {}
N 170 170 780 170 {}
N 780 200 780 240 {}
N 780 170 780 200 {}
N 780 140 780 170 {}
N 500 410 740 410 {}
N 500 220 500 410 {}
N 450 220 450 240 {}
N 260 270 280 270 {}
N 280 220 280 270 {}
N 500 220 520 220 {}
N 450 220 500 220 {}
N 380 220 450 220 {}
N 280 220 380 220 {}
N 380 220 380 240 {}
N 380 140 380 220 {}
N 980 410 990 410 {}
N 990 410 990 490 {}
N 300 490 990 490 {}
N 300 270 300 490 {}
N 300 270 340 270 {}
N 300 200 300 270 {}
N 220 200 300 200 {}
N 220 200 220 240 {}
N 220 140 220 200 {}
N 120 140 120 240 {}
N 120 140 220 140 {}
N 70 140 120 140 {}
N 580 460 580 520 {}
N 780 440 780 460 {}
N 380 440 380 460 {}
N 940 440 940 460 {}
N 780 460 940 460 {}
N 580 460 780 460 {}
N 380 460 580 460 {}
N 220 460 380 460 {}
N 220 440 220 460 {}
N 140 550 540 550 {}
N 940 300 940 380 {}
N 780 300 780 380 {}
N 380 300 380 380 {}
N 220 300 220 380 {}
N 580 580 580 590 {}
N 1040 300 1040 310 {}
N 720 300 720 310 {}
N 450 300 450 310 {}
N 120 300 120 310 {}
N 940 70 940 80 {}
N 780 70 780 80 {}
N 380 70 380 80 {}
N 220 70 220 80 {}
C {n2s_vdd_pin.sym} 220 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 310 0 0 {name=n2s_p5 lab=VSS sim_pinnumber=2}
C {n2s_opin.sym} 670 200 0 0 {name=n2s_p11 lab=VOUT1 sim_pinnumber=3}
C {n2s_opin.sym} 1100 220 0 1 {name=n2s_p12 lab=VOUT2 sim_pinnumber=4}
C {n2s_opin.sym} 70 140 0 0 {name=n2s_p13 lab=VOUT3 sim_pinnumber=5}
C {n2s_opin.sym} 520 220 0 1 {name=n2s_p14 lab=VOUT4 sim_pinnumber=6}
C {n2s_ipin.sym} 140 550 0 0 {name=n2s_p10 lab=VB1 sim_pinnumber=7}
C {n2s_ind_v_fv__t1.sym} 210 80 0 0 {name=L0 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 370 80 0 0 {name=L1 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v_fv__t1.sym} 790 80 0 1 {name=L2 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 950 80 0 1 {name=L3 model=inductor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 110 240 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 260 240 0 1 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 340 240 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_v__t1.sym} 440 240 0 0 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 730 240 0 1 {name=C2 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 820 240 0 1 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 900 240 0 0 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_v__t1.sym} 1050 240 0 1 {name=C3 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 180 380 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 420 380 0 1 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 740 380 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 980 380 0 1 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 540 520 0 0 {name=M8 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 380 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 780 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 940 70 0 0 {name=n2s_r4 lab=VDD}
C {n2s_gnd_named.sym} 450 310 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 720 310 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 1040 310 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 580 590 0 0 {name=n2s_r9 lab=VSS}
C {n2s_lab.sym} 660 460 0 0 {name=n2s_n15 lab=net36}
C {n2s_note_net.sym} 225 336 0 0 {name=n2s_t16 txt=net47}
C {n2s_note_net.sym} 385 336 0 0 {name=n2s_t17 txt=net48}
C {n2s_note_net.sym} 945 336 0 0 {name=n2s_t18 txt=net49}
C {n2s_note_net.sym} 785 316 0 0 {name=n2s_t19 txt=net50}
