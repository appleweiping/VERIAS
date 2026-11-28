v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 580 110 580 120 {lab=VDD}
N 720 350 720 360 {lab=VDD}
N 300 110 300 120 {lab=VDD}
N 140 350 140 360 {lab=VDD}
N 720 780 720 790 {lab=VSS}
N 140 780 140 790 {lab=VSS}
N 440 780 440 790 {lab=VSS}
N 340 510 350 510 {lab=Vb1}
N 530 510 540 510 {lab=Vb1}
N 340 270 350 270 {lab=Vb2}
N 340 150 350 150 {lab=Vb3}
N 180 750 190 750 {lab=Vb4}
N 670 750 680 750 {lab=Vb4}
N 140 420 140 430 {lab=Vout1}
N 720 420 720 430 {lab=Vout2}
N 140 700 140 720 {lab=Vout1}
N 130 700 140 700 {lab=Vout1}
N 720 700 720 720 {lab=Vout2}
N 720 700 730 700 {lab=Vout2}
N 520 70 520 80 {lab=Vb3}
N 520 80 530 80 {lab=Vb3}
N 530 80 530 150 {lab=Vb3}
N 530 150 540 150 {lab=Vb3}
N 300 230 300 240 {lab=net10}
N 280 270 300 270 {lab=net10}
N 280 230 280 270 {lab=net10}
N 280 230 300 230 {lab=net10}
N 300 180 300 230 {lab=net10}
N 580 230 610 230 {lab=net11}
N 610 230 610 270 {lab=net11}
N 580 270 610 270 {lab=net11}
N 580 230 580 240 {lab=net11}
N 580 180 580 230 {lab=net11}
N 300 550 300 600 {lab=net20}
N 290 550 300 550 {lab=net20}
N 290 510 290 550 {lab=net20}
N 290 510 300 510 {lab=net20}
N 300 540 300 550 {lab=net20}
N 580 510 590 510 {lab=net21}
N 590 510 590 550 {lab=net21}
N 580 550 590 550 {lab=net21}
N 580 540 580 550 {lab=net21}
N 580 550 580 600 {lab=net21}
N 130 630 260 630 {lab=Vin1}
N 620 630 730 630 {lab=Vin2}
N 520 100 520 110 {lab=Vb2}
N 510 110 520 110 {lab=Vb2}
N 510 110 510 270 {lab=Vb2}
N 510 270 540 270 {lab=Vb2}
N 180 390 300 390 {lab=net14}
N 300 390 300 480 {lab=net14}
N 300 300 300 390 {lab=net14}
N 580 390 580 480 {lab=net15}
N 580 300 580 390 {lab=net15}
N 580 390 680 390 {lab=net15}
N 300 660 300 670 {lab=net24}
N 300 670 310 670 {lab=net24}
N 310 630 310 670 {lab=net24}
N 300 630 310 630 {lab=net24}
N 300 670 300 680 {lab=net24}
N 300 680 440 680 {lab=net24}
N 440 680 440 690 {lab=net24}
N 440 690 440 720 {lab=net24}
N 440 690 580 690 {lab=net24}
N 580 670 580 690 {lab=net24}
N 570 670 580 670 {lab=net24}
N 570 630 570 670 {lab=net24}
N 570 630 580 630 {lab=net24}
N 580 660 580 670 {lab=net24}
C {n2s_iopin.sym} 130 630 0 0 {name=n2s_p1 lab=Vin1}
C {n2s_iopin.sym} 730 630 0 1 {name=n2s_p2 lab=Vin2}
C {n2s_iopin.sym} 350 510 0 1 {name=n2s_p3 lab=Vb1}
C {n2s_iopin.sym} 520 100 0 0 {name=n2s_p4 lab=Vb2}
C {n2s_iopin.sym} 520 70 0 0 {name=n2s_p5 lab=Vb3}
C {n2s_iopin.sym} 190 750 0 1 {name=n2s_p6 lab=Vb4}
C {n2s_iopin.sym} 130 700 0 0 {name=n2s_p7 lab=Vout1}
C {n2s_iopin.sym} 730 700 0 1 {name=n2s_p8 lab=Vout2}
C {n2s_iopin.sym} 100 70 0 0 {name=n2s_p9 lab=VDD}
C {n2s_iopin.sym} 100 100 0 0 {name=n2s_p10 lab=VSS}
C {n2s_pmos4.sym} 540 240 0 0 {name=M6 disp=M6 model=pmos}
C {n2s_nmos3.sym} 680 720 0 0 {name=M12 disp=M12 model=nmos body=VSS}
C {n2s_nmos4.sym} 620 600 0 1 {name=M2 disp=M2 model=nmos}
C {n2s_pmos3.sym} 540 120 0 0 {name=Mg_1 disp=Mg_1 model=pmos body=VDD}
C {n2s_nmos3.sym} 180 720 0 1 {name=M11 disp=M11 model=nmos body=VSS}
C {n2s_pmos3.sym} 680 360 0 0 {name=M10 disp=M10 model=pmos body=VDD}
C {n2s_nmos4.sym} 540 480 0 0 {name=M4 disp=M4 model=nmos}
C {n2s_nmos4.sym} 340 480 0 1 {name=M3 disp=M3 model=nmos}
C {n2s_nmos4.sym} 260 600 0 0 {name=M1 disp=M1 model=nmos}
C {n2s_isrc.sym} 420 720 0 0 {name=Iss disp=Iss value=""}
C {n2s_pmos4.sym} 340 240 0 1 {name=M5 disp=M5 model=pmos}
C {n2s_pmos3.sym} 340 120 0 1 {name=M7 disp=M7 model=pmos body=VDD}
C {n2s_pmos3.sym} 180 360 0 1 {name=Mg_2 disp=Mg_2 model=pmos body=VDD}
C {n2s_gnd.sym} 720 790 0 0 {name=n2s_g11 lab=VSS}
C {n2s_vdd.sym} 580 110 0 0 {name=n2s_v12 lab=VDD}
C {n2s_gnd.sym} 140 790 0 0 {name=n2s_g13 lab=VSS}
C {n2s_vdd.sym} 720 350 0 0 {name=n2s_v14 lab=VDD}
C {n2s_gnd.sym} 440 790 0 0 {name=n2s_g15 lab=VSS}
C {n2s_vdd.sym} 300 110 0 0 {name=n2s_v16 lab=VDD}
C {n2s_vdd.sym} 140 350 0 0 {name=n2s_v17 lab=VDD}
C {n2s_lab_pin.sym} 530 510 0 1 {name=n2s_l18 lab=Vb1}
C {n2s_lab_pin.sym} 350 270 0 0 {name=n2s_l19 lab=Vb2}
C {n2s_lab_pin.sym} 350 150 0 0 {name=n2s_l20 lab=Vb3}
C {n2s_lab_pin.sym} 670 750 0 1 {name=n2s_l21 lab=Vb4}
C {n2s_lab_pin.sym} 140 430 0 0 {name=n2s_l22 lab=Vout1}
C {n2s_lab_pin.sym} 720 430 0 0 {name=n2s_l23 lab=Vout2}
