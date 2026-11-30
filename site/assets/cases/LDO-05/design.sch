v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 980 390 980 400 {lab=COMP}
N 900 880 900 890 {lab=COMP}
N 740 230 750 230 {lab=EAOUT}
N 500 310 500 320 {lab=EAOUT}
N 850 230 860 230 {lab=EAOUT}
N 500 260 500 270 {lab=EAOUT}
N 860 1030 870 1030 {lab=EAOUT}
N 580 880 580 890 {lab=M17GATE}
N 380 880 380 890 {lab=M17GATE}
N 380 260 380 270 {lab=M17GATE}
N 330 230 340 230 {lab=M17GATE}
N 850 920 860 920 {lab=M17GATE}
N 1290 610 1290 620 {lab=OUT}
N 540 430 550 430 {lab=OUT}
N 1290 260 1290 270 {lab=OUT}
N 1290 470 1290 480 {lab=OUT}
N 1250 430 1260 430 {lab=OUT}
N 1080 610 1080 620 {lab=PASSGATE}
N 900 470 900 480 {lab=PASSGATE}
N 900 260 900 270 {lab=PASSGATE}
N 1240 230 1250 230 {lab=PASSGATE}
N 980 460 980 470 {lab=PASSGATE}
N 930 1030 940 1030 {lab=RC}
N 900 950 900 960 {lab=RC}
N 330 920 340 920 {lab=VB1}
N 740 650 750 650 {lab=VB1}
N 850 650 860 650 {lab=VB1}
N 1240 650 1250 650 {lab=VB1}
N 420 650 430 650 {lab=VB1}
N 900 190 900 200 {lab=VDD}
N 1290 190 1290 200 {lab=VDD}
N 210 190 210 200 {lab=VDD}
N 500 190 500 200 {lab=VDD}
N 380 190 380 200 {lab=VDD}
N 700 190 700 200 {lab=VDD}
N 580 950 580 960 {lab=VSS}
N 380 680 380 690 {lab=VSS}
N 1290 540 1290 550 {lab=VSS}
N 1290 810 1290 820 {lab=VSS}
N 700 810 700 820 {lab=VSS}
N 380 950 380 960 {lab=VSS}
N 700 680 700 690 {lab=VSS}
N 900 680 900 690 {lab=VSS}
N 380 810 380 820 {lab=VSS}
N 1080 680 1080 690 {lab=VSS}
N 1290 680 1290 690 {lab=VSS}
N 210 380 210 400 {lab=LEFT}
N 700 260 700 320 {lab=MID1}
N 500 380 500 400 {lab=RIGHT}
N 250 350 460 350 {lab=VB5}
N 670 610 700 610 {lab=TAIL2}
N 670 610 670 740 {lab=TAIL2}
N 670 740 700 740 {lab=TAIL2}
N 700 740 700 750 {lab=TAIL2}
N 700 610 700 620 {lab=TAIL2}
N 700 460 700 610 {lab=TAIL2}
N 700 390 700 400 {lab=BUFFER}
N 740 510 860 510 {lab=BUFFER}
N 740 390 740 510 {lab=BUFFER}
N 700 390 740 390 {lab=BUFFER}
N 700 380 700 390 {lab=BUFFER}
N 1320 430 1330 430 {lab=ESR}
N 1330 430 1330 740 {lab=ESR}
N 1290 740 1330 740 {lab=ESR}
N 1290 740 1290 750 {lab=ESR}
N 900 610 900 620 {lab=DRIVE18}
N 900 540 900 610 {lab=DRIVE18}
N 900 610 970 610 {lab=DRIVE18}
N 970 610 970 650 {lab=DRIVE18}
N 970 650 1040 650 {lab=DRIVE18}
N 260 230 260 270 {lab=MIRROR}
N 250 230 260 230 {lab=MIRROR}
N 210 270 260 270 {lab=MIRROR}
N 260 270 260 290 {lab=MIRROR}
N 260 290 450 290 {lab=MIRROR}
N 450 230 450 290 {lab=MIRROR}
N 450 230 460 230 {lab=MIRROR}
N 210 270 210 320 {lab=MIRROR}
N 210 260 210 270 {lab=MIRROR}
N 650 780 650 920 {lab=VB2}
N 620 920 650 920 {lab=VB2}
N 420 780 650 780 {lab=VB2}
N 650 780 660 780 {lab=VB2}
N 350 610 350 740 {lab=TAIL1}
N 350 740 380 740 {lab=TAIL1}
N 380 740 380 750 {lab=TAIL1}
N 210 610 350 610 {lab=TAIL1}
N 210 470 210 610 {lab=TAIL1}
N 350 610 380 610 {lab=TAIL1}
N 380 610 380 620 {lab=TAIL1}
N 210 460 210 470 {lab=TAIL1}
N 210 470 500 470 {lab=TAIL1}
N 500 460 500 470 {lab=TAIL1}
N 200 190 210 190 {lab=VDD}
N 210 190 380 190 {lab=VDD}
N 380 190 500 190 {lab=VDD}
N 500 190 700 190 {lab=VDD}
N 700 190 750 190 {lab=VDD}
N 750 190 900 190 {lab=VDD}
N 900 190 1290 190 {lab=VDD}
N 1290 190 1300 190 {lab=VDD}
C {n2s_iopin.sym} 140 190 0 0 {name=n2s_p1 lab=VDD}
C {n2s_iopin.sym} 140 220 0 0 {name=n2s_p2 lab=VSS}
C {n2s_nmos3.sym} 660 400 0 0 {name=M11 disp=M11 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 620 890 0 1 {name=M21 disp=M21 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 660 750 0 0 {name=M13 disp=M13 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 170 400 0 0 {name=M5 disp=M5 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 340 890 0 0 {name=M20 disp=M20 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 740 620 0 1 {name=M12 disp=M12 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 660 320 0 0 {name=M10 disp=M10 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 860 620 0 0 {name=M16 disp=M16 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 420 750 0 1 {name=M8 disp=M8 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 1040 620 0 0 {name=M18 disp=M18 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 740 200 0 1 {name=M9 disp=M9 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 860 480 0 0 {name=M15 disp=M15 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 460 320 0 0 {name=M4 disp=M4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 1250 620 0 0 {name=M22 disp=M22 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 250 320 0 1 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 540 400 0 1 {name=M6 disp=M6 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 420 620 0 1 {name=M7 disp=M7 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 860 200 0 0 {name=M14 disp=M14 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 1250 200 0 0 {name=Mp disp=Mp model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 250 200 0 1 {name=M1 disp=M1 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 460 200 0 0 {name=M2 disp=M2 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 340 200 0 0 {name=M19 disp=M19 model=pmos format="@name @pinlist @@s @model"}
C {n2s_res_v.sym} 1280 480 0 0 {name=Rl disp=Rl value=""}
C {n2s_res_h.sym} 1320 420 0 1 {name=Rlsr disp=Rlsr value=""}
C {n2s_cap_v.sym} 970 400 0 0 {name=C1 disp=C1 value=""}
C {n2s_res_h.sym} 870 1020 0 0 {name=R3 disp=R3 value=""}
C {n2s_cap_v.sym} 1280 750 0 0 {name=Cl disp=Cl value=""}
C {n2s_nmos3.sym} 860 890 0 0 {name=M17 disp=M17 model=nmos format="@name @pinlist @@s @model"}
C {n2s_gnd.sym} 580 960 0 0 {name=n2s_g3 lab=VSS}
C {n2s_gnd.sym} 700 820 0 0 {name=n2s_g4 lab=VSS}
C {n2s_gnd.sym} 380 960 0 0 {name=n2s_g5 lab=VSS}
C {n2s_gnd.sym} 700 690 0 0 {name=n2s_g6 lab=VSS}
C {n2s_gnd.sym} 900 690 0 0 {name=n2s_g7 lab=VSS}
C {n2s_gnd.sym} 380 820 0 0 {name=n2s_g8 lab=VSS}
C {n2s_gnd.sym} 1080 690 0 0 {name=n2s_g9 lab=VSS}
C {n2s_gnd.sym} 1290 690 0 0 {name=n2s_g10 lab=VSS}
C {n2s_gnd.sym} 380 690 0 0 {name=n2s_g11 lab=VSS}
C {n2s_gnd.sym} 1290 550 0 0 {name=n2s_g12 lab=VSS}
C {n2s_gnd.sym} 1290 820 0 0 {name=n2s_g13 lab=VSS}
C {n2s_lab_pin.sym} 980 390 0 0 {name=n2s_l14 lab=COMP}
C {n2s_lab_pin.sym} 900 880 0 0 {name=n2s_l15 lab=COMP}
C {n2s_lab_pin.sym} 750 230 0 0 {name=n2s_l16 lab=EAOUT}
C {n2s_lab_pin.sym} 500 310 0 0 {name=n2s_l17 lab=EAOUT}
C {n2s_lab_pin.sym} 850 230 0 1 {name=n2s_l18 lab=EAOUT}
C {n2s_lab_pin.sym} 500 270 0 0 {name=n2s_l19 lab=EAOUT}
C {n2s_lab_pin.sym} 860 1030 0 1 {name=n2s_l20 lab=EAOUT}
C {n2s_lab_pin.sym} 580 880 0 0 {name=n2s_l21 lab=M17GATE}
C {n2s_lab_pin.sym} 380 880 0 0 {name=n2s_l22 lab=M17GATE}
C {n2s_lab_pin.sym} 380 270 0 0 {name=n2s_l23 lab=M17GATE}
C {n2s_lab_pin.sym} 330 230 0 1 {name=n2s_l24 lab=M17GATE}
C {n2s_lab_pin.sym} 850 920 0 1 {name=n2s_l25 lab=M17GATE}
C {n2s_lab_pin.sym} 1290 610 0 0 {name=n2s_l26 lab=OUT}
C {n2s_lab_pin.sym} 550 430 0 0 {name=n2s_l27 lab=OUT}
C {n2s_lab_pin.sym} 1290 270 0 0 {name=n2s_l28 lab=OUT}
C {n2s_lab_pin.sym} 1290 470 0 0 {name=n2s_l29 lab=OUT}
C {n2s_lab_pin.sym} 1250 430 0 1 {name=n2s_l30 lab=OUT}
C {n2s_lab_pin.sym} 1080 610 0 0 {name=n2s_l31 lab=PASSGATE}
C {n2s_lab_pin.sym} 900 470 0 0 {name=n2s_l32 lab=PASSGATE}
C {n2s_lab_pin.sym} 900 270 0 0 {name=n2s_l33 lab=PASSGATE}
C {n2s_lab_pin.sym} 1240 230 0 1 {name=n2s_l34 lab=PASSGATE}
C {n2s_lab_pin.sym} 980 470 0 0 {name=n2s_l35 lab=PASSGATE}
C {n2s_lab_pin.sym} 940 1030 0 0 {name=n2s_l36 lab=RC}
C {n2s_lab_pin.sym} 900 960 0 0 {name=n2s_l37 lab=RC}
C {n2s_lab_pin.sym} 330 920 0 1 {name=n2s_l38 lab=VB1}
C {n2s_lab_pin.sym} 750 650 0 0 {name=n2s_l39 lab=VB1}
C {n2s_lab_pin.sym} 850 650 0 1 {name=n2s_l40 lab=VB1}
C {n2s_lab_pin.sym} 1240 650 0 1 {name=n2s_l41 lab=VB1}
C {n2s_lab_pin.sym} 430 650 0 0 {name=n2s_l42 lab=VB1}
C {n2s_vdd.sym} 750 190 0 0 {name=n2s_v43 lab=VDD}
