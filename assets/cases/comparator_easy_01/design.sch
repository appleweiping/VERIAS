v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 340 380 350 380 {lab=P1}
N 190 240 190 250 {lab=P1}
N 190 190 190 200 {lab=P1}
N 340 160 350 160 {lab=P1}
N 190 510 190 520 {lab=VSS}
N 390 510 390 520 {lab=VSS}
N 230 380 240 380 {lab=Vout_2}
N 230 160 240 160 {lab=Vout_2}
N 390 240 390 250 {lab=Vout_2}
N 390 190 390 200 {lab=Vout_2}
N 70 160 80 160 {lab=Vout_1}
N 520 160 530 160 {lab=clk}
N 330 480 350 480 {lab=Vramp}
N 330 480 330 530 {lab=Vramp}
N 70 200 120 200 {lab=P1}
N 120 190 120 200 {lab=P1}
N 480 200 530 200 {lab=Vout_2}
N 480 190 480 200 {lab=Vout_2}
N 230 480 270 480 {lab=Vin}
N 270 480 270 530 {lab=Vin}
N 190 310 190 320 {lab=net16}
N 190 320 190 350 {lab=net16}
N 180 320 190 320 {lab=net16}
N 180 280 180 320 {lab=net16}
N 180 280 190 280 {lab=net16}
N 390 320 390 350 {lab=net17}
N 390 310 390 320 {lab=net17}
N 390 320 400 320 {lab=net17}
N 400 280 400 320 {lab=net17}
N 390 280 400 280 {lab=net17}
N 390 420 390 450 {lab=net19}
N 390 420 400 420 {lab=net19}
N 400 380 400 420 {lab=net19}
N 390 380 400 380 {lab=net19}
N 390 410 390 420 {lab=net19}
N 190 420 190 450 {lab=net20}
N 180 420 190 420 {lab=net20}
N 180 380 180 420 {lab=net20}
N 180 380 190 380 {lab=net20}
N 190 410 190 420 {lab=net20}
N 230 280 300 280 {lab=P2}
N 300 120 300 280 {lab=P2}
N 270 120 300 120 {lab=P2}
N 270 110 270 120 {lab=P2}
N 340 280 350 280 {lab=P3}
N 340 180 340 280 {lab=P3}
N 310 180 340 180 {lab=P3}
N 310 130 310 180 {lab=P3}
N 310 130 330 130 {lab=P3}
N 330 110 330 130 {lab=P3}
N 390 120 390 130 {lab=net1}
N 160 160 190 160 {lab=net1}
N 160 120 160 160 {lab=net1}
N 190 120 190 130 {lab=net1}
N 420 120 440 120 {lab=net1}
N 440 120 440 160 {lab=net1}
N 440 160 480 160 {lab=net1}
N 440 120 480 120 {lab=net1}
N 480 120 480 130 {lab=net1}
N 140 120 160 120 {lab=net1}
N 120 120 140 120 {lab=net1}
N 120 120 120 130 {lab=net1}
N 140 120 140 160 {lab=net1}
N 120 160 140 160 {lab=net1}
N 160 120 190 120 {lab=net1}
N 390 120 420 120 {lab=net1}
N 390 90 390 120 {lab=net1}
N 190 90 390 90 {lab=net1}
N 190 90 190 120 {lab=net1}
N 420 120 420 160 {lab=net1}
N 390 160 420 160 {lab=net1}
C {n2s_iopin.sym} 270 110 0 0 {name=n2s_p1 lab=P2}
C {n2s_iopin.sym} 330 110 0 0 {name=n2s_p2 lab=P3}
C {n2s_iopin.sym} 270 530 0 0 {name=n2s_p3 lab=Vin}
C {n2s_iopin.sym} 70 160 0 0 {name=n2s_p4 lab=Vout_1}
C {n2s_iopin.sym} 330 530 0 0 {name=n2s_p5 lab=Vramp}
C {n2s_iopin.sym} 530 160 0 1 {name=n2s_p6 lab=clk}
C {n2s_iopin.sym} 70 200 0 0 {name=n2s_p7 lab=P1}
C {n2s_iopin.sym} 530 200 0 1 {name=n2s_p8 lab=Vout_2}
C {n2s_iopin.sym} 40 90 0 0 {name=n2s_p9 lab=VSS}
C {n2s_nmos4.sym} 230 350 0 1 {name=M3 disp=M3 model=nmos}
C {n2s_nmos3.sym} 230 450 0 1 {name=M1 disp=M1 model=nmos body=VSS}
C {n2s_nmos4.sym} 350 350 0 0 {name=M4 disp=M4 model=nmos}
C {n2s_nmos3.sym} 350 450 0 0 {name=M2 disp=M2 model=nmos body=VSS}
C {n2s_pmos4.sym} 80 130 0 0 {name=M7 disp=M7 model=pmos}
C {n2s_nmos4.sym} 230 250 0 1 {name=M5 disp=M5 model=nmos}
C {n2s_pmos4.sym} 230 130 0 1 {name=Mg_1 disp=Mg_1 model=pmos}
C {n2s_nmos4.sym} 350 250 0 0 {name=M6 disp=M6 model=nmos}
C {n2s_pmos4.sym} 350 130 0 0 {name=M10 disp=M10 model=pmos}
C {n2s_pmos4.sym} 520 130 0 1 {name=Mg_2 disp=Mg_2 model=pmos}
C {n2s_gnd.sym} 190 520 0 0 {name=n2s_g10 lab=VSS}
C {n2s_gnd.sym} 390 520 0 0 {name=n2s_g11 lab=VSS}
C {n2s_lab_pin.sym} 340 380 0 1 {name=n2s_l12 lab=P1}
C {n2s_lab_pin.sym} 190 240 0 0 {name=n2s_l13 lab=P1}
C {n2s_lab_pin.sym} 190 200 0 0 {name=n2s_l14 lab=P1}
C {n2s_lab_pin.sym} 340 160 0 1 {name=n2s_l15 lab=P1}
C {n2s_lab_pin.sym} 240 380 0 0 {name=n2s_l16 lab=Vout_2}
C {n2s_lab_pin.sym} 240 160 0 0 {name=n2s_l17 lab=Vout_2}
C {n2s_lab_pin.sym} 390 240 0 0 {name=n2s_l18 lab=Vout_2}
C {n2s_lab_pin.sym} 390 200 0 0 {name=n2s_l19 lab=Vout_2}
