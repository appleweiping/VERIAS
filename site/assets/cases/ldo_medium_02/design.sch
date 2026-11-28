v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 630 560 630 570 {lab=VSS}
N 750 560 750 570 {lab=VSS}
N 380 560 380 570 {lab=VSS}
N 1070 560 1070 570 {lab=VSS}
N 840 480 840 490 {lab=VSS}
N 1070 200 1070 210 {lab=Vou}
N 1070 490 1070 500 {lab=Vou}
N 670 330 680 330 {lab=Vou}
N 1470 250 1480 250 {lab=Vou}
N 840 200 840 210 {lab=net13}
N 1000 330 1010 330 {lab=net13}
N 1320 250 1330 250 {lab=net13}
N 840 290 840 300 {lab=net13}
N 750 130 750 140 {lab=net1}
N 550 130 550 140 {lab=net1}
N 540 170 550 170 {lab=net1}
N 750 170 760 170 {lab=net1}
N 460 130 460 140 {lab=net1}
N 460 170 470 170 {lab=net1}
N 1070 170 1080 170 {lab=net1}
N 840 130 840 140 {lab=net1}
N 830 170 840 170 {lab=net1}
N 270 130 270 140 {lab=net1}
N 260 170 270 170 {lab=net1}
N 500 330 510 330 {lab=net24}
N 930 330 940 330 {lab=net24}
N 840 410 840 420 {lab=net24}
N 840 360 840 370 {lab=net24}
N 750 200 750 210 {lab=net4}
N 880 170 890 170 {lab=net4}
N 750 490 750 500 {lab=net4}
N 550 200 550 210 {lab=net4}
N 590 170 600 170 {lab=net4}
N 630 290 630 300 {lab=net4}
N 620 330 630 330 {lab=net4}
N 1070 120 1070 140 {lab=net1}
N 1020 530 1020 580 {lab=Vbias}
N 1020 530 1030 530 {lab=Vbias}
N 670 530 680 530 {lab=Vhias}
N 680 530 680 600 {lab=Vhias}
N 1390 250 1410 250 {lab=net46}
N 220 530 340 530 {lab=Vrias}
N 700 530 710 530 {lab=net28}
N 700 490 700 530 {lab=net28}
N 630 490 700 490 {lab=net28}
N 630 360 630 490 {lab=net28}
N 630 490 630 500 {lab=net28}
N 270 210 270 300 {lab=net2}
N 270 210 320 210 {lab=net2}
N 320 170 320 210 {lab=net2}
N 270 200 270 210 {lab=net2}
N 320 170 420 170 {lab=net2}
N 310 170 320 170 {lab=net2}
N 270 370 280 370 {lab=net29}
N 270 360 270 370 {lab=net29}
N 280 330 280 370 {lab=net29}
N 270 330 280 330 {lab=net29}
N 280 370 450 370 {lab=net29}
N 460 360 460 370 {lab=net29}
N 450 330 460 330 {lab=net29}
N 450 330 450 370 {lab=net29}
N 450 370 460 370 {lab=net29}
N 380 490 380 500 {lab=net29}
N 380 490 460 490 {lab=net29}
N 460 370 460 490 {lab=net29}
N 700 170 710 170 {lab=net25}
N 700 100 700 170 {lab=net25}
N 220 100 700 100 {lab=net25}
N 220 100 220 330 {lab=net25}
N 220 330 230 330 {lab=net25}
N 460 230 460 300 {lab=net10}
N 1000 170 1030 170 {lab=net10}
N 1000 170 1000 230 {lab=net10}
N 460 230 1000 230 {lab=net10}
N 460 200 460 230 {lab=net10}
C {n2s_iopin.sym} 1020 580 0 0 {name=n2s_p1 lab=Vbias}
C {n2s_iopin.sym} 680 600 0 0 {name=n2s_p2 lab=Vhias}
C {n2s_iopin.sym} 220 530 0 0 {name=n2s_p3 lab=Vrias}
C {n2s_iopin.sym} 1070 120 0 0 {name=n2s_p4 lab=net1}
C {n2s_iopin.sym} 190 100 0 0 {name=n2s_p5 lab=VSS}
C {n2s_pmos4.sym} 710 140 0 0 {name=Ma1_1 disp=Ma1_1 model=pmos}
C {n2s_nmos4.sym} 500 300 0 1 {name=Ma2 disp=Ma2 model=nmos}
C {n2s_nmos4.sym} 230 300 0 0 {name=Ma1_2 disp=Ma1_2 model=nmos}
C {n2s_pmos4.sym} 420 140 0 0 {name=Ma4 disp=Ma4 model=pmos}
C {n2s_pmos4.sym} 1030 140 0 0 {name=Ms disp=Ms model=pmos}
C {n2s_nmos3.sym} 670 500 0 1 {name=Mp4 disp=Mp4 model=nmos body=VSS}
C {n2s_pmos4.sym} 880 140 0 1 {name=Mp disp=Mp model=pmos}
C {n2s_nmos3.sym} 710 500 0 0 {name=Mys disp=Mys model=nmos body=VSS}
C {n2s_pmos4.sym} 310 140 0 1 {name=Ma3 disp=Ma3 model=pmos}
C {n2s_pmos4.sym} 590 140 0 1 {name=Mp2 disp=Mp2 model=pmos}
C {n2s_nmos3.sym} 340 500 0 0 {name=Mas disp=Mas model=nmos body=VSS}
C {n2s_cap_h.sym} 1000 320 0 1 {name=C disp=C value=""}
C {n2s_nmos3.sym} 1030 500 0 0 {name=Ma7 disp=Ma7 model=nmos body=VSS}
C {n2s_res_h.sym} 1390 240 0 1 {name=Rc disp=Rc value=""}
C {n2s_res_v.sym} 830 420 0 0 {name=Rp2 disp=Rp2 value=""}
C {n2s_res_v.sym} 830 300 0 0 {name=Rp1 disp=Rp1 value=""}
C {n2s_pmos4.sym} 670 300 0 1 {name=Mna disp=Mna model=pmos}
C {n2s_cap_h.sym} 1470 240 0 1 {name=Cc disp=Cc value=""}
C {n2s_gnd.sym} 630 570 0 0 {name=n2s_g6 lab=VSS}
C {n2s_gnd.sym} 750 570 0 0 {name=n2s_g7 lab=VSS}
C {n2s_gnd.sym} 380 570 0 0 {name=n2s_g8 lab=VSS}
C {n2s_gnd.sym} 1070 570 0 0 {name=n2s_g9 lab=VSS}
C {n2s_gnd.sym} 840 490 0 0 {name=n2s_g10 lab=VSS}
C {n2s_lab_pin.sym} 1070 210 0 0 {name=n2s_l11 lab=Vou}
C {n2s_lab_pin.sym} 1070 490 0 0 {name=n2s_l12 lab=Vou}
C {n2s_lab_pin.sym} 680 330 0 0 {name=n2s_l13 lab=Vou}
C {n2s_lab_pin.sym} 1480 250 0 0 {name=n2s_l14 lab=Vou}
C {n2s_lab_pin.sym} 750 130 0 0 {name=n2s_l15 lab=net1}
C {n2s_lab_pin.sym} 760 170 0 0 {name=n2s_l16 lab=net1}
C {n2s_lab_pin.sym} 460 130 0 0 {name=n2s_l17 lab=net1}
C {n2s_lab_pin.sym} 470 170 0 0 {name=n2s_l18 lab=net1}
C {n2s_lab_pin.sym} 1080 170 0 0 {name=n2s_l19 lab=net1}
C {n2s_lab_pin.sym} 840 130 0 0 {name=n2s_l20 lab=net1}
C {n2s_lab_pin.sym} 830 170 0 1 {name=n2s_l21 lab=net1}
C {n2s_lab_pin.sym} 270 130 0 0 {name=n2s_l22 lab=net1}
C {n2s_lab_pin.sym} 260 170 0 1 {name=n2s_l23 lab=net1}
C {n2s_lab_pin.sym} 550 130 0 0 {name=n2s_l24 lab=net1}
C {n2s_lab_pin.sym} 540 170 0 1 {name=n2s_l25 lab=net1}
C {n2s_lab_pin.sym} 840 210 0 0 {name=n2s_l26 lab=net13}
C {n2s_lab_pin.sym} 1010 330 0 0 {name=n2s_l27 lab=net13}
C {n2s_lab_pin.sym} 1320 250 0 1 {name=n2s_l28 lab=net13}
C {n2s_lab_pin.sym} 840 290 0 0 {name=n2s_l29 lab=net13}
C {n2s_lab_pin.sym} 510 330 0 0 {name=n2s_l30 lab=net24}
C {n2s_lab_pin.sym} 930 330 0 1 {name=n2s_l31 lab=net24}
C {n2s_lab_pin.sym} 840 410 0 0 {name=n2s_l32 lab=net24}
C {n2s_lab_pin.sym} 840 370 0 0 {name=n2s_l33 lab=net24}
C {n2s_lab_pin.sym} 750 210 0 0 {name=n2s_l34 lab=net4}
C {n2s_lab_pin.sym} 890 170 0 0 {name=n2s_l35 lab=net4}
C {n2s_lab_pin.sym} 750 490 0 0 {name=n2s_l36 lab=net4}
C {n2s_lab_pin.sym} 550 210 0 0 {name=n2s_l37 lab=net4}
C {n2s_lab_pin.sym} 600 170 0 0 {name=n2s_l38 lab=net4}
C {n2s_lab_pin.sym} 630 290 0 0 {name=n2s_l39 lab=net4}
C {n2s_lab_pin.sym} 620 330 0 1 {name=n2s_l40 lab=net4}
