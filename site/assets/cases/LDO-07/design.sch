v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 330 40 330 100 {lab=VDD}
N 380 40 380 370 {lab=VDD}
N 330 130 380 130 {lab=VDD}
N 550 40 550 100 {lab=VDD}
N 510 40 510 130 {lab=VDD}
N 510 130 550 130 {lab=VDD}
N 350 280 380 280 {lab=VDD}
N 230 370 380 370 {lab=VDD}
N 700 490 700 540 {lab=VSS}
N 780 460 780 540 {lab=VSS}
N 860 460 860 540 {lab=VSS}
N 130 390 170 390 {lab=Vref}
N 590 130 620 130 {lab=net49}
N 620 130 620 410 {lab=net49}
N 620 190 650 190 {lab=net49}
N 350 300 620 300 {lab=net49}
N 470 410 620 410 {lab=net49}
N 500 410 500 470 {lab=net49}
N 470 470 500 470 {lab=net49}
N 80 130 290 130 {lab=net50}
N 80 130 80 410 {lab=net50}
N 80 300 290 300 {lab=net50}
N 80 410 170 410 {lab=net50}
N 120 370 170 370 {lab=net51}
N 230 410 410 410 {lab=net53}
N 390 410 390 470 {lab=net53}
N 390 470 410 470 {lab=net53}
N 700 360 700 430 {lab=net54}
N 230 390 700 390 {lab=net54}
N 710 190 750 190 {lab=net56}
N 120 240 120 310 {lab=Vout}
N 120 240 330 240 {lab=Vout}
N 330 160 330 240 {lab=Vout}
N 330 240 550 240 {lab=Vout}
N 550 160 550 240 {lab=Vout}
N 550 240 700 240 {lab=Vout}
N 700 240 700 300 {lab=Vout}
N 700 240 780 240 {lab=Vout}
N 780 240 780 400 {lab=Vout}
N 780 240 810 240 {lab=Vout}
N 810 190 810 240 {lab=Vout}
N 810 240 860 240 {lab=Vout}
N 860 240 860 400 {lab=Vout}
N 860 240 920 240 {lab=Vout}
N 330 40 380 40 {lab=VDD}
N 380 40 440 40 {lab=VDD}
N 440 40 510 40 {lab=VDD}
N 510 40 550 40 {lab=VDD}
N 700 540 780 540 {lab=VSS}
N 780 540 860 540 {lab=VSS}
C {n2s_iopin.sym} 250 40 0 0 {name=n2s_p1 lab=VDD}
C {n2s_iopin.sym} 650 540 0 0 {name=n2s_p2 lab=VSS}
C {n2s_opin.sym} 920 240 0 1 {name=n2s_p3 lab=Vout}
C {n2s_ipin.sym} 130 390 0 0 {name=n2s_p4 lab=Vref}
C {n2s_pmos4.sym} 590 100 0 1 {name=Mp1 disp=Mp1 model=pmos}
C {n2s_pmos4.sym} 290 100 0 0 {name=Mp2 disp=Mp2 model=pmos}
C {n2s_sub6.sym} 170 430 2 1 {name=XU1 disp=XU1 model=opamp_6}
C {n2s_sub2.sym} 470 390 0 1 {name=XGmf disp=XGmf model=opamp_2}
C {n2s_isrc.sym} 840 400 0 0 {name=Il disp=Il value=""}
C {n2s_cap_v.sym} 650 200 3 0 {name=C1 disp=C1 value=""}
C {n2s_res_v.sym} 690 430 0 0 {name=Rf2 disp=Rf2 value=""}
C {n2s_res_v.sym} 690 300 0 0 {name=Rf1 disp=Rf1 value=""}
C {n2s_res_v.sym} 750 200 3 0 {name=R3 disp=R3 value=""}
C {n2s_cap_v.sym} 770 400 0 0 {name=Cp disp=Cp value=""}
C {n2s_cap_v.sym} 410 480 3 0 {name=Cq disp=Cq value=""}
C {n2s_cap_v.sym} 130 370 2 0 {name=Cc disp=Cc value=""}
C {n2s_sub3.sym} 350 320 2 0 {name=XU2 disp=XU2 model=opamp_3}
C {n2s_vdd.sym} 440 40 0 0 {name=n2s_v5 lab=VDD}
C {n2s_gnd.sym} 780 540 0 0 {name=n2s_g6 lab=VSS}
