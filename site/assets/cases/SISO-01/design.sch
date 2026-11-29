v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 110 120 120 {lab=Vdd}
N 340 110 340 120 {lab=Vdd}
N 760 210 760 220 {lab=Vdd}
N 650 110 650 120 {lab=Vdd}
N 530 110 530 120 {lab=Vdd}
N 120 380 120 390 {lab=Vss}
N 760 380 760 390 {lab=Vss}
N 340 380 340 390 {lab=Vss}
N 530 380 530 390 {lab=Vss}
N 650 380 650 390 {lab=Vss}
N 760 290 760 320 {lab=Vout}
N 760 290 770 290 {lab=Vout}
N 770 250 770 290 {lab=Vout}
N 760 280 760 290 {lab=Vout}
N 760 250 770 250 {lab=Vout}
N 770 250 780 250 {lab=Vout}
N 90 250 200 250 {lab=Vin}
N 650 310 650 320 {lab=net34}
N 700 350 720 350 {lab=net34}
N 690 350 700 350 {lab=net34}
N 700 310 700 350 {lab=net34}
N 650 310 700 310 {lab=net34}
N 650 180 650 310 {lab=net34}
N 530 240 530 250 {lab=net35}
N 530 240 540 240 {lab=net35}
N 540 240 540 250 {lab=net35}
N 540 250 720 250 {lab=net35}
N 530 180 530 240 {lab=net35}
N 470 250 530 250 {lab=net35}
N 530 250 530 320 {lab=net35}
N 340 310 340 320 {lab=net31}
N 340 310 390 310 {lab=net31}
N 380 350 390 350 {lab=net31}
N 340 180 340 250 {lab=net31}
N 340 250 390 250 {lab=net31}
N 260 250 340 250 {lab=net31}
N 390 350 490 350 {lab=net31}
N 390 250 410 250 {lab=net31}
N 390 310 390 350 {lab=net31}
N 390 250 390 310 {lab=net31}
N 120 270 120 320 {lab=net30}
N 40 270 120 270 {lab=net30}
N 40 190 40 270 {lab=net30}
N 40 190 120 190 {lab=net30}
N 120 190 170 190 {lab=net30}
N 170 150 170 190 {lab=net30}
N 120 180 120 190 {lab=net30}
N 580 150 610 150 {lab=net30}
N 570 150 580 150 {lab=net30}
N 580 60 580 150 {lab=net30}
N 290 60 580 60 {lab=net30}
N 290 60 290 150 {lab=net30}
N 290 150 300 150 {lab=net30}
N 170 150 290 150 {lab=net30}
N 160 150 170 150 {lab=net30}
C {n2s_iopin.sym} 90 250 0 0 {name=n2s_p1 lab=Vin}
C {n2s_iopin.sym} 780 250 0 1 {name=n2s_p2 lab=Vout}
C {n2s_iopin.sym} 10 60 0 0 {name=n2s_p3 lab=Vdd}
C {n2s_iopin.sym} 10 90 0 0 {name=n2s_p4 lab=Vss}
C {n2s_isrc.sym} 100 320 0 0 {name=Ibias disp=Ibias value=""}
C {n2s_pmos3.sym} 300 120 0 0 {name=M5 disp=M5 model=pmos body=Vdd}
C {n2s_nmos3.sym} 720 320 0 0 {name=M9 disp=M9 model=nmos body=Vss}
C {n2s_nmos3.sym} 380 320 0 1 {name=M1 disp=M1 model=nmos body=Vss}
C {n2s_nmos3.sym} 490 320 0 0 {name=M2223333 disp=M2223333 model=nmos body=Vss}
C {n2s_nmos4.sym} 720 220 0 0 {name=M3 disp=M3 model=nmos}
C {n2s_nmos3.sym} 690 320 0 1 {name=M8 disp=M8 model=nmos body=Vss}
C {n2s_pmos3.sym} 610 120 0 0 {name=M7 disp=M7 model=pmos body=Vdd}
C {n2s_pmos3.sym} 570 120 0 1 {name=M6 disp=M6 model=pmos body=Vdd}
C {n2s_res_h.sym} 470 240 0 1 {name=R2 disp=R2 value=""}
C {n2s_res_h.sym} 200 240 0 0 {name=R1 disp=R1 value=""}
C {n2s_pmos3.sym} 160 120 0 1 {name=M4 disp=M4 model=pmos body=Vdd}
C {n2s_gnd.sym} 120 390 0 0 {name=n2s_g5 lab=Vss}
C {n2s_vdd.sym} 340 110 0 0 {name=n2s_v6 lab=Vdd}
C {n2s_gnd.sym} 760 390 0 0 {name=n2s_g7 lab=Vss}
C {n2s_gnd.sym} 340 390 0 0 {name=n2s_g8 lab=Vss}
C {n2s_gnd.sym} 530 390 0 0 {name=n2s_g9 lab=Vss}
C {n2s_vdd.sym} 760 210 0 0 {name=n2s_v10 lab=Vdd}
C {n2s_gnd.sym} 650 390 0 0 {name=n2s_g11 lab=Vss}
C {n2s_vdd.sym} 650 110 0 0 {name=n2s_v12 lab=Vdd}
C {n2s_vdd.sym} 530 110 0 0 {name=n2s_v13 lab=Vdd}
C {n2s_vdd.sym} 120 110 0 0 {name=n2s_v14 lab=Vdd}
