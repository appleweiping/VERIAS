v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 920 100 920 110 {lab=VDD}
N 180 100 180 110 {lab=VDD}
N 790 100 790 110 {lab=VDD}
N 460 100 460 110 {lab=VDD}
N 180 290 180 300 {lab=VSS}
N 920 420 920 430 {lab=VSS}
N 1120 670 1120 680 {lab=VSS}
N 550 420 550 430 {lab=VSS}
N 790 420 790 430 {lab=VSS}
N 1200 670 1200 680 {lab=VSS}
N 320 420 320 430 {lab=VSS}
N 1020 570 1020 580 {lab=VSS}
N 180 220 180 230 {lab=net72}
N 180 170 180 180 {lab=net72}
N 220 140 230 140 {lab=net72}
N 740 140 750 140 {lab=net72}
N 410 140 420 140 {lab=net72}
N 870 140 880 140 {lab=net72}
N 1200 600 1200 610 {lab=ref1}
N 1200 570 1200 600 {lab=ref1}
N 1200 600 1220 600 {lab=ref1}
N 1200 500 1200 510 {lab=ref2}
N 1200 420 1200 500 {lab=ref2}
N 1200 500 1220 500 {lab=ref2}
N 790 290 790 300 {lab=net86}
N 760 300 790 300 {lab=net86}
N 760 290 760 300 {lab=net86}
N 700 290 760 290 {lab=net86}
N 1070 640 1080 640 {lab=net88}
N 1070 600 1070 640 {lab=net88}
N 1070 600 1120 600 {lab=net88}
N 1120 570 1120 600 {lab=net88}
N 1120 600 1120 610 {lab=net88}
N 790 350 790 360 {lab=net77}
N 790 220 790 230 {lab=net77}
N 790 310 790 350 {lab=net77}
N 790 310 820 310 {lab=net77}
N 820 220 820 310 {lab=net77}
N 790 220 820 220 {lab=net77}
N 790 350 820 350 {lab=net77}
N 820 350 820 390 {lab=net77}
N 820 390 880 390 {lab=net77}
N 790 170 790 220 {lab=net77}
N 550 300 630 300 {lab=net69}
N 630 290 630 300 {lab=net69}
N 630 290 640 290 {lab=net69}
N 630 300 630 390 {lab=net69}
N 630 390 750 390 {lab=net69}
N 550 290 550 300 {lab=net69}
N 550 300 550 360 {lab=net69}
N 320 290 320 350 {lab=net74}
N 320 350 320 360 {lab=net74}
N 320 350 370 350 {lab=net74}
N 370 350 370 390 {lab=net74}
N 360 390 370 390 {lab=net74}
N 370 390 510 390 {lab=net74}
N 460 170 460 210 {lab=net71}
N 550 220 550 230 {lab=net71}
N 460 220 550 220 {lab=net71}
N 460 210 460 220 {lab=net71}
N 320 210 320 230 {lab=net71}
N 320 210 460 210 {lab=net71}
N 920 170 920 350 {lab=net84}
N 1020 350 1020 360 {lab=net84}
N 1120 350 1120 360 {lab=net84}
N 920 350 920 360 {lab=net84}
N 1200 350 1200 360 {lab=net84}
N 1120 350 1200 350 {lab=net84}
N 920 350 1020 350 {lab=net84}
N 1020 350 1120 350 {lab=net84}
N 1020 500 1020 510 {lab=net70}
N 970 540 980 540 {lab=net70}
N 970 500 970 540 {lab=net70}
N 970 500 1020 500 {lab=net70}
N 1020 420 1020 480 {lab=net70}
N 1020 480 1020 500 {lab=net70}
N 600 480 1020 480 {lab=net70}
N 600 260 600 480 {lab=net70}
N 590 260 600 260 {lab=net70}
N 270 260 280 260 {lab=net75}
N 270 260 270 490 {lab=net75}
N 270 490 1120 490 {lab=net75}
N 1120 490 1120 510 {lab=net75}
N 1120 420 1120 490 {lab=net75}
N 170 100 180 100 {lab=VDD}
N 180 100 460 100 {lab=VDD}
N 460 100 550 100 {lab=VDD}
N 550 100 790 100 {lab=VDD}
N 790 100 920 100 {lab=VDD}
N 920 100 930 100 {lab=VDD}
N 1110 680 1120 680 {lab=VSS}
N 1120 680 1160 680 {lab=VSS}
N 1160 680 1200 680 {lab=VSS}
N 1200 680 1210 680 {lab=VSS}
C {n2s_iopin.sym} 1220 600 0 1 {name=n2s_p1 lab=ref1}
C {n2s_iopin.sym} 1220 500 0 1 {name=n2s_p2 lab=ref2}
C {n2s_iopin.sym} 130 100 0 0 {name=n2s_p3 lab=VDD}
C {n2s_iopin.sym} 130 130 0 0 {name=n2s_p4 lab=VSS}
C {n2s_isrc.sym} 160 230 0 0 {name=Iptat disp=Iptat value=""}
C {n2s_pmos3.sym} 280 230 0 0 {name=M2 disp=M2 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 220 110 0 1 {name=Mp4 disp=Mp4 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 750 110 0 0 {name=Mp3 disp=Mp3 model=pmos format="@name @pinlist @@s @model"}
C {n2s_res_v.sym} 1190 510 0 0 {name=R22 disp=R22 value=""}
C {n2s_pmos3.sym} 420 110 0 0 {name=Mp6 disp=Mp6 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 510 360 0 0 {name=Mn2 disp=Mn2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 750 360 0 0 {name=M7 disp=M7 model=nmos format="@name @pinlist @@s @model"}
C {n2s_res_v.sym} 1190 670 2 1 {name=R11 disp=R11 value=""}
C {n2s_nmos3.sym} 360 360 0 1 {name=Mn1 disp=Mn1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_res_v.sym} 1190 360 0 0 {name=R3_1 disp=R3_1 value=""}
C {n2s_res_v.sym} 1010 360 0 0 {name=R1 disp=R1 value=""}
C {n2s_npn.sym} 980 510 0 0 {name=Q1 disp=Q1 model=npn}
C {n2s_res_v.sym} 780 290 2 1 {name=Rz disp=Rz value=""}
C {n2s_pmos3.sym} 880 110 0 0 {name=Mp5 disp=Mp5 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pnp.sym} 880 360 0 0 {name=Q3 disp=Q3 model=pnp}
C {n2s_npn.sym} 1080 610 0 0 {name=Q2 disp=Q2 model=npn}
C {n2s_res_v.sym} 1110 420 2 1 {name=R2 disp=R2 value=""}
C {n2s_cap_h.sym} 640 280 0 0 {name=Cc disp=Cc value=""}
C {n2s_res_v.sym} 1110 510 0 0 {name=R3_2 disp=R3_2 value=""}
C {n2s_pmos3.sym} 590 230 0 1 {name=Mp2 disp=Mp2 model=pmos format="@name @pinlist @@s @model"}
C {n2s_gnd.sym} 180 300 0 0 {name=n2s_g5 lab=VSS}
C {n2s_gnd.sym} 550 430 0 0 {name=n2s_g6 lab=VSS}
C {n2s_gnd.sym} 790 430 0 0 {name=n2s_g7 lab=VSS}
C {n2s_gnd.sym} 320 430 0 0 {name=n2s_g8 lab=VSS}
C {n2s_gnd.sym} 1020 580 0 0 {name=n2s_g9 lab=VSS}
C {n2s_gnd.sym} 920 430 0 0 {name=n2s_g10 lab=VSS}
C {n2s_lab_pin.sym} 180 220 0 0 {name=n2s_l11 lab=net72}
C {n2s_lab_pin.sym} 180 180 0 0 {name=n2s_l12 lab=net72}
C {n2s_lab_pin.sym} 230 140 0 0 {name=n2s_l13 lab=net72}
C {n2s_lab_pin.sym} 740 140 0 1 {name=n2s_l14 lab=net72}
C {n2s_lab_pin.sym} 410 140 0 1 {name=n2s_l15 lab=net72}
C {n2s_lab_pin.sym} 870 140 0 1 {name=n2s_l16 lab=net72}
C {n2s_vdd.sym} 550 100 0 0 {name=n2s_v17 lab=VDD}
C {n2s_gnd.sym} 1160 680 0 0 {name=n2s_g18 lab=VSS}
