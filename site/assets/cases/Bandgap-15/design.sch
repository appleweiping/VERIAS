v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 320 140 320 150 {lab=net77}
N 1720 760 1720 770 {lab=net77}
N 1720 530 1720 540 {lab=net77}
N 1870 500 1880 500 {lab=net77}
N 2120 690 2120 710 {lab=ref1}
N 2120 710 2160 710 {lab=ref1}
N 2120 710 2120 770 {lab=ref1}
N 1320 400 1320 750 {lab=net74}
N 1320 750 1320 770 {lab=net74}
N 1370 750 1370 800 {lab=net74}
N 1320 750 1370 750 {lab=net74}
N 1360 800 1370 800 {lab=net74}
N 1370 800 1480 800 {lab=net74}
N 1320 330 1320 340 {lab=net71}
N 720 140 720 200 {lab=net71}
N 720 200 1320 200 {lab=net71}
N 1320 200 1320 330 {lab=net71}
N 1320 330 1520 330 {lab=net71}
N 1520 330 1520 340 {lab=net71}
N 120 830 120 840 {lab=VSS}
N 920 830 920 840 {lab=VSS}
N 1120 830 1120 840 {lab=VSS}
N 1320 830 1320 840 {lab=VSS}
N 1520 830 1520 840 {lab=VSS}
N 1720 830 1720 840 {lab=VSS}
N 1920 530 1920 840 {lab=VSS}
N 2120 830 2120 840 {lab=VSS}
N 120 140 120 160 {lab=net72}
N 120 160 120 770 {lab=net72}
N 120 160 180 160 {lab=net72}
N 160 110 180 110 {lab=net72}
N 180 110 180 160 {lab=net72}
N 180 110 260 110 {lab=net72}
N 260 110 260 170 {lab=net72}
N 260 110 280 110 {lab=net72}
N 260 170 380 170 {lab=net72}
N 380 110 380 170 {lab=net72}
N 380 110 480 110 {lab=net72}
N 380 170 560 170 {lab=net72}
N 560 110 560 170 {lab=net72}
N 560 110 680 110 {lab=net72}
N 120 70 120 80 {lab=VDD}
N 320 70 320 80 {lab=VDD}
N 520 70 520 80 {lab=VDD}
N 720 70 720 80 {lab=VDD}
N 1520 400 1520 470 {lab=net69}
N 1520 470 1520 770 {lab=net69}
N 1520 770 1680 770 {lab=net69}
N 1680 770 1680 800 {lab=net69}
N 1580 470 1720 470 {lab=net86}
N 920 280 920 320 {lab=net70}
N 920 320 920 760 {lab=net70}
N 920 320 1560 320 {lab=net70}
N 920 760 920 770 {lab=net70}
N 920 760 960 760 {lab=net70}
N 960 760 960 800 {lab=net70}
N 1560 320 1560 370 {lab=net70}
N 520 140 520 220 {lab=net84}
N 520 220 920 220 {lab=net84}
N 920 220 1120 220 {lab=net84}
N 1120 220 1120 230 {lab=net84}
N 1120 220 1920 220 {lab=net84}
N 1920 220 1920 460 {lab=net84}
N 1920 460 1920 470 {lab=net84}
N 1920 460 2120 460 {lab=net84}
N 2120 520 2120 610 {lab=ref2}
N 2120 610 2120 630 {lab=ref2}
N 2120 610 2160 610 {lab=ref2}
N 1120 290 1120 370 {lab=net75}
N 1120 370 1280 370 {lab=net75}
N 1080 760 1080 800 {lab=net88}
N 1080 760 1120 760 {lab=net88}
N 1120 430 1120 760 {lab=net88}
N 1120 760 1120 770 {lab=net88}
N 120 70 320 70 {lab=VDD}
N 320 70 420 70 {lab=VDD}
N 420 70 520 70 {lab=VDD}
N 520 70 720 70 {lab=VDD}
N 120 840 920 840 {lab=VSS}
N 920 840 1120 840 {lab=VSS}
N 1120 840 1320 840 {lab=VSS}
N 1320 840 1520 840 {lab=VSS}
N 1520 840 1720 840 {lab=VSS}
N 1720 840 1920 840 {lab=VSS}
N 1920 840 2120 840 {lab=VSS}
C {n2s_iopin.sym} 2160 710 0 1 {name=n2s_p1 lab=ref1}
C {n2s_iopin.sym} 2160 610 0 1 {name=n2s_p2 lab=ref2}
C {n2s_iopin.sym} 1120 40 0 0 {name=n2s_p3 lab=VDD}
C {n2s_iopin.sym} 1120 880 0 0 {name=n2s_p4 lab=VSS}
C {n2s_isrc.sym} 100 770 0 0 {name=Iptat disp=Iptat value=""}
C {n2s_pmos3.sym} 1280 340 0 0 {name=M2 disp=M2 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 160 80 0 1 {name=Mp4 disp=Mp4 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 280 80 0 0 {name=Mp3 disp=Mp3 model=pmos format="@name @pinlist @@s @model"}
C {n2s_res_v.sym} 2110 630 0 0 {name=R22 disp=R22 value=""}
C {n2s_pmos3.sym} 680 80 0 0 {name=Mp6 disp=Mp6 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 1480 770 0 0 {name=Mn2 disp=Mn2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 1680 770 0 0 {name=M7 disp=M7 model=nmos format="@name @pinlist @@s @model"}
C {n2s_res_v.sym} 2110 830 2 1 {name=R11 disp=R11 value=""}
C {n2s_nmos3.sym} 1360 770 0 1 {name=Mn1 disp=Mn1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_res_v.sym} 2110 460 0 0 {name=R3_1 disp=R3_1 value=""}
C {n2s_res_v.sym} 910 220 0 0 {name=R1 disp=R1 value=""}
C {n2s_npn.sym} 960 770 0 1 {name=Q1 disp=Q1 model=npn}
C {n2s_res_v.sym} 1710 470 0 0 {name=Rz disp=Rz value=""}
C {n2s_pmos3.sym} 480 80 0 0 {name=Mp5 disp=Mp5 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pnp.sym} 1880 470 0 0 {name=Q3 disp=Q3 model=pnp}
C {n2s_npn.sym} 1080 770 0 0 {name=Q2 disp=Q2 model=npn}
C {n2s_res_v.sym} 1110 290 2 1 {name=R2 disp=R2 value=""}
C {n2s_cap_h.sym} 1520 460 0 0 {name=Cc disp=Cc value=""}
C {n2s_res_v.sym} 1110 370 0 0 {name=R3_2 disp=R3_2 value=""}
C {n2s_pmos3.sym} 1560 340 0 1 {name=Mp2 disp=Mp2 model=pmos format="@name @pinlist @@s @model"}
C {n2s_lab_pin.sym} 320 150 0 0 {name=n2s_l5 lab=net77}
C {n2s_lab_pin.sym} 1720 760 0 0 {name=n2s_l6 lab=net77}
C {n2s_lab_pin.sym} 1720 540 0 0 {name=n2s_l7 lab=net77}
C {n2s_lab_pin.sym} 1870 500 0 1 {name=n2s_l8 lab=net77}
C {n2s_vdd.sym} 420 70 0 0 {name=n2s_v9 lab=VDD}
C {n2s_gnd.sym} 1120 840 0 0 {name=n2s_g10 lab=VSS}
