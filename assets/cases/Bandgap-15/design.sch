v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 2220 70 2220 80 {lab=VDD}
N 120 70 120 80 {lab=VDD}
N 1920 70 1920 80 {lab=VDD}
N 420 70 420 80 {lab=VDD}
N 120 380 120 390 {lab=VSS}
N 2220 860 2220 870 {lab=VSS}
N 2820 1340 2820 1350 {lab=VSS}
N 1020 860 1020 870 {lab=VSS}
N 1920 860 1920 870 {lab=VSS}
N 3120 1340 3120 1350 {lab=VSS}
N 720 860 720 870 {lab=VSS}
N 2520 1100 2520 1110 {lab=VSS}
N 3120 1100 3120 1120 {lab=ref1}
N 3120 1120 3120 1280 {lab=ref1}
N 3120 1120 3160 1120 {lab=ref1}
N 2820 1100 2820 1270 {lab=net88}
N 2820 1270 2820 1280 {lab=net88}
N 2770 1270 2820 1270 {lab=net88}
N 2770 1270 2770 1310 {lab=net88}
N 2770 1310 2780 1310 {lab=net88}
N 1650 380 1890 380 {lab=net86}
N 1890 310 1890 380 {lab=net86}
N 1890 310 1920 310 {lab=net86}
N 1920 310 1920 320 {lab=net86}
N 3120 1020 3120 1040 {lab=ref2}
N 3120 1020 3160 1020 {lab=ref2}
N 3120 620 3120 1020 {lab=ref2}
N 760 830 770 830 {lab=net74}
N 720 780 770 780 {lab=net74}
N 770 780 770 830 {lab=net74}
N 720 380 720 780 {lab=net74}
N 720 780 720 800 {lab=net74}
N 770 830 980 830 {lab=net74}
N 1920 140 1920 290 {lab=net77}
N 1920 290 1950 290 {lab=net77}
N 1950 290 1950 390 {lab=net77}
N 1920 390 1950 390 {lab=net77}
N 1920 380 1920 390 {lab=net77}
N 1920 390 1920 790 {lab=net77}
N 1920 790 1920 800 {lab=net77}
N 1920 790 1950 790 {lab=net77}
N 1950 790 1950 830 {lab=net77}
N 1950 830 2180 830 {lab=net77}
N 720 310 720 320 {lab=net71}
N 720 310 740 310 {lab=net71}
N 720 300 720 310 {lab=net71}
N 420 300 720 300 {lab=net71}
N 420 140 420 300 {lab=net71}
N 1320 310 1320 320 {lab=net71}
N 1290 310 1320 310 {lab=net71}
N 1290 350 1320 350 {lab=net71}
N 1290 310 1290 350 {lab=net71}
N 720 350 740 350 {lab=net71}
N 740 310 740 350 {lab=net71}
N 740 310 1290 310 {lab=net71}
N 1020 390 1320 390 {lab=net69}
N 1020 390 1020 800 {lab=net69}
N 1320 380 1320 390 {lab=net69}
N 1320 390 1380 390 {lab=net69}
N 1380 380 1380 390 {lab=net69}
N 1380 380 1530 380 {lab=net69}
N 1870 830 1880 830 {lab=net69}
N 1530 380 1590 380 {lab=net69}
N 1530 370 1530 380 {lab=net69}
N 2220 140 2220 550 {lab=net84}
N 2520 550 2520 560 {lab=net84}
N 2220 550 2220 800 {lab=net84}
N 2220 550 2520 550 {lab=net84}
N 2820 550 2820 560 {lab=net84}
N 2820 550 3120 550 {lab=net84}
N 3120 550 3120 560 {lab=net84}
N 2520 550 2820 550 {lab=net84}
N 2470 1070 2480 1070 {lab=net70}
N 2470 1020 2470 1070 {lab=net70}
N 2470 1020 2520 1020 {lab=net70}
N 2520 1020 2520 1040 {lab=net70}
N 1360 350 1370 350 {lab=net70}
N 2520 620 2520 990 {lab=net70}
N 2520 990 2530 990 {lab=net70}
N 2520 990 2520 1020 {lab=net70}
N 2170 110 2180 110 {lab=net72}
N 120 160 120 320 {lab=net72}
N 120 160 180 160 {lab=net72}
N 180 110 180 160 {lab=net72}
N 120 140 120 160 {lab=net72}
N 1960 110 1970 110 {lab=net72}
N 280 100 280 110 {lab=net72}
N 280 110 380 110 {lab=net72}
N 180 110 280 110 {lab=net72}
N 160 110 180 110 {lab=net72}
N 2820 1010 2830 1010 {lab=net75}
N 2820 1010 2820 1040 {lab=net75}
N 2820 620 2820 1010 {lab=net75}
N 670 350 680 350 {lab=net75}
C {n2s_iopin.sym} 3160 1120 0 1 {name=n2s_p1 lab=ref1}
C {n2s_iopin.sym} 3160 1020 0 1 {name=n2s_p2 lab=ref2}
C {n2s_iopin.sym} 70 70 0 0 {name=n2s_p3 lab=VDD}
C {n2s_iopin.sym} 70 100 0 0 {name=n2s_p4 lab=VSS}
C {n2s_isrc.sym} 100 320 0 0 {name=Iptat disp=Iptat value=""}
C {n2s_pmos4.sym} 680 320 0 0 {name=M2 disp=M2 model=pmos}
C {n2s_pmos3.sym} 160 80 0 1 {name=Mp4 disp=Mp4 model=pmos body=VDD}
C {n2s_pmos3.sym} 1960 80 0 1 {name=Mp3 disp=Mp3 model=pmos body=VDD}
C {n2s_res_v.sym} 3110 1040 0 0 {name=R22 disp=R22 value=""}
C {n2s_pmos3.sym} 380 80 0 0 {name=Mp6 disp=Mp6 model=pmos body=VDD}
C {n2s_nmos3.sym} 980 800 0 0 {name=Mn2 disp=Mn2 model=nmos body=VSS}
C {n2s_nmos3.sym} 1880 800 0 0 {name=M7 disp=M7 model=nmos body=VSS}
C {n2s_res_v.sym} 3110 1340 2 1 {name=R11 disp=R11 value=""}
C {n2s_nmos3.sym} 760 800 0 1 {name=Mn1 disp=Mn1 model=nmos body=VSS}
C {n2s_res_v.sym} 3110 560 0 0 {name=R3_1 disp=R3_1 value=""}
C {n2s_res_v.sym} 2510 560 0 0 {name=R1 disp=R1 value=""}
C {n2s_npn.sym} 2480 1040 0 0 {name=Q1 disp=Q1 model=npn}
C {n2s_res_v.sym} 1910 320 0 0 {name=Rz disp=Rz value=""}
C {n2s_pmos3.sym} 2180 80 0 0 {name=Mp5 disp=Mp5 model=pmos body=VDD}
C {n2s_pnp.sym} 2180 800 0 0 {name=Q3 disp=Q3 model=pnp}
C {n2s_npn.sym} 2780 1280 0 0 {name=Q2 disp=Q2 model=npn}
C {n2s_res_v.sym} 2810 620 2 1 {name=R2 disp=R2 value=""}
C {n2s_cap_h.sym} 1590 370 0 0 {name=Cc disp=Cc value=""}
C {n2s_res_v.sym} 2810 1040 0 0 {name=R3_2 disp=R3_2 value=""}
C {n2s_pmos4.sym} 1360 320 0 1 {name=Mp2 disp=Mp2 model=pmos}
C {n2s_gnd.sym} 120 390 0 0 {name=n2s_g5 lab=VSS}
C {n2s_vdd.sym} 120 70 0 0 {name=n2s_v6 lab=VDD}
C {n2s_vdd.sym} 1920 70 0 0 {name=n2s_v7 lab=VDD}
C {n2s_vdd.sym} 420 70 0 0 {name=n2s_v8 lab=VDD}
C {n2s_gnd.sym} 1020 870 0 0 {name=n2s_g9 lab=VSS}
C {n2s_gnd.sym} 1920 870 0 0 {name=n2s_g10 lab=VSS}
C {n2s_gnd.sym} 3120 1350 0 0 {name=n2s_g11 lab=VSS}
C {n2s_gnd.sym} 720 870 0 0 {name=n2s_g12 lab=VSS}
C {n2s_gnd.sym} 2520 1110 0 0 {name=n2s_g13 lab=VSS}
C {n2s_vdd.sym} 2220 70 0 0 {name=n2s_v14 lab=VDD}
C {n2s_gnd.sym} 2220 870 0 0 {name=n2s_g15 lab=VSS}
C {n2s_gnd.sym} 2820 1350 0 0 {name=n2s_g16 lab=VSS}
C {n2s_lab_pin.sym} 1530 370 0 0 {name=n2s_l17 lab=net69}
C {n2s_lab_pin.sym} 1870 830 0 1 {name=n2s_l18 lab=net69}
C {n2s_lab_pin.sym} 2530 990 0 0 {name=n2s_l19 lab=net70}
C {n2s_lab_pin.sym} 1370 350 0 0 {name=n2s_l20 lab=net70}
C {n2s_lab_pin.sym} 280 100 0 0 {name=n2s_l21 lab=net72}
C {n2s_lab_pin.sym} 1970 110 0 0 {name=n2s_l22 lab=net72}
C {n2s_lab_pin.sym} 2170 110 0 1 {name=n2s_l23 lab=net72}
C {n2s_lab_pin.sym} 2830 1010 0 0 {name=n2s_l24 lab=net75}
C {n2s_lab_pin.sym} 670 350 0 1 {name=n2s_l25 lab=net75}
