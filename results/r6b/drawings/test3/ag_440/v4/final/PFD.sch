v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 40 1130 80 1130 {}
N 40 1030 40 1130 {}
N 40 630 40 1030 {}
N 40 630 80 630 {}
N 40 1030 560 1030 {}
N 560 1030 560 1110 {}
N 560 1110 580 1110 {}
N 520 1110 560 1110 {}
N 200 930 240 930 {}
N 200 930 200 1110 {}
N 200 1110 440 1110 {}
N 160 1110 200 1110 {}
N 380 1130 440 1130 {}
N 380 930 380 1130 {}
N 380 770 380 930 {}
N 360 770 380 770 {}
N 320 930 380 930 {}
N 230 950 240 950 {}
N 230 770 230 950 {}
N 230 770 280 770 {}
N 60 610 80 610 {}
N 60 210 60 610 {}
N 60 130 60 210 {}
N 60 130 80 130 {}
N 60 210 560 210 {}
N 560 110 560 210 {}
N 560 110 580 110 {}
N 520 110 560 110 {}
N 380 610 450 610 {}
N 360 790 450 790 {}
N 450 610 450 790 {}
N 450 470 450 610 {}
N 360 470 450 470 {}
N 160 610 200 610 {}
N 230 310 240 310 {}
N 230 310 230 450 {}
N 230 450 280 450 {}
N 360 450 380 450 {}
N 380 290 380 450 {}
N 380 130 380 290 {}
N 380 130 440 130 {}
N 320 290 380 290 {}
N 200 290 240 290 {}
N 200 110 200 290 {}
N 200 110 440 110 {}
N 160 110 200 110 {}
N 20 1110 80 1110 {}
N 20 110 80 110 {}
N 480 1160 480 1170 {}
N 480 1070 480 1080 {}
N 120 1160 120 1170 {}
N 120 1070 120 1080 {}
N 280 980 280 990 {}
N 280 890 280 900 {}
N 320 820 320 830 {}
N 320 730 320 740 {}
N 240 640 240 650 {}
N 240 570 240 580 {}
N 120 660 120 670 {}
N 120 570 120 580 {}
N 320 500 320 510 {}
N 320 410 320 420 {}
N 280 340 280 350 {}
N 280 250 280 260 {}
N 480 160 480 170 {}
N 480 70 480 80 {}
N 120 160 120 170 {}
N 120 70 120 80 {}
C {n2s_ipin.sym} 20 110 0 0 {name=n2s_p21 lab=A sim_pinnumber=1}
C {n2s_ipin.sym} 20 1110 0 0 {name=n2s_p22 lab=B sim_pinnumber=2}
C {n2s_opin.sym} 580 110 0 1 {name=n2s_p23 lab=QA sim_pinnumber=3}
C {n2s_opin.sym} 580 1110 0 1 {name=n2s_p24 lab=QB sim_pinnumber=4}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=5}
C {n2s_gnd_named_pin.sym} 120 170 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=6}
C {NOR.sym} 80 80 0 0 {name=XI2}
C {NOR.sym} 440 80 0 0 {name=XI3}
C {NOR.sym} 240 260 0 0 {name=XI4}
C {NOR.sym} 360 420 0 1 {name=XI5}
C {NAND.sym} 80 580 0 0 {name=XI0}
C {INVERTER.sym} 200 580 0 0 {name=XI1}
C {NOR.sym} 360 740 0 1 {name=XI7}
C {NOR.sym} 240 900 0 0 {name=XI6}
C {NOR.sym} 80 1080 0 0 {name=XI8}
C {NOR.sym} 440 1080 0 0 {name=XI9}
C {n2s_vdd.sym} 480 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_gnd_named.sym} 480 170 0 0 {name=n2s_r4 lab=VSS}
C {n2s_vdd.sym} 280 250 0 0 {name=n2s_r5 lab=VDD}
C {n2s_gnd_named.sym} 280 350 0 0 {name=n2s_r6 lab=VSS}
C {n2s_vdd.sym} 320 410 0 0 {name=n2s_r7 lab=VDD}
C {n2s_gnd_named.sym} 320 510 0 0 {name=n2s_r8 lab=VSS}
C {n2s_vdd.sym} 120 570 0 0 {name=n2s_r9 lab=VDD}
C {n2s_gnd_named.sym} 120 670 0 0 {name=n2s_r10 lab=VSS}
C {n2s_vdd.sym} 240 570 0 0 {name=n2s_r11 lab=VDD}
C {n2s_gnd_named.sym} 240 650 0 0 {name=n2s_r12 lab=VSS}
C {n2s_vdd.sym} 320 730 0 0 {name=n2s_r13 lab=VDD}
C {n2s_gnd_named.sym} 320 830 0 0 {name=n2s_r14 lab=VSS}
C {n2s_vdd.sym} 280 890 0 0 {name=n2s_r15 lab=VDD}
C {n2s_gnd_named.sym} 280 990 0 0 {name=n2s_r16 lab=VSS}
C {n2s_vdd.sym} 120 1070 0 0 {name=n2s_r17 lab=VDD}
C {n2s_gnd_named.sym} 120 1170 0 0 {name=n2s_r18 lab=VSS}
C {n2s_vdd.sym} 480 1070 0 0 {name=n2s_r19 lab=VDD}
C {n2s_gnd_named.sym} 480 1170 0 0 {name=n2s_r20 lab=VSS}
C {n2s_note_net.sym} 336 917 0 0 {name=n2s_t25 txt=net63}
C {n2s_note_net.sym} 336 277 0 0 {name=n2s_t26 txt=net48}
C {n2s_note_net.sym} 391 457 0 0 {name=n2s_t27 txt=net50}
C {n2s_note_net.sym} 286 97 0 0 {name=n2s_t28 txt=net47}
C {n2s_note_net.sym} 286 1097 0 0 {name=n2s_t29 txt=net61}
C {n2s_note_net.sym} 241 757 0 0 {name=n2s_t30 txt=net62}
C {n2s_note_net.sym} 241 437 0 0 {name=n2s_t31 txt=net55}
C {n2s_note_net.sym} 166 597 0 0 {name=n2s_t32 txt=net65}
