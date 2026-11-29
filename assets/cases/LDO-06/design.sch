v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 680 70 680 80 {lab=VDD}
N 760 70 760 80 {lab=VDD}
N 1280 70 1280 80 {lab=VDD}
N 520 70 520 80 {lab=VDD}
N 1000 70 1000 80 {lab=VDD}
N 520 460 520 470 {lab=VSS}
N 260 570 260 580 {lab=VSS}
N 1520 460 1520 470 {lab=VSS}
N 1400 460 1400 470 {lab=VSS}
N 920 460 920 470 {lab=VSS}
N 760 460 760 470 {lab=VSS}
N 680 460 680 470 {lab=VSS}
N 360 460 360 470 {lab=VSS}
N 630 430 630 590 {lab=Vref}
N 630 430 640 430 {lab=Vref}
N 1280 350 1280 510 {lab=net143}
N 800 430 810 430 {lab=net131}
N 810 430 880 430 {lab=net131}
N 810 390 810 430 {lab=net131}
N 760 390 810 390 {lab=net131}
N 760 390 760 400 {lab=net131}
N 760 140 760 390 {lab=net131}
N 1100 110 1240 110 {lab=net133}
N 1100 110 1100 220 {lab=net133}
N 920 220 1000 220 {lab=net133}
N 920 220 920 400 {lab=net133}
N 1000 140 1000 220 {lab=net133}
N 1000 220 1100 220 {lab=net133}
N 1100 220 1110 220 {lab=net133}
N 1280 140 1280 270 {lab=Vout}
N 1520 380 1540 380 {lab=Vout}
N 1400 380 1520 380 {lab=Vout}
N 1400 380 1400 400 {lab=Vout}
N 1400 270 1400 380 {lab=Vout}
N 1280 270 1400 270 {lab=Vout}
N 1260 280 1280 280 {lab=Vout}
N 1260 280 1260 290 {lab=Vout}
N 1180 290 1260 290 {lab=Vout}
N 1280 280 1280 290 {lab=Vout}
N 1280 270 1280 280 {lab=Vout}
N 1520 380 1520 400 {lab=Vout}
N 1170 290 1180 290 {lab=Vout}
N 1180 220 1180 290 {lab=Vout}
N 1170 220 1180 220 {lab=Vout}
N 800 110 810 110 {lab=net135}
N 810 30 810 110 {lab=net135}
N 730 30 810 30 {lab=net135}
N 730 30 730 150 {lab=net135}
N 680 150 730 150 {lab=net135}
N 810 110 810 120 {lab=net135}
N 810 120 940 120 {lab=net135}
N 940 120 940 290 {lab=net135}
N 940 290 1110 290 {lab=net135}
N 680 150 680 400 {lab=net135}
N 680 140 680 150 {lab=net135}
N 1040 110 1050 110 {lab=net128}
N 1050 20 1050 110 {lab=net128}
N 630 20 1050 20 {lab=net128}
N 630 20 630 110 {lab=net128}
N 560 110 570 110 {lab=net128}
N 520 150 570 150 {lab=net128}
N 570 110 570 150 {lab=net128}
N 520 150 520 400 {lab=net128}
N 520 140 520 150 {lab=net128}
N 570 110 630 110 {lab=net128}
N 630 110 640 110 {lab=net128}
N 470 430 480 430 {lab=net130}
N 400 430 410 430 {lab=net130}
N 260 390 260 510 {lab=net130}
N 260 390 360 390 {lab=net130}
N 1280 570 1280 610 {lab=net130}
N 470 610 1280 610 {lab=net130}
N 470 430 470 610 {lab=net130}
N 360 390 360 400 {lab=net130}
N 410 430 470 430 {lab=net130}
N 410 380 410 430 {lab=net130}
N 360 380 410 380 {lab=net130}
N 360 380 360 390 {lab=net130}
C {n2s_iopin.sym} 1540 380 0 1 {name=n2s_p1 lab=Vout}
C {n2s_iopin.sym} 630 590 0 0 {name=n2s_p2 lab=Vref}
C {n2s_iopin.sym} 220 20 0 0 {name=n2s_p3 lab=VDD}
C {n2s_iopin.sym} 220 50 0 0 {name=n2s_p4 lab=VSS}
C {n2s_nmos3.sym} 480 400 0 0 {name=M1 disp=M1 model=nmos body=VSS}
C {n2s_nmos3.sym} 880 400 0 0 {name=M6 disp=M6 model=nmos body=VSS}
C {n2s_nmos3.sym} 800 400 0 1 {name=M5 disp=M5 model=nmos body=VSS}
C {n2s_pmos3.sym} 800 80 0 1 {name=M7 disp=M7 model=pmos body=VDD}
C {n2s_pmos3.sym} 1240 80 0 0 {name=MPASS disp=MPASS model=pmos body=VDD}
C {n2s_nmos3.sym} 640 400 0 0 {name=M2 disp=M2 model=nmos body=VSS}
C {n2s_pmos3.sym} 560 80 0 1 {name=M3 disp=M3 model=pmos body=VDD}
C {n2s_pmos3.sym} 1040 80 0 1 {name=M8 disp=M8 model=pmos body=VDD}
C {n2s_nmos3.sym} 400 400 0 1 {name=MREG disp=MREG model=nmos body=VSS}
C {n2s_pmos3.sym} 640 80 0 0 {name=M4 disp=M4 model=pmos body=VDD}
C {n2s_res_v.sym} 250 510 0 0 {name=RREG disp=RREG value=""}
C {n2s_cap_v.sym} 1510 400 0 0 {name=CL disp=CL value=""}
C {n2s_res_v.sym} 1390 400 0 0 {name=RL disp=RL value=""}
C {n2s_res_v.sym} 1270 350 2 1 {name=R1 disp=R1 value=""}
C {n2s_res_v.sym} 1270 570 2 1 {name=R2 disp=R2 value=""}
C {n2s_cap_h.sym} 1110 210 0 0 {name=CM2 disp=CM2 value=""}
C {n2s_cap_h.sym} 1110 280 0 0 {name=CM1 disp=CM1 value=""}
C {n2s_gnd.sym} 520 470 0 0 {name=n2s_g5 lab=VSS}
C {n2s_gnd.sym} 920 470 0 0 {name=n2s_g6 lab=VSS}
C {n2s_gnd.sym} 760 470 0 0 {name=n2s_g7 lab=VSS}
C {n2s_vdd.sym} 760 70 0 0 {name=n2s_v8 lab=VDD}
C {n2s_vdd.sym} 1280 70 0 0 {name=n2s_v9 lab=VDD}
C {n2s_gnd.sym} 680 470 0 0 {name=n2s_g10 lab=VSS}
C {n2s_vdd.sym} 520 70 0 0 {name=n2s_v11 lab=VDD}
C {n2s_vdd.sym} 1000 70 0 0 {name=n2s_v12 lab=VDD}
C {n2s_gnd.sym} 360 470 0 0 {name=n2s_g13 lab=VSS}
C {n2s_vdd.sym} 680 70 0 0 {name=n2s_v14 lab=VDD}
C {n2s_gnd.sym} 260 580 0 0 {name=n2s_g15 lab=VSS}
C {n2s_gnd.sym} 1520 470 0 0 {name=n2s_g16 lab=VSS}
C {n2s_gnd.sym} 1400 470 0 0 {name=n2s_g17 lab=VSS}
