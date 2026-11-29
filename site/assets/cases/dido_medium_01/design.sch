v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 470 80 470 90 {lab=VDD}
N 570 290 570 300 {lab=VDD}
N 240 80 240 90 {lab=VDD}
N 120 290 120 300 {lab=VDD}
N 570 670 570 680 {lab=VSS}
N 120 670 120 680 {lab=VSS}
N 330 670 330 680 {lab=VSS}
N 240 170 240 180 {lab=net10}
N 220 210 240 210 {lab=net10}
N 220 170 220 210 {lab=net10}
N 220 170 240 170 {lab=net10}
N 240 150 240 170 {lab=net10}
N 470 170 500 170 {lab=net11}
N 500 170 500 210 {lab=net11}
N 470 210 500 210 {lab=net11}
N 470 170 470 180 {lab=net11}
N 470 150 470 170 {lab=net11}
N 240 450 240 490 {lab=net20}
N 230 450 240 450 {lab=net20}
N 230 410 230 450 {lab=net20}
N 230 410 240 410 {lab=net20}
N 240 440 240 450 {lab=net20}
N 470 410 480 410 {lab=net21}
N 480 410 480 450 {lab=net21}
N 470 450 480 450 {lab=net21}
N 470 440 470 450 {lab=net21}
N 470 450 470 490 {lab=net21}
N 110 520 200 520 {lab=Vin1}
N 510 520 580 520 {lab=Vin2}
N 280 120 420 120 {lab=Vb3}
N 420 50 420 120 {lab=Vb3}
N 410 50 420 50 {lab=Vb3}
N 410 40 410 50 {lab=Vb3}
N 420 120 430 120 {lab=Vb3}
N 160 330 240 330 {lab=net14}
N 240 330 240 380 {lab=net14}
N 240 240 240 330 {lab=net14}
N 470 330 470 380 {lab=net15}
N 470 240 470 330 {lab=net15}
N 470 330 530 330 {lab=net15}
N 570 590 570 610 {lab=Vout2}
N 570 590 580 590 {lab=Vout2}
N 570 360 570 590 {lab=Vout2}
N 120 570 120 610 {lab=Vout1}
N 80 570 120 570 {lab=Vout1}
N 120 360 120 380 {lab=Vout1}
N 60 380 120 380 {lab=Vout1}
N 60 380 60 560 {lab=Vout1}
N 60 560 80 560 {lab=Vout1}
N 80 560 80 570 {lab=Vout1}
N 80 570 80 580 {lab=Vout1}
N 70 580 80 580 {lab=Vout1}
N 410 70 410 90 {lab=Vb2}
N 390 90 410 90 {lab=Vb2}
N 390 90 390 210 {lab=Vb2}
N 390 210 430 210 {lab=Vb2}
N 280 210 390 210 {lab=Vb2}
N 240 550 240 560 {lab=net24}
N 240 560 250 560 {lab=net24}
N 250 520 250 560 {lab=net24}
N 240 520 250 520 {lab=net24}
N 240 560 240 570 {lab=net24}
N 240 570 330 570 {lab=net24}
N 330 570 330 580 {lab=net24}
N 330 580 330 610 {lab=net24}
N 330 580 470 580 {lab=net24}
N 470 560 470 580 {lab=net24}
N 460 560 470 560 {lab=net24}
N 460 520 460 560 {lab=net24}
N 460 520 470 520 {lab=net24}
N 470 550 470 560 {lab=net24}
N 110 430 120 430 {lab=Vb1}
N 120 430 120 460 {lab=Vb1}
N 120 460 290 460 {lab=Vb1}
N 290 410 290 460 {lab=Vb1}
N 280 410 290 410 {lab=Vb1}
N 290 410 430 410 {lab=Vb1}
N 160 640 170 640 {lab=Vb4}
N 170 590 170 640 {lab=Vb4}
N 110 590 170 590 {lab=Vb4}
N 170 640 180 640 {lab=Vb4}
N 180 640 180 710 {lab=Vb4}
N 180 710 380 710 {lab=Vb4}
N 380 640 380 710 {lab=Vb4}
N 380 640 530 640 {lab=Vb4}
C {n2s_iopin.sym} 110 430 0 0 {name=n2s_p1 lab=Vb1}
C {n2s_iopin.sym} 410 70 0 0 {name=n2s_p2 lab=Vb2}
C {n2s_iopin.sym} 410 40 0 0 {name=n2s_p3 lab=Vb3}
C {n2s_iopin.sym} 110 590 0 0 {name=n2s_p4 lab=Vb4}
C {n2s_iopin.sym} 110 520 0 0 {name=n2s_p5 lab=Vin1}
C {n2s_iopin.sym} 580 520 0 1 {name=n2s_p6 lab=Vin2}
C {n2s_iopin.sym} 70 580 0 0 {name=n2s_p7 lab=Vout1}
C {n2s_iopin.sym} 580 590 0 1 {name=n2s_p8 lab=Vout2}
C {n2s_iopin.sym} 30 40 0 0 {name=n2s_p9 lab=VDD}
C {n2s_iopin.sym} 30 70 0 0 {name=n2s_p10 lab=VSS}
C {n2s_pmos4.sym} 430 180 0 0 {name=M6 disp=M6 model=pmos}
C {n2s_nmos3.sym} 530 610 0 0 {name=M12 disp=M12 model=nmos body=VSS}
C {n2s_nmos4.sym} 510 490 0 1 {name=M2 disp=M2 model=nmos}
C {n2s_pmos3.sym} 430 90 0 0 {name=Mg_1 disp=Mg_1 model=pmos body=VDD}
C {n2s_nmos3.sym} 160 610 0 1 {name=M11 disp=M11 model=nmos body=VSS}
C {n2s_pmos3.sym} 530 300 0 0 {name=M10 disp=M10 model=pmos body=VDD}
C {n2s_nmos4.sym} 430 380 0 0 {name=M4 disp=M4 model=nmos}
C {n2s_nmos4.sym} 280 380 0 1 {name=M3 disp=M3 model=nmos}
C {n2s_nmos4.sym} 200 490 0 0 {name=M1 disp=M1 model=nmos}
C {n2s_isrc.sym} 310 610 0 0 {name=Iss disp=Iss value=""}
C {n2s_pmos4.sym} 280 180 0 1 {name=M5 disp=M5 model=pmos}
C {n2s_pmos3.sym} 280 90 0 1 {name=M7 disp=M7 model=pmos body=VDD}
C {n2s_pmos3.sym} 160 300 0 1 {name=Mg_2 disp=Mg_2 model=pmos body=VDD}
C {n2s_gnd.sym} 570 680 0 0 {name=n2s_g11 lab=VSS}
C {n2s_vdd.sym} 470 80 0 0 {name=n2s_v12 lab=VDD}
C {n2s_gnd.sym} 120 680 0 0 {name=n2s_g13 lab=VSS}
C {n2s_vdd.sym} 570 290 0 0 {name=n2s_v14 lab=VDD}
C {n2s_gnd.sym} 330 680 0 0 {name=n2s_g15 lab=VSS}
C {n2s_vdd.sym} 240 80 0 0 {name=n2s_v16 lab=VDD}
C {n2s_vdd.sym} 120 290 0 0 {name=n2s_v17 lab=VDD}
