v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1920 70 1920 80 {lab=VDD}
N 1620 70 1620 80 {lab=VDD}
N 2220 620 2220 630 {lab=VSS}
N 1920 860 1920 870 {lab=VSS}
N 2520 620 2520 630 {lab=VSS}
N 50 600 90 600 {lab=Vref}
N 150 620 190 620 {lab=VDD}
N 190 610 190 620 {lab=VDD}
N 650 590 650 600 {lab=VDD}
N 650 600 690 600 {lab=VDD}
N 150 580 170 580 {lab=net53}
N 170 560 170 580 {lab=net53}
N 170 560 380 560 {lab=net53}
N 380 580 390 580 {lab=net53}
N 380 560 380 580 {lab=net53}
N 380 350 380 560 {lab=net53}
N 380 350 390 350 {lab=net53}
N 750 350 1290 350 {lab=net56}
N 80 620 90 620 {lab=net51}
N 80 620 80 1070 {lab=net51}
N 80 1070 990 1070 {lab=net51}
N 80 580 90 580 {lab=net50}
N 80 540 80 580 {lab=net50}
N 80 540 660 540 {lab=net50}
N 750 580 760 580 {lab=net50}
N 760 540 760 580 {lab=net50}
N 660 540 760 540 {lab=net50}
N 660 110 660 540 {lab=net50}
N 660 110 1580 110 {lab=net50}
N 1920 700 1920 800 {lab=net54}
N 1920 700 1930 700 {lab=net54}
N 1920 620 1920 700 {lab=net54}
N 450 580 620 580 {lab=net49}
N 620 550 620 580 {lab=net49}
N 620 550 680 550 {lab=net49}
N 680 350 680 550 {lab=net49}
N 680 550 680 580 {lab=net49}
N 680 580 690 580 {lab=net49}
N 450 350 640 350 {lab=net49}
N 640 350 680 350 {lab=net49}
N 680 350 690 350 {lab=net49}
N 640 20 640 350 {lab=net49}
N 640 20 1970 20 {lab=net49}
N 1970 20 1970 110 {lab=net49}
N 1960 110 1970 110 {lab=net49}
N 1920 140 1920 150 {lab=Vout}
N 1920 550 1920 560 {lab=Vout}
N 1920 550 2220 550 {lab=Vout}
N 1920 150 1920 550 {lab=Vout}
N 1050 1070 1400 1070 {lab=Vout}
N 1400 350 1400 1070 {lab=Vout}
N 2220 550 2220 560 {lab=Vout}
N 1620 140 1620 150 {lab=Vout}
N 2520 540 2520 550 {lab=Vout}
N 2520 540 2560 540 {lab=Vout}
N 2220 550 2520 550 {lab=Vout}
N 2520 550 2520 560 {lab=Vout}
N 1620 150 1920 150 {lab=Vout}
N 1350 350 1400 350 {lab=Vout}
N 1400 350 1620 350 {lab=Vout}
N 1620 150 1620 350 {lab=Vout}
N 150 600 160 600 {lab=net54}
C {n2s_iopin.sym} 2560 540 0 1 {name=n2s_p1 lab=Vout}
C {n2s_iopin.sym} 50 600 0 0 {name=n2s_p2 lab=Vref}
C {n2s_iopin.sym} 20 20 0 0 {name=n2s_p3 lab=VDD}
C {n2s_iopin.sym} 20 50 0 0 {name=n2s_p4 lab=VSS}
C {n2s_pmos3.sym} 1960 80 0 1 {name=Mp1 disp=Mp1 model=pmos body=VDD}
C {n2s_pmos3.sym} 1580 80 0 0 {name=Mp2 disp=Mp2 model=pmos body=VDD}
C {n2s_sub6.sym} 90 560 0 0 {name=XU1 disp=XU1 model=opamp_6}
C {n2s_sub2.sym} 450 560 0 1 {name=XGmf disp=XGmf model=opamp_2}
C {n2s_isrc.sym} 2200 560 0 0 {name=Il disp=Il value=""}
C {n2s_cap_h.sym} 690 340 0 0 {name=C1 disp=C1 value=""}
C {n2s_res_v.sym} 1910 800 0 0 {name=Rf2 disp=Rf2 value=""}
C {n2s_res_v.sym} 1910 560 0 0 {name=Rf1 disp=Rf1 value=""}
C {n2s_res_h.sym} 1290 340 0 0 {name=R3 disp=R3 value=""}
C {n2s_cap_v.sym} 2510 560 0 0 {name=Cp disp=Cp value=""}
C {n2s_cap_h.sym} 390 340 0 0 {name=Cq disp=Cq value=""}
C {n2s_cap_h.sym} 990 1060 0 0 {name=Cc disp=Cc value=""}
C {n2s_sub3.sym} 690 560 0 0 {name=XU2 disp=XU2 model=opamp_3}
C {n2s_vdd.sym} 1920 70 0 0 {name=n2s_v5 lab=VDD}
C {n2s_vdd.sym} 1620 70 0 0 {name=n2s_v6 lab=VDD}
C {n2s_vdd.sym} 190 610 0 0 {name=n2s_v7 lab=VDD}
C {n2s_gnd.sym} 2220 630 0 0 {name=n2s_g8 lab=VSS}
C {n2s_gnd.sym} 1920 870 0 0 {name=n2s_g9 lab=VSS}
C {n2s_gnd.sym} 2520 630 0 0 {name=n2s_g10 lab=VSS}
C {n2s_vdd.sym} 650 590 0 0 {name=n2s_v11 lab=VDD}
C {n2s_lab_pin.sym} 1930 700 0 0 {name=n2s_l12 lab=net54}
C {n2s_lab_pin.sym} 160 600 0 0 {name=n2s_l13 lab=net54}
