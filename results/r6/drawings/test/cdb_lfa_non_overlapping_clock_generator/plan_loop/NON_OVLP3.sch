v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 570 590 1180 590 {}
N 520 590 570 590 {}
N 430 430 440 430 {}
N 430 360 430 430 {}
N 430 360 570 360 {}
N 570 360 570 590 {}
N 530 430 1180 430 {}
N 430 590 440 590 {}
N 430 520 430 590 {}
N 430 520 530 520 {}
N 530 430 530 520 {}
N 520 430 530 430 {}
N 1080 270 1100 270 {}
N 1100 250 1100 270 {}
N 1100 250 1210 250 {}
N 1210 -10 1210 250 {}
N 430 -10 1210 -10 {}
N 430 -10 430 110 {}
N 430 110 440 110 {}
N 430 270 440 270 {}
N 430 200 430 270 {}
N 430 200 740 200 {}
N 740 10 740 200 {}
N 740 10 1140 10 {}
N 1140 10 1140 90 {}
N 1090 90 1140 90 {}
N 1090 90 1090 110 {}
N 1080 110 1090 110 {}
N 40 430 60 430 {}
N 40 130 40 430 {}
N 40 130 440 130 {}
N 20 430 40 430 {}
N 520 270 760 270 {}
N 760 270 780 270 {}
N 760 270 760 350 {}
N 760 350 1110 350 {}
N 1110 270 1110 350 {}
N 1110 270 1180 270 {}
N 520 110 760 110 {}
N 760 110 780 110 {}
N 760 110 760 180 {}
N 760 180 1110 180 {}
N 1110 110 1110 180 {}
N 1110 110 1180 110 {}
N 410 450 440 450 {}
N 410 430 410 450 {}
N 410 290 440 290 {}
N 410 290 410 430 {}
N 220 430 410 430 {}
N 220 430 220 590 {}
N 220 590 240 590 {}
N 180 430 220 430 {}
N 370 610 440 610 {}
N 370 590 370 610 {}
N 360 590 370 590 {}
N 900 110 960 110 {}
N 900 270 960 270 {}
N 480 550 480 560 {}
N 480 390 480 400 {}
N 480 230 480 240 {}
N 280 550 280 560 {}
N 100 390 100 400 {}
N 1000 230 1000 240 {}
N 820 230 820 240 {}
N 1000 70 1000 80 {}
N 820 70 820 80 {}
N 480 70 480 80 {}
N 480 640 480 650 {}
N 280 620 280 630 {}
N 480 480 480 490 {}
N 100 460 100 470 {}
N 1000 300 1000 310 {}
N 820 300 820 310 {}
N 480 320 480 330 {}
N 1000 140 1000 150 {}
N 820 140 820 150 {}
N 480 160 480 170 {}
C {n2s_vdd_pin.sym} 480 70 0 0 {name=n2s_p2 lab=VDD sim_pinnumber=1}
C {n2s_gnd_pin.sym} 480 170 0 0 {name=n2s_p1 lab=GND sim_pinnumber=2}
C {n2s_ipin.sym} 20 430 0 0 {name=n2s_p24 lab=CLK sim_pinnumber=3}
C {n2s_opin.sym} 1180 110 0 1 {name=n2s_p21 lab=A sim_pinnumber=4}
C {n2s_opin.sym} 1180 270 0 1 {name=n2s_p22 lab=B sim_pinnumber=5}
C {n2s_opin.sym} 1180 430 0 1 {name=n2s_p23 lab=C sim_pinnumber=6}
C {n2s_opin.sym} 1180 590 0 1 {name=n2s_p25 lab=D sim_pinnumber=7}
C {NOR.sym} 440 80 0 0 {name=XI36}
C {INV_L2x.sym} 780 80 0 0 {name=XI38}
C {INV_L2x.sym} 960 80 0 0 {name=XI39}
C {NOR.sym} 440 240 0 0 {name=XI1}
C {INV_L2x.sym} 780 240 0 0 {name=XI40}
C {INV_L2x.sym} 960 240 0 0 {name=XI41}
C {INV1x.sym} 60 400 0 0 {name=XI37}
C {NAND.sym} 440 400 0 0 {name=XI44}
C {INV1x.sym} 240 560 0 0 {name=XI43}
C {NAND.sym} 440 560 0 0 {name=XI45}
C {n2s_gnd.sym} 820 150 0 0 {name=n2s_r3 lab=GND}
C {n2s_vdd.sym} 820 70 0 0 {name=n2s_r4 lab=VDD}
C {n2s_gnd.sym} 1000 150 0 0 {name=n2s_r5 lab=GND}
C {n2s_vdd.sym} 1000 70 0 0 {name=n2s_r6 lab=VDD}
C {n2s_gnd.sym} 480 330 0 0 {name=n2s_r7 lab=GND}
C {n2s_lab.sym} 480 230 0 0 {name=n2s_n8 lab=VDD}
C {n2s_gnd.sym} 820 310 0 0 {name=n2s_r9 lab=GND}
C {n2s_vdd.sym} 820 230 0 0 {name=n2s_r10 lab=VDD}
C {n2s_gnd.sym} 1000 310 0 0 {name=n2s_r11 lab=GND}
C {n2s_vdd.sym} 1000 230 0 0 {name=n2s_r12 lab=VDD}
C {n2s_gnd.sym} 100 470 0 0 {name=n2s_r13 lab=GND}
C {n2s_vdd.sym} 100 390 0 0 {name=n2s_r14 lab=VDD}
C {n2s_gnd.sym} 480 490 0 0 {name=n2s_r15 lab=GND}
C {n2s_lab.sym} 480 390 0 0 {name=n2s_n16 lab=VDD}
C {n2s_gnd.sym} 280 630 0 0 {name=n2s_r17 lab=GND}
C {n2s_vdd.sym} 280 550 0 0 {name=n2s_r18 lab=VDD}
C {n2s_gnd.sym} 480 650 0 0 {name=n2s_r19 lab=GND}
C {n2s_lab.sym} 480 550 0 0 {name=n2s_n20 lab=VDD}
C {n2s_lab.sym} 220 430 0 0 {name=n2s_n26 lab=net010}
C {n2s_note_net.sym} 806 -23 0 0 {name=n2s_t27 txt=net06}
C {n2s_note_net.sym} 923 15 0 0 {name=n2s_t28 txt=net011}
C {n2s_note_net.sym} 388 597 0 0 {name=n2s_t29 txt=net012}
C {n2s_note_net.sym} 916 257 0 0 {name=n2s_t30 txt=net08}
C {n2s_note_net.sym} 916 97 0 0 {name=n2s_t31 txt=net09}
