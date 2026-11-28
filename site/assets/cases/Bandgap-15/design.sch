v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1440 100 1440 110 {lab=VDD}
N 430 100 430 110 {lab=VDD}
N 1250 100 1250 110 {lab=VDD}
N 620 100 620 110 {lab=VDD}
N 430 290 430 300 {lab=VSS}
N 1440 510 1440 520 {lab=VSS}
N 1660 720 1660 730 {lab=VSS}
N 860 510 860 520 {lab=VSS}
N 1250 510 1250 520 {lab=VSS}
N 1760 720 1760 730 {lab=VSS}
N 720 510 720 520 {lab=VSS}
N 1540 620 1540 630 {lab=VSS}
N 1540 410 1540 420 {lab=net70}
N 1540 550 1540 560 {lab=net70}
N 1490 590 1500 590 {lab=net70}
N 960 260 970 260 {lab=net70}
N 430 220 430 230 {lab=net72}
N 430 170 430 180 {lab=net72}
N 470 140 480 140 {lab=net72}
N 1290 140 1300 140 {lab=net72}
N 570 140 580 140 {lab=net72}
N 1390 140 1400 140 {lab=net72}
N 670 260 680 260 {lab=net75}
N 1660 410 1660 420 {lab=net75}
N 1660 550 1660 560 {lab=net75}
N 1760 620 1760 650 {lab=ref1}
N 1760 650 1780 650 {lab=ref1}
N 1760 650 1760 660 {lab=ref1}
N 1660 650 1660 660 {lab=net88}
N 1610 690 1620 690 {lab=net88}
N 1610 650 1610 690 {lab=net88}
N 1610 650 1660 650 {lab=net88}
N 1660 620 1660 650 {lab=net88}
N 1160 290 1230 290 {lab=net86}
N 1230 220 1230 290 {lab=net86}
N 1230 220 1250 220 {lab=net86}
N 1250 220 1250 230 {lab=net86}
N 1760 540 1780 540 {lab=ref2}
N 1760 540 1760 560 {lab=ref2}
N 1760 410 1760 540 {lab=ref2}
N 720 440 720 450 {lab=net74}
N 760 480 770 480 {lab=net74}
N 770 440 770 480 {lab=net74}
N 720 440 770 440 {lab=net74}
N 770 480 820 480 {lab=net74}
N 720 290 720 440 {lab=net74}
N 1250 440 1250 450 {lab=net77}
N 1250 440 1350 440 {lab=net77}
N 1350 440 1350 480 {lab=net77}
N 1350 480 1400 480 {lab=net77}
N 1250 300 1250 440 {lab=net77}
N 1250 290 1250 300 {lab=net77}
N 1250 300 1280 300 {lab=net77}
N 1280 180 1280 300 {lab=net77}
N 1250 180 1280 180 {lab=net77}
N 1250 170 1250 180 {lab=net77}
N 720 220 720 230 {lab=net71}
N 720 220 740 220 {lab=net71}
N 720 190 720 220 {lab=net71}
N 620 190 720 190 {lab=net71}
N 620 170 620 190 {lab=net71}
N 920 220 920 230 {lab=net71}
N 890 220 920 220 {lab=net71}
N 890 260 920 260 {lab=net71}
N 890 220 890 260 {lab=net71}
N 720 260 740 260 {lab=net71}
N 740 220 740 260 {lab=net71}
N 740 220 890 220 {lab=net71}
N 1090 480 1210 480 {lab=net69}
N 1090 290 1090 480 {lab=net69}
N 860 300 920 300 {lab=net69}
N 860 300 860 450 {lab=net69}
N 920 290 920 300 {lab=net69}
N 920 300 980 300 {lab=net69}
N 980 290 980 300 {lab=net69}
N 980 290 1090 290 {lab=net69}
N 1090 290 1100 290 {lab=net69}
N 1660 340 1660 350 {lab=net84}
N 1440 170 1440 340 {lab=net84}
N 1440 340 1440 450 {lab=net84}
N 1540 340 1540 350 {lab=net84}
N 1660 340 1760 340 {lab=net84}
N 1760 340 1760 350 {lab=net84}
N 1540 340 1660 340 {lab=net84}
N 1440 340 1540 340 {lab=net84}
C {n2s_iopin.sym} 1780 650 0 1 {name=n2s_p1 lab=ref1}
C {n2s_iopin.sym} 1780 540 0 1 {name=n2s_p2 lab=ref2}
C {n2s_iopin.sym} 380 100 0 0 {name=n2s_p3 lab=VDD}
C {n2s_iopin.sym} 380 130 0 0 {name=n2s_p4 lab=VSS}
C {n2s_isrc.sym} 410 230 0 0 {name=Iptat disp=Iptat value=""}
C {n2s_pmos4.sym} 680 230 0 0 {name=M2 disp=M2 model=pmos}
C {n2s_pmos3.sym} 470 110 0 1 {name=Mp4 disp=Mp4 model=pmos body=VDD}
C {n2s_pmos3.sym} 1290 110 0 1 {name=Mp3 disp=Mp3 model=pmos body=VDD}
C {n2s_res_v.sym} 1750 560 0 0 {name=R22 disp=R22 value=""}
C {n2s_pmos3.sym} 580 110 0 0 {name=Mp6 disp=Mp6 model=pmos body=VDD}
C {n2s_nmos3.sym} 820 450 0 0 {name=Mn2 disp=Mn2 model=nmos body=VSS}
C {n2s_nmos3.sym} 1210 450 0 0 {name=M7 disp=M7 model=nmos body=VSS}
C {n2s_res_v.sym} 1750 720 2 1 {name=R11 disp=R11 value=""}
C {n2s_nmos3.sym} 760 450 0 1 {name=Mn1 disp=Mn1 model=nmos body=VSS}
C {n2s_res_v.sym} 1750 350 0 0 {name=R3_1 disp=R3_1 value=""}
C {n2s_res_v.sym} 1530 350 0 0 {name=R1 disp=R1 value=""}
C {n2s_npn.sym} 1500 560 0 0 {name=Q1 disp=Q1 model=npn}
C {n2s_res_v.sym} 1240 230 0 0 {name=Rz disp=Rz value=""}
C {n2s_pmos3.sym} 1400 110 0 0 {name=Mp5 disp=Mp5 model=pmos body=VDD}
C {n2s_pnp.sym} 1400 450 0 0 {name=Q3 disp=Q3 model=pnp}
C {n2s_npn.sym} 1620 660 0 0 {name=Q2 disp=Q2 model=npn}
C {n2s_res_v.sym} 1650 410 2 1 {name=R2 disp=R2 value=""}
C {n2s_cap_h.sym} 1100 280 0 0 {name=Cc disp=Cc value=""}
C {n2s_res_v.sym} 1650 560 0 0 {name=R3_2 disp=R3_2 value=""}
C {n2s_pmos4.sym} 960 230 0 1 {name=Mp2 disp=Mp2 model=pmos}
C {n2s_gnd.sym} 430 300 0 0 {name=n2s_g5 lab=VSS}
C {n2s_vdd.sym} 430 100 0 0 {name=n2s_v6 lab=VDD}
C {n2s_vdd.sym} 1250 100 0 0 {name=n2s_v7 lab=VDD}
C {n2s_vdd.sym} 620 100 0 0 {name=n2s_v8 lab=VDD}
C {n2s_gnd.sym} 860 520 0 0 {name=n2s_g9 lab=VSS}
C {n2s_gnd.sym} 1250 520 0 0 {name=n2s_g10 lab=VSS}
C {n2s_gnd.sym} 1760 730 0 0 {name=n2s_g11 lab=VSS}
C {n2s_gnd.sym} 720 520 0 0 {name=n2s_g12 lab=VSS}
C {n2s_gnd.sym} 1540 630 0 0 {name=n2s_g13 lab=VSS}
C {n2s_vdd.sym} 1440 100 0 0 {name=n2s_v14 lab=VDD}
C {n2s_gnd.sym} 1440 520 0 0 {name=n2s_g15 lab=VSS}
C {n2s_gnd.sym} 1660 730 0 0 {name=n2s_g16 lab=VSS}
C {n2s_lab_pin.sym} 1540 420 0 0 {name=n2s_l17 lab=net70}
C {n2s_lab_pin.sym} 1540 550 0 0 {name=n2s_l18 lab=net70}
C {n2s_lab_pin.sym} 1490 590 0 1 {name=n2s_l19 lab=net70}
C {n2s_lab_pin.sym} 970 260 0 0 {name=n2s_l20 lab=net70}
C {n2s_lab_pin.sym} 430 220 0 0 {name=n2s_l21 lab=net72}
C {n2s_lab_pin.sym} 430 180 0 0 {name=n2s_l22 lab=net72}
C {n2s_lab_pin.sym} 480 140 0 0 {name=n2s_l23 lab=net72}
C {n2s_lab_pin.sym} 1300 140 0 0 {name=n2s_l24 lab=net72}
C {n2s_lab_pin.sym} 570 140 0 1 {name=n2s_l25 lab=net72}
C {n2s_lab_pin.sym} 1390 140 0 1 {name=n2s_l26 lab=net72}
C {n2s_lab_pin.sym} 670 260 0 1 {name=n2s_l27 lab=net75}
C {n2s_lab_pin.sym} 1660 420 0 0 {name=n2s_l28 lab=net75}
C {n2s_lab_pin.sym} 1660 550 0 0 {name=n2s_l29 lab=net75}
