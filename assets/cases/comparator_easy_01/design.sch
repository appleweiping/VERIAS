v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 370 510 370 520 {lab=VSS}
N 530 510 530 520 {lab=VSS}
N 320 240 330 240 {lab=P2}
N 480 240 490 240 {lab=P3}
N 480 480 490 480 {lab=Vramp}
N 90 110 100 110 {lab=clk}
N 370 280 370 330 {lab=net16}
N 370 280 380 280 {lab=net16}
N 380 240 380 280 {lab=net16}
N 370 240 380 240 {lab=net16}
N 370 270 370 280 {lab=net16}
N 530 280 530 330 {lab=net17}
N 530 280 540 280 {lab=net17}
N 540 240 540 280 {lab=net17}
N 530 240 540 240 {lab=net17}
N 530 270 530 280 {lab=net17}
N 530 400 530 450 {lab=net19}
N 530 400 540 400 {lab=net19}
N 540 360 540 400 {lab=net19}
N 530 360 540 360 {lab=net19}
N 530 390 530 400 {lab=net19}
N 370 390 370 400 {lab=net20}
N 360 360 370 360 {lab=net20}
N 360 360 360 400 {lab=net20}
N 360 400 370 400 {lab=net20}
N 370 400 370 450 {lab=net20}
N 90 480 330 480 {lab=Vin}
N 200 170 450 170 {lab=Vout_1}
N 200 110 200 170 {lab=Vout_1}
N 200 110 210 110 {lab=Vout_1}
N 340 70 370 70 {lab=net1}
N 370 70 370 80 {lab=net1}
N 370 60 370 70 {lab=net1}
N 370 60 530 60 {lab=net1}
N 530 60 530 70 {lab=net1}
N 180 60 250 60 {lab=net1}
N 250 60 250 70 {lab=net1}
N 180 60 180 110 {lab=net1}
N 140 110 180 110 {lab=net1}
N 140 60 180 60 {lab=net1}
N 140 60 140 80 {lab=net1}
N 530 70 530 80 {lab=net1}
N 530 70 560 70 {lab=net1}
N 560 70 560 110 {lab=net1}
N 530 110 560 110 {lab=net1}
N 340 110 370 110 {lab=net1}
N 340 70 340 110 {lab=net1}
N 250 70 270 70 {lab=net1}
N 250 70 250 80 {lab=net1}
N 270 70 340 70 {lab=net1}
N 270 70 270 110 {lab=net1}
N 250 110 270 110 {lab=net1}
N 470 360 490 360 {lab=P1}
N 470 340 470 360 {lab=P1}
N 460 340 470 340 {lab=P1}
N 370 160 370 200 {lab=P1}
N 370 150 370 160 {lab=P1}
N 360 160 370 160 {lab=P1}
N 360 150 360 160 {lab=P1}
N 250 150 360 150 {lab=P1}
N 250 140 250 150 {lab=P1}
N 370 200 370 210 {lab=P1}
N 440 110 490 110 {lab=P1}
N 440 110 440 150 {lab=P1}
N 370 150 440 150 {lab=P1}
N 370 140 370 150 {lab=P1}
N 370 200 400 200 {lab=P1}
N 400 200 400 270 {lab=P1}
N 400 270 460 270 {lab=P1}
N 460 270 460 340 {lab=P1}
N 450 340 460 340 {lab=P1}
N 560 200 570 200 {lab=Vout_2}
N 410 360 460 360 {lab=Vout_2}
N 460 360 460 410 {lab=Vout_2}
N 460 410 560 410 {lab=Vout_2}
N 560 200 560 410 {lab=Vout_2}
N 530 200 530 210 {lab=Vout_2}
N 140 190 530 190 {lab=Vout_2}
N 140 140 140 190 {lab=Vout_2}
N 530 150 530 190 {lab=Vout_2}
N 530 190 530 200 {lab=Vout_2}
N 530 200 560 200 {lab=Vout_2}
N 410 110 420 110 {lab=Vout_2}
N 420 110 420 130 {lab=Vout_2}
N 420 130 460 130 {lab=Vout_2}
N 460 130 460 150 {lab=Vout_2}
N 460 150 530 150 {lab=Vout_2}
N 530 140 530 150 {lab=Vout_2}
C {n2s_iopin.sym} 450 340 0 0 {name=n2s_p1 lab=P1}
C {n2s_iopin.sym} 320 240 0 0 {name=n2s_p2 lab=P2}
C {n2s_iopin.sym} 480 240 0 0 {name=n2s_p3 lab=P3}
C {n2s_iopin.sym} 90 480 0 0 {name=n2s_p4 lab=Vin}
C {n2s_iopin.sym} 570 200 0 1 {name=n2s_p5 lab=Vout_2}
C {n2s_iopin.sym} 480 480 0 0 {name=n2s_p6 lab=Vramp}
C {n2s_iopin.sym} 90 110 0 0 {name=n2s_p7 lab=clk}
C {n2s_iopin.sym} 450 170 0 1 {name=n2s_p8 lab=Vout_1}
C {n2s_iopin.sym} 60 60 0 0 {name=n2s_p9 lab=VSS}
C {n2s_nmos4.sym} 410 330 0 1 {name=M3 disp=M3 model=nmos}
C {n2s_nmos3.sym} 330 450 0 0 {name=M1 disp=M1 model=nmos body=VSS}
C {n2s_nmos4.sym} 490 330 0 0 {name=M4 disp=M4 model=nmos}
C {n2s_nmos3.sym} 490 450 0 0 {name=M2 disp=M2 model=nmos body=VSS}
C {n2s_pmos4.sym} 210 80 0 0 {name=M7 disp=M7 model=pmos}
C {n2s_nmos4.sym} 330 210 0 0 {name=M5 disp=M5 model=nmos}
C {n2s_pmos4.sym} 410 80 0 1 {name=Mg_1 disp=Mg_1 model=pmos}
C {n2s_nmos4.sym} 490 210 0 0 {name=M6 disp=M6 model=nmos}
C {n2s_pmos4.sym} 490 80 0 0 {name=M10 disp=M10 model=pmos}
C {n2s_pmos4.sym} 100 80 0 0 {name=Mg_2 disp=Mg_2 model=pmos}
C {n2s_gnd.sym} 370 520 0 0 {name=n2s_g10 lab=VSS}
C {n2s_gnd.sym} 530 520 0 0 {name=n2s_g11 lab=VSS}
