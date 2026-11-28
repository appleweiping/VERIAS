v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 540 70 540 80 {lab=VDD}
N 620 70 620 80 {lab=VDD}
N 1110 70 1110 80 {lab=VDD}
N 380 70 380 80 {lab=VDD}
N 860 70 860 80 {lab=VDD}
N 380 460 380 470 {lab=VSS}
N 140 570 140 580 {lab=VSS}
N 1260 460 1260 470 {lab=VSS}
N 1190 460 1190 470 {lab=VSS}
N 780 460 780 470 {lab=VSS}
N 620 460 620 470 {lab=VSS}
N 540 460 540 470 {lab=VSS}
N 240 460 240 470 {lab=VSS}
N 660 110 670 110 {lab=net135}
N 540 390 540 400 {lab=net135}
N 540 140 540 150 {lab=net135}
N 960 290 970 290 {lab=net135}
N 490 430 490 590 {lab=Vref}
N 490 430 500 430 {lab=Vref}
N 1110 350 1110 510 {lab=net143}
N 660 430 670 430 {lab=net131}
N 670 430 740 430 {lab=net131}
N 670 390 670 430 {lab=net131}
N 620 390 670 390 {lab=net131}
N 620 390 620 400 {lab=net131}
N 620 140 620 390 {lab=net131}
N 960 110 1070 110 {lab=net133}
N 960 110 960 220 {lab=net133}
N 780 220 860 220 {lab=net133}
N 780 220 780 400 {lab=net133}
N 860 140 860 220 {lab=net133}
N 860 220 960 220 {lab=net133}
N 960 220 970 220 {lab=net133}
N 1110 140 1110 270 {lab=Vout}
N 1260 380 1280 380 {lab=Vout}
N 1190 380 1260 380 {lab=Vout}
N 1190 380 1190 400 {lab=Vout}
N 1190 270 1190 380 {lab=Vout}
N 1110 270 1190 270 {lab=Vout}
N 1090 280 1110 280 {lab=Vout}
N 1090 280 1090 290 {lab=Vout}
N 1040 290 1090 290 {lab=Vout}
N 1110 280 1110 290 {lab=Vout}
N 1110 270 1110 280 {lab=Vout}
N 1260 380 1260 400 {lab=Vout}
N 1030 290 1040 290 {lab=Vout}
N 1040 220 1040 290 {lab=Vout}
N 1030 220 1040 220 {lab=Vout}
N 900 110 910 110 {lab=net128}
N 910 20 910 110 {lab=net128}
N 490 20 910 20 {lab=net128}
N 490 20 490 110 {lab=net128}
N 420 110 430 110 {lab=net128}
N 380 150 430 150 {lab=net128}
N 430 110 430 150 {lab=net128}
N 380 150 380 400 {lab=net128}
N 380 140 380 150 {lab=net128}
N 430 110 490 110 {lab=net128}
N 490 110 500 110 {lab=net128}
N 330 430 340 430 {lab=net130}
N 280 430 290 430 {lab=net130}
N 140 390 140 510 {lab=net130}
N 140 390 240 390 {lab=net130}
N 1110 570 1110 610 {lab=net130}
N 330 610 1110 610 {lab=net130}
N 330 430 330 610 {lab=net130}
N 240 390 240 400 {lab=net130}
N 290 430 330 430 {lab=net130}
N 290 380 290 430 {lab=net130}
N 240 380 290 380 {lab=net130}
N 240 380 240 390 {lab=net130}
C {n2s_iopin.sym} 1280 380 0 1 {name=n2s_p1 lab=Vout}
C {n2s_iopin.sym} 490 590 0 0 {name=n2s_p2 lab=Vref}
C {n2s_iopin.sym} 100 20 0 0 {name=n2s_p3 lab=VDD}
C {n2s_iopin.sym} 100 50 0 0 {name=n2s_p4 lab=VSS}
C {n2s_nmos3.sym} 340 400 0 0 {name=M1 disp=M1 model=nmos body=VSS}
C {n2s_nmos3.sym} 740 400 0 0 {name=M6 disp=M6 model=nmos body=VSS}
C {n2s_nmos3.sym} 660 400 0 1 {name=M5 disp=M5 model=nmos body=VSS}
C {n2s_pmos3.sym} 660 80 0 1 {name=M7 disp=M7 model=pmos body=VDD}
C {n2s_pmos3.sym} 1070 80 0 0 {name=MPASS disp=MPASS model=pmos body=VDD}
C {n2s_nmos3.sym} 500 400 0 0 {name=M2 disp=M2 model=nmos body=VSS}
C {n2s_pmos3.sym} 420 80 0 1 {name=M3 disp=M3 model=pmos body=VDD}
C {n2s_pmos3.sym} 900 80 0 1 {name=M8 disp=M8 model=pmos body=VDD}
C {n2s_nmos3.sym} 280 400 0 1 {name=MREG disp=MREG model=nmos body=VSS}
C {n2s_pmos3.sym} 500 80 0 0 {name=M4 disp=M4 model=pmos body=VDD}
C {n2s_res_v.sym} 130 510 0 0 {name=RREG disp=RREG value=""}
C {n2s_cap_v.sym} 1250 400 0 0 {name=CL disp=CL value=""}
C {n2s_res_v.sym} 1180 400 0 0 {name=RL disp=RL value=""}
C {n2s_res_v.sym} 1100 350 2 1 {name=R1 disp=R1 value=""}
C {n2s_res_v.sym} 1100 570 2 1 {name=R2 disp=R2 value=""}
C {n2s_cap_h.sym} 970 210 0 0 {name=CM2 disp=CM2 value=""}
C {n2s_cap_h.sym} 970 280 0 0 {name=CM1 disp=CM1 value=""}
C {n2s_gnd.sym} 380 470 0 0 {name=n2s_g5 lab=VSS}
C {n2s_gnd.sym} 780 470 0 0 {name=n2s_g6 lab=VSS}
C {n2s_gnd.sym} 620 470 0 0 {name=n2s_g7 lab=VSS}
C {n2s_vdd.sym} 620 70 0 0 {name=n2s_v8 lab=VDD}
C {n2s_vdd.sym} 1110 70 0 0 {name=n2s_v9 lab=VDD}
C {n2s_gnd.sym} 540 470 0 0 {name=n2s_g10 lab=VSS}
C {n2s_vdd.sym} 380 70 0 0 {name=n2s_v11 lab=VDD}
C {n2s_vdd.sym} 860 70 0 0 {name=n2s_v12 lab=VDD}
C {n2s_gnd.sym} 240 470 0 0 {name=n2s_g13 lab=VSS}
C {n2s_vdd.sym} 540 70 0 0 {name=n2s_v14 lab=VDD}
C {n2s_gnd.sym} 140 580 0 0 {name=n2s_g15 lab=VSS}
C {n2s_gnd.sym} 1260 470 0 0 {name=n2s_g16 lab=VSS}
C {n2s_gnd.sym} 1190 470 0 0 {name=n2s_g17 lab=VSS}
C {n2s_lab_pin.sym} 670 110 0 0 {name=n2s_l18 lab=net135}
C {n2s_lab_pin.sym} 540 390 0 0 {name=n2s_l19 lab=net135}
C {n2s_lab_pin.sym} 540 150 0 0 {name=n2s_l20 lab=net135}
C {n2s_lab_pin.sym} 960 290 0 1 {name=n2s_l21 lab=net135}
