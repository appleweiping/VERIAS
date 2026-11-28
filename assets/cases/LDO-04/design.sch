v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 50 60 880 60 {lab=VDD}
N 80 60 80 80 {lab=VDD}
N 80 80 80 110 {lab=VDD}
N 360 60 360 80 {lab=VDD}
N 360 80 360 110 {lab=VDD}
N 620 60 620 80 {lab=VDD}
N 620 80 620 110 {lab=VDD}
N 780 60 780 80 {lab=VDD}
N 780 80 780 110 {lab=VDD}
N 880 60 880 80 {lab=VDD}
N 880 80 880 110 {lab=VDD}
N 80 140 80 180 {lab=net193}
N 120 110 320 110 {lab=net193}
N 120 110 120 160 {lab=net193}
N 80 160 120 160 {lab=net193}
N 360 140 360 180 {lab=net190}
N 320 180 320 200 {lab=net190}
N 320 180 400 180 {lab=net190}
N 400 180 400 200 {lab=net190}
N 320 200 320 230 {lab=net190}
N 400 200 400 230 {lab=net190}
N 440 230 470 230 {lab=net192}
N 320 260 320 340 {lab=net184}
N 170 270 320 270 {lab=net184}
N 170 270 170 320 {lab=net184}
N 170 320 190 320 {lab=net184}
N 170 320 170 450 {lab=net184}
N 170 450 710 450 {lab=net184}
N 710 370 710 450 {lab=net184}
N 710 370 740 370 {lab=net184}
N 250 320 250 370 {lab=net185}
N 250 370 280 370 {lab=net185}
N 250 370 250 420 {lab=net185}
N 830 220 850 220 {lab=net185}
N 400 260 400 340 {lab=net191}
N 490 290 490 330 {lab=net191}
N 400 290 490 290 {lab=net191}
N 490 290 540 290 {lab=net191}
N 540 290 540 370 {lab=net191}
N 540 370 580 370 {lab=net191}
N 490 370 490 390 {lab=net182}
N 440 370 490 370 {lab=net182}
N 620 140 620 340 {lab=net187}
N 660 110 740 110 {lab=net187}
N 660 110 660 160 {lab=net187}
N 620 160 660 160 {lab=net187}
N 780 140 780 340 {lab=net186}
N 780 200 820 200 {lab=net186}
N 820 110 820 200 {lab=net186}
N 820 110 840 110 {lab=net186}
N 880 140 880 150 {lab=Vout}
N 880 150 1100 150 {lab=Vout}
N 910 150 910 220 {lab=Vout}
N 930 150 930 180 {lab=Vout}
N 1000 150 1000 180 {lab=Vout}
N 1060 150 1060 180 {lab=Vout}
N 930 240 930 340 {lab=net189}
N 930 310 1000 310 {lab=net189}
N 1000 310 1000 340 {lab=net189}
N 900 310 930 310 {lab=net189}
N 900 310 900 480 {lab=net189}
N 140 480 900 480 {lab=net189}
N 140 230 140 480 {lab=net189}
N 140 230 280 230 {lab=net189}
N 80 240 80 260 {lab=VSS}
N 320 370 320 400 {lab=VSS}
N 320 400 320 420 {lab=VSS}
N 400 370 400 400 {lab=VSS}
N 400 400 400 420 {lab=VSS}
N 620 370 620 400 {lab=VSS}
N 620 400 620 420 {lab=VSS}
N 780 370 780 400 {lab=VSS}
N 780 400 780 420 {lab=VSS}
N 1000 240 1000 260 {lab=VSS}
N 1060 240 1060 260 {lab=VSS}
N 930 400 930 420 {lab=VSS}
N 1000 400 1000 420 {lab=VSS}
N 780 420 840 420 {lab=VSS}
C {n2s_iopin.sym} 50 60 0 0 {name=n2s_p1 lab=VDD}
C {n2s_opin.sym} 1100 150 0 1 {name=n2s_p2 lab=Vout}
C {n2s_iopin.sym} 840 420 0 1 {name=n2s_p3 lab=VSS}
C {n2s_pmos4.sym} 120 80 0 1 {name=M1 disp=M1 model=pmos}
C {n2s_isrc.sym} 60 180 0 0 {name=I1 disp=I1 value=""}
C {n2s_pmos4.sym} 320 80 0 0 {name=M6 disp=M6 model=pmos}
C {n2s_pmos4.sym} 280 200 0 0 {name=M7 disp=M7 model=pmos}
C {n2s_pmos4.sym} 440 200 0 1 {name=M4 disp=M4 model=pmos}
C {n2s_nmos4.sym} 280 340 0 0 {name=M8 disp=M8 model=nmos}
C {n2s_res_h.sym} 250 310 0 1 {name=Re2 disp=Re2 value=""}
C {n2s_nmos4.sym} 440 340 0 1 {name=M5 disp=M5 model=nmos}
C {n2s_res_v.sym} 480 330 0 0 {name=Re1 disp=Re1 value=""}
C {n2s_pmos4.sym} 660 80 0 1 {name=M2 disp=M2 model=pmos}
C {n2s_nmos4.sym} 580 340 0 0 {name=M3 disp=M3 model=nmos}
C {n2s_pmos4.sym} 740 80 0 0 {name=M10 disp=M10 model=pmos}
C {n2s_nmos4.sym} 740 340 0 0 {name=M9 disp=M9 model=nmos}
C {n2s_pmos4.sym} 840 80 0 0 {name=M11 disp=M11 model=pmos}
C {n2s_cap_h.sym} 850 210 0 0 {name=CM disp=CM value=""}
C {n2s_res_v.sym} 940 240 2 0 {name=RFB1 disp=RFB1 value=""}
C {n2s_res_v.sym} 940 400 2 0 {name=RFB2 disp=RFB2 value=""}
C {n2s_cap_v.sym} 990 340 0 0 {name=CF disp=CF value=""}
C {n2s_res_v.sym} 990 180 0 0 {name=RL disp=RL value=""}
C {n2s_cap_v.sym} 1050 180 0 0 {name=CL disp=CL value=""}
C {n2s_vdd.sym} 500 60 0 0 {name=n2s_v4 lab=VDD}
C {n2s_lab_pin.sym} 470 230 0 0 {name=n2s_l5 lab=net192}
C {n2s_lab_pin.sym} 250 420 0 0 {name=n2s_l6 lab=net185}
C {n2s_lab_pin.sym} 830 220 0 1 {name=n2s_l7 lab=net185}
C {n2s_gnd.sym} 80 260 0 0 {name=n2s_g8 lab=VSS}
C {n2s_gnd.sym} 320 420 0 0 {name=n2s_g9 lab=VSS}
C {n2s_gnd.sym} 400 420 0 0 {name=n2s_g10 lab=VSS}
C {n2s_gnd.sym} 620 420 0 0 {name=n2s_g11 lab=VSS}
C {n2s_gnd.sym} 780 420 0 0 {name=n2s_g12 lab=VSS}
C {n2s_gnd.sym} 1000 260 0 0 {name=n2s_g13 lab=VSS}
C {n2s_gnd.sym} 1060 260 0 0 {name=n2s_g14 lab=VSS}
C {n2s_gnd.sym} 930 420 0 0 {name=n2s_g15 lab=VSS}
C {n2s_gnd.sym} 1000 420 0 0 {name=n2s_g16 lab=VSS}
