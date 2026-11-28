v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 130 110 130 120 {lab=Vdd}
N 350 110 350 120 {lab=Vdd}
N 830 210 830 220 {lab=Vdd}
N 690 110 690 120 {lab=Vdd}
N 570 110 570 120 {lab=Vdd}
N 130 380 130 390 {lab=Vss}
N 830 380 830 390 {lab=Vss}
N 350 380 350 390 {lab=Vss}
N 570 380 570 390 {lab=Vss}
N 690 380 690 390 {lab=Vss}
N 570 310 570 320 {lab=net35}
N 780 250 790 250 {lab=net35}
N 570 180 570 190 {lab=net35}
N 480 250 490 250 {lab=net35}
N 830 290 830 320 {lab=Vout}
N 830 290 840 290 {lab=Vout}
N 840 250 840 290 {lab=Vout}
N 830 280 830 290 {lab=Vout}
N 830 250 840 250 {lab=Vout}
N 840 250 850 250 {lab=Vout}
N 100 250 210 250 {lab=Vin}
N 690 310 690 320 {lab=net34}
N 740 350 790 350 {lab=net34}
N 730 350 740 350 {lab=net34}
N 740 310 740 350 {lab=net34}
N 690 310 740 310 {lab=net34}
N 690 180 690 310 {lab=net34}
N 350 310 350 320 {lab=net31}
N 350 310 400 310 {lab=net31}
N 390 350 400 350 {lab=net31}
N 350 180 350 250 {lab=net31}
N 350 250 400 250 {lab=net31}
N 270 250 350 250 {lab=net31}
N 400 350 530 350 {lab=net31}
N 400 250 420 250 {lab=net31}
N 400 310 400 350 {lab=net31}
N 400 250 400 310 {lab=net31}
N 130 270 130 320 {lab=net30}
N 50 270 130 270 {lab=net30}
N 50 190 50 270 {lab=net30}
N 50 190 130 190 {lab=net30}
N 130 190 180 190 {lab=net30}
N 180 150 180 190 {lab=net30}
N 130 180 130 190 {lab=net30}
N 620 150 650 150 {lab=net30}
N 610 150 620 150 {lab=net30}
N 620 60 620 150 {lab=net30}
N 300 60 620 60 {lab=net30}
N 300 60 300 150 {lab=net30}
N 300 150 310 150 {lab=net30}
N 180 150 300 150 {lab=net30}
N 170 150 180 150 {lab=net30}
C {n2s_iopin.sym} 100 250 0 0 {name=n2s_p1 lab=Vin}
C {n2s_iopin.sym} 850 250 0 1 {name=n2s_p2 lab=Vout}
C {n2s_iopin.sym} 20 60 0 0 {name=n2s_p3 lab=Vdd}
C {n2s_iopin.sym} 20 90 0 0 {name=n2s_p4 lab=Vss}
C {n2s_isrc.sym} 110 320 0 0 {name=Ibias disp=Ibias value=""}
C {n2s_pmos3.sym} 310 120 0 0 {name=M5 disp=M5 model=pmos body=Vdd}
C {n2s_nmos3.sym} 790 320 0 0 {name=M9 disp=M9 model=nmos body=Vss}
C {n2s_nmos3.sym} 390 320 0 1 {name=M1 disp=M1 model=nmos body=Vss}
C {n2s_nmos3.sym} 530 320 0 0 {name=M2223333 disp=M2223333 model=nmos body=Vss}
C {n2s_nmos4.sym} 790 220 0 0 {name=M3 disp=M3 model=nmos}
C {n2s_nmos3.sym} 730 320 0 1 {name=M8 disp=M8 model=nmos body=Vss}
C {n2s_pmos3.sym} 650 120 0 0 {name=M7 disp=M7 model=pmos body=Vdd}
C {n2s_pmos3.sym} 610 120 0 1 {name=M6 disp=M6 model=pmos body=Vdd}
C {n2s_res_h.sym} 480 240 0 1 {name=R2 disp=R2 value=""}
C {n2s_res_h.sym} 210 240 0 0 {name=R1 disp=R1 value=""}
C {n2s_pmos3.sym} 170 120 0 1 {name=M4 disp=M4 model=pmos body=Vdd}
C {n2s_gnd.sym} 130 390 0 0 {name=n2s_g5 lab=Vss}
C {n2s_vdd.sym} 350 110 0 0 {name=n2s_v6 lab=Vdd}
C {n2s_gnd.sym} 830 390 0 0 {name=n2s_g7 lab=Vss}
C {n2s_gnd.sym} 350 390 0 0 {name=n2s_g8 lab=Vss}
C {n2s_gnd.sym} 570 390 0 0 {name=n2s_g9 lab=Vss}
C {n2s_vdd.sym} 830 210 0 0 {name=n2s_v10 lab=Vdd}
C {n2s_gnd.sym} 690 390 0 0 {name=n2s_g11 lab=Vss}
C {n2s_vdd.sym} 690 110 0 0 {name=n2s_v12 lab=Vdd}
C {n2s_vdd.sym} 570 110 0 0 {name=n2s_v13 lab=Vdd}
C {n2s_vdd.sym} 130 110 0 0 {name=n2s_v14 lab=Vdd}
C {n2s_lab_pin.sym} 570 310 0 0 {name=n2s_l15 lab=net35}
C {n2s_lab_pin.sym} 780 250 0 1 {name=n2s_l16 lab=net35}
C {n2s_lab_pin.sym} 570 190 0 0 {name=n2s_l17 lab=net35}
C {n2s_lab_pin.sym} 490 250 0 0 {name=n2s_l18 lab=net35}
