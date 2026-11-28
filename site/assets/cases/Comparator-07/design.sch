v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 660 170 670 170 {lab=CLK}
N 1060 130 1060 140 {lab=VDD}
N 510 130 510 140 {lab=VDD}
N 710 130 710 140 {lab=VDD}
N 1210 130 1210 140 {lab=VDD}
N 1210 490 1210 500 {lab=VSS}
N 630 490 630 500 {lab=VSS}
N 1060 490 1060 500 {lab=VSS}
N 940 490 940 500 {lab=VSS}
N 1330 490 1330 500 {lab=VSS}
N 840 390 840 400 {lab=VSS}
N 370 390 370 400 {lab=VSS}
N 1060 420 1060 430 {lab=Vout1}
N 940 420 940 430 {lab=Vout1}
N 1160 170 1170 170 {lab=Vout1}
N 1020 280 1020 290 {lab=Vout1}
N 510 200 510 210 {lab=net71}
N 470 320 470 330 {lab=net71}
N 370 320 370 330 {lab=net71}
N 970 250 980 250 {lab=net71}
N 750 320 750 330 {lab=net78}
N 840 320 840 330 {lab=net78}
N 710 200 710 210 {lab=net78}
N 1290 250 1300 250 {lab=net78}
N 1370 460 1380 460 {lab=P1}
N 890 460 900 460 {lab=CLK_1}
N 890 460 890 510 {lab=CLK_1}
N 580 460 580 510 {lab=CLK_2}
N 580 460 590 460 {lab=CLK_2}
N 1160 460 1170 460 {lab=Vout1}
N 1160 460 1160 510 {lab=Vout1}
N 550 170 580 170 {lab=CLK}
N 580 120 580 170 {lab=CLK}
N 350 320 360 320 {lab=Vin1}
N 360 290 360 320 {lab=Vin1}
N 360 290 420 290 {lab=Vin1}
N 420 290 420 360 {lab=Vin1}
N 420 360 430 360 {lab=Vin1}
N 790 360 800 360 {lab=Vin2}
N 800 360 800 510 {lab=Vin2}
N 1210 200 1210 210 {lab=net82}
N 1210 210 1220 210 {lab=net82}
N 1250 210 1250 220 {lab=net82}
N 1220 210 1250 210 {lab=net82}
N 1220 250 1250 250 {lab=net82}
N 1220 210 1220 250 {lab=net82}
N 1060 200 1060 210 {lab=net84}
N 1050 210 1060 210 {lab=net84}
N 1050 210 1050 250 {lab=net84}
N 1020 250 1050 250 {lab=net84}
N 1020 210 1050 210 {lab=net84}
N 1020 210 1020 220 {lab=net84}
N 750 390 750 400 {lab=net76}
N 630 420 630 430 {lab=net76}
N 470 390 470 400 {lab=net76}
N 470 360 480 360 {lab=net76}
N 480 360 480 400 {lab=net76}
N 470 400 480 400 {lab=net76}
N 740 360 750 360 {lab=net76}
N 740 360 740 400 {lab=net76}
N 740 400 750 400 {lab=net76}
N 470 420 630 420 {lab=net76}
N 470 400 470 420 {lab=net76}
N 630 410 630 420 {lab=net76}
N 630 410 750 410 {lab=net76}
N 750 400 750 410 {lab=net76}
N 1330 410 1330 420 {lab=Vout2}
N 1330 410 1380 410 {lab=Vout2}
N 1330 420 1330 430 {lab=Vout2}
N 1210 420 1330 420 {lab=Vout2}
N 1210 410 1210 420 {lab=Vout2}
N 1210 420 1210 430 {lab=Vout2}
N 1210 290 1250 290 {lab=Vout2}
N 1250 280 1250 290 {lab=Vout2}
N 1210 290 1210 410 {lab=Vout2}
N 1110 290 1210 290 {lab=Vout2}
N 1110 170 1110 290 {lab=Vout2}
N 1100 170 1110 170 {lab=Vout2}
N 1100 460 1150 460 {lab=Vout2}
N 1150 410 1150 460 {lab=Vout2}
N 1150 410 1210 410 {lab=Vout2}
C {n2s_iopin.sym} 890 510 0 0 {name=n2s_p1 lab=CLK_1}
C {n2s_iopin.sym} 580 510 0 0 {name=n2s_p2 lab=CLK_2}
C {n2s_iopin.sym} 1380 460 0 1 {name=n2s_p3 lab=P1}
C {n2s_iopin.sym} 350 320 0 0 {name=n2s_p4 lab=Vin1}
C {n2s_iopin.sym} 800 510 0 0 {name=n2s_p5 lab=Vin2}
C {n2s_iopin.sym} 1380 410 0 1 {name=n2s_p6 lab=Vout2}
C {n2s_iopin.sym} 580 120 0 0 {name=n2s_p7 lab=CLK}
C {n2s_iopin.sym} 1160 510 0 0 {name=n2s_p8 lab=Vout1}
C {n2s_iopin.sym} 320 120 0 0 {name=n2s_p9 lab=VDD}
C {n2s_iopin.sym} 320 150 0 0 {name=n2s_p10 lab=VSS}
C {n2s_nmos3.sym} 1170 430 0 0 {name=M1 disp=M1 model=nmos body=VSS}
C {n2s_nmos3.sym} 1100 430 0 1 {name=M2 disp=M2 model=nmos body=VSS}
C {n2s_nmos3.sym} 900 430 0 0 {name=M3 disp=M3 model=nmos body=VSS}
C {n2s_pmos3.sym} 550 140 0 1 {name=M4 disp=M4 model=pmos body=VDD}
C {n2s_nmos4.sym} 430 330 0 0 {name=M5 disp=M5 model=nmos}
C {n2s_nmos3.sym} 1370 430 0 1 {name=M6 disp=M6 model=nmos body=VSS}
C {n2s_nmos4.sym} 790 330 0 1 {name=M7 disp=M7 model=nmos}
C {n2s_cap_v.sym} 830 390 2 1 {name=CF_1 disp=CF_1 value=""}
C {n2s_pmos3.sym} 670 140 0 0 {name=M8 disp=M8 model=pmos body=VDD}
C {n2s_pmos3.sym} 1170 140 0 0 {name=M9 disp=M9 model=pmos body=VDD}
C {n2s_cap_v.sym} 360 330 0 0 {name=CF_2 disp=CF_2 value=""}
C {n2s_pmos3.sym} 1100 140 0 1 {name=M10 disp=M10 model=pmos body=VDD}
C {n2s_pmos4.sym} 980 220 0 0 {name=M11 disp=M11 model=pmos}
C {n2s_pmos4.sym} 1290 220 0 1 {name=M12 disp=M12 model=pmos}
C {n2s_nmos3.sym} 590 430 0 0 {name=M13 disp=M13 model=nmos body=VSS}
C {n2s_gnd.sym} 1210 500 0 0 {name=n2s_g11 lab=VSS}
C {n2s_gnd.sym} 1060 500 0 0 {name=n2s_g12 lab=VSS}
C {n2s_gnd.sym} 940 500 0 0 {name=n2s_g13 lab=VSS}
C {n2s_vdd.sym} 510 130 0 0 {name=n2s_v14 lab=VDD}
C {n2s_gnd.sym} 1330 500 0 0 {name=n2s_g15 lab=VSS}
C {n2s_gnd.sym} 840 400 0 0 {name=n2s_g16 lab=VSS}
C {n2s_vdd.sym} 710 130 0 0 {name=n2s_v17 lab=VDD}
C {n2s_vdd.sym} 1210 130 0 0 {name=n2s_v18 lab=VDD}
C {n2s_gnd.sym} 370 400 0 0 {name=n2s_g19 lab=VSS}
C {n2s_vdd.sym} 1060 130 0 0 {name=n2s_v20 lab=VDD}
C {n2s_gnd.sym} 630 500 0 0 {name=n2s_g21 lab=VSS}
C {n2s_lab_pin.sym} 660 170 0 1 {name=n2s_l22 lab=CLK}
C {n2s_lab_pin.sym} 1060 420 0 0 {name=n2s_l23 lab=Vout1}
C {n2s_lab_pin.sym} 940 420 0 0 {name=n2s_l24 lab=Vout1}
C {n2s_lab_pin.sym} 1160 170 0 1 {name=n2s_l25 lab=Vout1}
C {n2s_lab_pin.sym} 1020 290 0 0 {name=n2s_l26 lab=Vout1}
C {n2s_lab_pin.sym} 510 210 0 0 {name=n2s_l27 lab=net71}
C {n2s_lab_pin.sym} 470 320 0 0 {name=n2s_l28 lab=net71}
C {n2s_lab_pin.sym} 370 320 0 0 {name=n2s_l29 lab=net71}
C {n2s_lab_pin.sym} 970 250 0 1 {name=n2s_l30 lab=net71}
C {n2s_lab_pin.sym} 750 320 0 0 {name=n2s_l31 lab=net78}
C {n2s_lab_pin.sym} 840 320 0 0 {name=n2s_l32 lab=net78}
C {n2s_lab_pin.sym} 710 210 0 0 {name=n2s_l33 lab=net78}
C {n2s_lab_pin.sym} 1300 250 0 0 {name=n2s_l34 lab=net78}
