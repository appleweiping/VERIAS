v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 980 110 980 120 {lab=VDD}
N 920 110 920 120 {lab=VDD}
N 170 340 180 340 {lab=VDD}
N 480 320 490 320 {lab=VDD}
N 1080 340 1080 350 {lab=VSS}
N 980 460 980 470 {lab=VSS}
N 1150 340 1150 350 {lab=VSS}
N 980 180 980 190 {lab=Vout}
N 920 180 920 190 {lab=Vout}
N 1080 270 1080 280 {lab=Vout}
N 980 270 980 280 {lab=Vout}
N 850 230 860 230 {lab=Vout}
N 740 510 750 510 {lab=Vout}
N 1020 150 1030 150 {lab=net49}
N 350 300 360 300 {lab=net49}
N 480 230 490 230 {lab=net49}
N 350 230 360 230 {lab=net49}
N 480 300 490 300 {lab=net49}
N 870 150 880 150 {lab=net50}
N 100 300 110 300 {lab=net50}
N 550 300 560 300 {lab=net50}
N 100 340 110 340 {lab=net51}
N 670 510 680 510 {lab=net51}
N 170 300 180 300 {lab=net53}
N 280 300 290 300 {lab=net53}
N 280 230 290 230 {lab=net53}
N 170 320 180 320 {lab=net54}
N 980 390 980 400 {lab=net54}
N 980 340 980 350 {lab=net54}
N 550 230 560 230 {lab=net56}
N 780 230 790 230 {lab=net56}
N 70 320 110 320 {lab=Vref}
N 1150 260 1150 280 {lab=Vout}
N 1150 260 1170 260 {lab=Vout}
C {n2s_iopin.sym} 1170 260 0 1 {name=n2s_p1 lab=Vout}
C {n2s_iopin.sym} 70 320 0 0 {name=n2s_p2 lab=Vref}
C {n2s_iopin.sym} 40 110 0 0 {name=n2s_p3 lab=VDD}
C {n2s_iopin.sym} 40 140 0 0 {name=n2s_p4 lab=VSS}
C {n2s_pmos3.sym} 1020 120 0 1 {name=Mp1 disp=Mp1 model=pmos body=VDD}
C {n2s_pmos3.sym} 880 120 0 0 {name=Mp2 disp=Mp2 model=pmos body=VDD}
C {n2s_sub6.sym} 110 280 0 0 {name=XU1 disp=XU1 model=opamp_6}
C {n2s_sub2.sym} 350 280 0 1 {name=XGmf disp=XGmf model=opamp_2}
C {n2s_isrc.sym} 1060 280 0 0 {name=Il disp=Il value=""}
C {n2s_cap_h.sym} 490 220 0 0 {name=C1 disp=C1 value=""}
C {n2s_res_v.sym} 970 400 0 0 {name=Rf2 disp=Rf2 value=""}
C {n2s_res_v.sym} 970 280 0 0 {name=Rf1 disp=Rf1 value=""}
C {n2s_res_h.sym} 790 220 0 0 {name=R3 disp=R3 value=""}
C {n2s_cap_v.sym} 1140 280 0 0 {name=Cp disp=Cp value=""}
C {n2s_cap_h.sym} 290 220 0 0 {name=Cq disp=Cq value=""}
C {n2s_cap_h.sym} 680 500 0 0 {name=Cc disp=Cc value=""}
C {n2s_sub3.sym} 490 280 0 0 {name=XU2 disp=XU2 model=opamp_3}
C {n2s_lab_pin.sym} 980 110 0 0 {name=n2s_l5 lab=VDD}
C {n2s_lab_pin.sym} 920 110 0 0 {name=n2s_l6 lab=VDD}
C {n2s_lab_pin.sym} 180 340 0 0 {name=n2s_l7 lab=VDD}
C {n2s_lab_pin.sym} 1080 350 0 0 {name=n2s_l8 lab=VSS}
C {n2s_lab_pin.sym} 980 470 0 0 {name=n2s_l9 lab=VSS}
C {n2s_lab_pin.sym} 1150 350 0 0 {name=n2s_l10 lab=VSS}
C {n2s_lab_pin.sym} 480 320 0 1 {name=n2s_l11 lab=VDD}
C {n2s_lab_pin.sym} 980 190 0 0 {name=n2s_l12 lab=Vout}
C {n2s_lab_pin.sym} 920 190 0 0 {name=n2s_l13 lab=Vout}
C {n2s_lab_pin.sym} 1080 270 0 0 {name=n2s_l14 lab=Vout}
C {n2s_lab_pin.sym} 980 270 0 0 {name=n2s_l15 lab=Vout}
C {n2s_lab_pin.sym} 860 230 0 0 {name=n2s_l16 lab=Vout}
C {n2s_lab_pin.sym} 750 510 0 0 {name=n2s_l17 lab=Vout}
C {n2s_lab_pin.sym} 1030 150 0 0 {name=n2s_l18 lab=net49}
C {n2s_lab_pin.sym} 360 300 0 0 {name=n2s_l19 lab=net49}
C {n2s_lab_pin.sym} 480 230 0 1 {name=n2s_l20 lab=net49}
C {n2s_lab_pin.sym} 360 230 0 0 {name=n2s_l21 lab=net49}
C {n2s_lab_pin.sym} 480 300 0 1 {name=n2s_l22 lab=net49}
C {n2s_lab_pin.sym} 870 150 0 1 {name=n2s_l23 lab=net50}
C {n2s_lab_pin.sym} 100 300 0 1 {name=n2s_l24 lab=net50}
C {n2s_lab_pin.sym} 560 300 0 0 {name=n2s_l25 lab=net50}
C {n2s_lab_pin.sym} 100 340 0 1 {name=n2s_l26 lab=net51}
C {n2s_lab_pin.sym} 670 510 0 1 {name=n2s_l27 lab=net51}
C {n2s_lab_pin.sym} 180 300 0 0 {name=n2s_l28 lab=net53}
C {n2s_lab_pin.sym} 280 300 0 1 {name=n2s_l29 lab=net53}
C {n2s_lab_pin.sym} 280 230 0 1 {name=n2s_l30 lab=net53}
C {n2s_lab_pin.sym} 180 320 0 0 {name=n2s_l31 lab=net54}
C {n2s_lab_pin.sym} 980 390 0 0 {name=n2s_l32 lab=net54}
C {n2s_lab_pin.sym} 980 350 0 0 {name=n2s_l33 lab=net54}
C {n2s_lab_pin.sym} 560 230 0 0 {name=n2s_l34 lab=net56}
C {n2s_lab_pin.sym} 780 230 0 1 {name=n2s_l35 lab=net56}
