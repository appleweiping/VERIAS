v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 610 160 610 170 {lab=VDD}
N 720 160 720 170 {lab=VDD}
N 410 160 410 170 {lab=VDD}
N 810 160 810 170 {lab=VDD}
N 220 160 220 170 {lab=VDD}
N 810 230 810 240 {lab=Vout}
N 1020 460 1020 470 {lab=Vout}
N 580 610 590 610 {lab=Vout}
N 870 250 870 260 {lab=Vout}
N 1090 460 1090 470 {lab=Vout}
N 1090 460 1110 460 {lab=Vout}
N 220 530 220 610 {lab=net182}
N 220 610 290 610 {lab=net182}
N 220 240 220 260 {lab=net193}
N 220 240 270 240 {lab=net193}
N 270 200 270 240 {lab=net193}
N 220 230 220 240 {lab=net193}
N 270 200 370 200 {lab=net193}
N 260 200 270 200 {lab=net193}
N 650 200 660 200 {lab=net187}
N 660 200 680 200 {lab=net187}
N 660 200 660 240 {lab=net187}
N 610 240 660 240 {lab=net187}
N 550 240 550 340 {lab=net187}
N 550 240 610 240 {lab=net187}
N 610 230 610 240 {lab=net187}
N 600 370 680 370 {lab=net184}
N 600 370 600 540 {lab=net184}
N 550 540 600 540 {lab=net184}
N 550 530 550 540 {lab=net184}
N 450 320 450 540 {lab=net184}
N 450 540 450 580 {lab=net184}
N 450 540 550 540 {lab=net184}
N 330 370 330 460 {lab=net191}
N 330 370 510 370 {lab=net191}
N 330 320 330 370 {lab=net191}
N 330 460 330 580 {lab=net191}
N 220 460 220 470 {lab=net191}
N 220 460 330 460 {lab=net191}
N 210 160 220 160 {lab=VDD}
N 220 160 410 160 {lab=VDD}
N 410 160 520 160 {lab=VDD}
N 520 160 610 160 {lab=VDD}
N 610 160 720 160 {lab=VDD}
N 720 160 810 160 {lab=VDD}
N 810 160 820 160 {lab=VDD}
N 220 320 220 330 {lab=VSS}
N 330 640 330 650 {lab=VSS}
N 330 650 450 650 {lab=VSS}
N 450 640 450 650 {lab=VSS}
N 450 650 720 650 {lab=VSS}
N 550 400 550 410 {lab=VSS}
N 720 400 720 650 {lab=VSS}
N 720 650 740 650 {lab=VSS}
N 740 650 870 650 {lab=VSS}
N 870 530 870 650 {lab=VSS}
N 870 650 950 650 {lab=VSS}
N 950 530 950 650 {lab=VSS}
N 950 650 1020 650 {lab=VSS}
N 1020 530 1020 650 {lab=VSS}
N 1020 650 1090 650 {lab=VSS}
N 1090 530 1090 650 {lab=VSS}
N 490 610 510 610 {lab=net185}
N 510 470 510 610 {lab=net185}
N 510 470 550 470 {lab=net185}
N 510 610 520 610 {lab=net185}
N 720 230 720 240 {lab=net186}
N 720 240 720 340 {lab=net186}
N 720 240 770 240 {lab=net186}
N 770 200 770 240 {lab=net186}
N 490 290 490 330 {lab=net189}
N 490 330 870 330 {lab=net189}
N 870 320 870 330 {lab=net189}
N 870 330 870 460 {lab=net189}
N 870 460 870 470 {lab=net189}
N 870 460 950 460 {lab=net189}
N 950 460 950 470 {lab=net189}
N 330 240 330 260 {lab=net190}
N 330 240 410 240 {lab=net190}
N 410 230 410 240 {lab=net190}
N 410 240 450 240 {lab=net190}
N 450 240 450 260 {lab=net190}
C {n2s_iopin.sym} 1110 460 0 1 {name=n2s_p1 lab=Vout}
C {n2s_iopin.sym} 170 160 0 0 {name=n2s_p2 lab=VDD}
C {n2s_iopin.sym} 170 190 0 0 {name=n2s_p3 lab=VSS}
C {n2s_nmos3.sym} 290 580 0 0 {name=M5 disp=M5 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 490 580 0 1 {name=M8 disp=M8 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 680 170 0 0 {name=M10 disp=M10 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 490 260 0 1 {name=M7 disp=M7 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 290 260 0 0 {name=M4 disp=M4 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 680 340 0 0 {name=M9 disp=M9 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 370 170 0 0 {name=M6 disp=M6 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 770 170 0 0 {name=M11 disp=M11 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 260 170 0 1 {name=M1 disp=M1 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 510 340 0 0 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_isrc.sym} 200 260 0 0 {name=I1 disp=I1 value=""}
C {n2s_pmos3.sym} 650 170 0 1 {name=M2 disp=M2 model=pmos format="@name @pinlist @@s @model"}
C {n2s_res_v.sym} 860 530 2 1 {name=RFB2 disp=RFB2 value=""}
C {n2s_cap_v.sym} 1010 470 0 0 {name=CL disp=CL value=""}
C {n2s_res_v.sym} 210 470 0 0 {name=Re1 disp=Re1 value=""}
C {n2s_res_v.sym} 540 470 0 0 {name=Re2 disp=Re2 value=""}
C {n2s_cap_h.sym} 520 600 0 0 {name=CM disp=CM value=""}
C {n2s_res_v.sym} 1080 470 0 0 {name=RL disp=RL value=""}
C {n2s_res_v.sym} 860 320 2 1 {name=RFB1 disp=RFB1 value=""}
C {n2s_cap_v.sym} 940 470 0 0 {name=CF disp=CF value=""}
C {n2s_gnd.sym} 550 410 0 0 {name=n2s_g4 lab=VSS}
C {n2s_gnd.sym} 220 330 0 0 {name=n2s_g5 lab=VSS}
C {n2s_lab_pin.sym} 810 240 0 0 {name=n2s_l6 lab=Vout}
C {n2s_lab_pin.sym} 1020 460 0 0 {name=n2s_l7 lab=Vout}
C {n2s_lab_pin.sym} 590 610 0 0 {name=n2s_l8 lab=Vout}
C {n2s_lab_pin.sym} 870 250 0 0 {name=n2s_l9 lab=Vout}
C {n2s_vdd.sym} 520 160 0 0 {name=n2s_v10 lab=VDD}
C {n2s_gnd.sym} 740 650 0 0 {name=n2s_g11 lab=VSS}
