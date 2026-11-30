v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1220 80 1220 90 {lab=VDD}
N 1380 80 1380 90 {lab=VDD}
N 860 80 860 90 {lab=VDD}
N 1500 80 1500 90 {lab=VDD}
N 560 80 560 90 {lab=VDD}
N 940 560 940 570 {lab=VSS}
N 1620 560 1620 570 {lab=VSS}
N 1740 410 1740 420 {lab=VSS}
N 1740 270 1740 280 {lab=VSS}
N 1740 560 1740 570 {lab=VSS}
N 720 560 720 570 {lab=VSS}
N 1380 560 1380 570 {lab=VSS}
N 1220 560 1220 570 {lab=VSS}
N 560 270 560 280 {lab=VSS}
N 670 530 680 530 {lab=net185}
N 720 340 720 350 {lab=net185}
N 1500 270 1500 280 {lab=net185}
N 670 240 680 240 {lab=net189}
N 1620 490 1620 500 {lab=net189}
N 1620 270 1620 280 {lab=net189}
N 1740 490 1740 500 {lab=net189}
N 980 530 1050 530 {lab=net182}
N 560 160 560 210 {lab=net193}
N 560 160 610 160 {lab=net193}
N 610 120 610 160 {lab=net193}
N 560 150 560 160 {lab=net193}
N 610 120 820 120 {lab=net193}
N 600 120 610 120 {lab=net193}
N 860 150 860 190 {lab=net190}
N 940 200 940 210 {lab=net190}
N 860 200 940 200 {lab=net190}
N 860 190 860 200 {lab=net190}
N 720 190 720 210 {lab=net190}
N 720 190 860 190 {lab=net190}
N 1380 150 1380 160 {lab=net186}
N 1380 160 1380 500 {lab=net186}
N 1380 160 1450 160 {lab=net186}
N 1450 120 1450 160 {lab=net186}
N 1450 120 1460 120 {lab=net186}
N 1220 160 1220 500 {lab=net187}
N 1270 120 1340 120 {lab=net187}
N 1260 120 1270 120 {lab=net187}
N 1220 150 1220 160 {lab=net187}
N 1220 160 1270 160 {lab=net187}
N 1270 120 1270 160 {lab=net187}
N 940 480 940 500 {lab=net191}
N 1110 530 1120 530 {lab=net191}
N 1120 530 1180 530 {lab=net191}
N 1120 480 1120 530 {lab=net191}
N 940 480 1120 480 {lab=net191}
N 940 270 940 480 {lab=net191}
N 1620 190 1710 190 {lab=Vout}
N 1620 190 1620 200 {lab=Vout}
N 1710 190 1740 190 {lab=Vout}
N 1740 190 1740 210 {lab=Vout}
N 1710 190 1710 330 {lab=Vout}
N 1710 330 1740 330 {lab=Vout}
N 1740 330 1740 340 {lab=Vout}
N 1740 340 1760 340 {lab=Vout}
N 1740 340 1740 350 {lab=Vout}
N 1500 200 1500 210 {lab=Vout}
N 1500 150 1500 200 {lab=Vout}
N 1500 200 1620 200 {lab=Vout}
N 1620 200 1620 210 {lab=Vout}
N 720 270 720 320 {lab=net184}
N 690 320 720 320 {lab=net184}
N 690 320 690 420 {lab=net184}
N 690 420 720 420 {lab=net184}
N 720 470 720 500 {lab=net184}
N 1330 530 1340 530 {lab=net184}
N 1330 470 1330 530 {lab=net184}
N 720 470 1330 470 {lab=net184}
N 720 420 720 470 {lab=net184}
N 720 410 720 420 {lab=net184}
N 550 80 560 80 {lab=VDD}
N 560 80 860 80 {lab=VDD}
N 860 80 1030 80 {lab=VDD}
N 1030 80 1220 80 {lab=VDD}
N 1220 80 1380 80 {lab=VDD}
N 1380 80 1500 80 {lab=VDD}
N 1500 80 1510 80 {lab=VDD}
N 710 570 720 570 {lab=VSS}
N 720 570 940 570 {lab=VSS}
N 940 570 1220 570 {lab=VSS}
N 1220 570 1230 570 {lab=VSS}
N 1230 570 1380 570 {lab=VSS}
N 1380 570 1620 570 {lab=VSS}
N 1620 570 1740 570 {lab=VSS}
N 1740 570 1750 570 {lab=VSS}
C {n2s_iopin.sym} 1760 340 0 1 {name=n2s_p1 lab=Vout}
C {n2s_iopin.sym} 510 80 0 0 {name=n2s_p2 lab=VDD}
C {n2s_iopin.sym} 510 110 0 0 {name=n2s_p3 lab=VSS}
C {n2s_nmos3.sym} 980 500 0 1 {name=M5 disp=M5 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 680 500 0 0 {name=M8 disp=M8 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 1340 90 0 0 {name=M10 disp=M10 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 680 210 0 0 {name=M7 disp=M7 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 980 210 0 1 {name=M4 disp=M4 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 1340 500 0 0 {name=M9 disp=M9 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 820 90 0 0 {name=M6 disp=M6 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 1460 90 0 0 {name=M11 disp=M11 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 600 90 0 1 {name=M1 disp=M1 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 1180 500 0 0 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_isrc.sym} 540 210 0 0 {name=I1 disp=I1 value=""}
C {n2s_pmos3.sym} 1260 90 0 1 {name=M2 disp=M2 model=pmos format="@name @pinlist @@s @model"}
C {n2s_res_v.sym} 1610 560 2 1 {name=RFB2 disp=RFB2 value=""}
C {n2s_cap_v.sym} 1730 350 0 0 {name=CL disp=CL value=""}
C {n2s_res_h.sym} 1110 520 0 1 {name=Re1 disp=Re1 value=""}
C {n2s_res_v.sym} 710 350 0 0 {name=Re2 disp=Re2 value=""}
C {n2s_cap_v.sym} 1490 270 2 1 {name=CM disp=CM value=""}
C {n2s_res_v.sym} 1730 210 0 0 {name=RL disp=RL value=""}
C {n2s_res_v.sym} 1610 270 2 1 {name=RFB1 disp=RFB1 value=""}
C {n2s_cap_v.sym} 1730 500 0 0 {name=CF disp=CF value=""}
C {n2s_gnd.sym} 560 280 0 0 {name=n2s_g4 lab=VSS}
C {n2s_gnd.sym} 1740 420 0 0 {name=n2s_g5 lab=VSS}
C {n2s_gnd.sym} 1740 280 0 0 {name=n2s_g6 lab=VSS}
C {n2s_lab_pin.sym} 670 530 0 1 {name=n2s_l7 lab=net185}
C {n2s_lab_pin.sym} 720 340 0 0 {name=n2s_l8 lab=net185}
C {n2s_lab_pin.sym} 1500 280 0 0 {name=n2s_l9 lab=net185}
C {n2s_lab_pin.sym} 670 240 0 1 {name=n2s_l10 lab=net189}
C {n2s_lab_pin.sym} 1620 490 0 0 {name=n2s_l11 lab=net189}
C {n2s_lab_pin.sym} 1620 280 0 0 {name=n2s_l12 lab=net189}
C {n2s_lab_pin.sym} 1740 490 0 0 {name=n2s_l13 lab=net189}
C {n2s_vdd.sym} 1030 80 0 0 {name=n2s_v14 lab=VDD}
C {n2s_gnd.sym} 1230 570 0 0 {name=n2s_g15 lab=VSS}
