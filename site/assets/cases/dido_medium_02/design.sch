v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1080 130 1090 130 {lab=P3}
N 560 90 560 100 {lab=P3}
N 550 130 560 130 {lab=P3}
N 480 410 490 410 {lab=VNB1}
N 630 410 640 410 {lab=VNB1}
N 1190 410 1200 410 {lab=VNB1}
N 960 440 960 450 {lab=VSS}
N 440 440 440 450 {lab=VSS}
N 680 440 680 450 {lab=VSS}
N 820 360 820 370 {lab=VSS}
N 1240 440 1240 450 {lab=VSS}
N 1080 160 1080 170 {lab=net5}
N 1120 210 1120 220 {lab=net5}
N 720 210 720 220 {lab=net5}
N 1280 210 1280 220 {lab=net5}
N 1270 250 1280 250 {lab=net5}
N 560 160 560 170 {lab=net6}
N 560 210 560 220 {lab=net6}
N 440 210 440 220 {lab=net6}
N 440 250 450 250 {lab=net6}
N 920 210 920 220 {lab=net6}
N 1320 250 1330 250 {lab=P2}
N 1080 80 1080 100 {lab=P3}
N 390 250 400 250 {lab=VPB2}
N 1010 410 1010 480 {lab=VNB1}
N 1000 410 1010 410 {lab=VNB1}
N 500 250 520 250 {lab=Vin}
N 500 180 500 250 {lab=Vin}
N 400 180 500 180 {lab=Vin}
N 400 180 400 210 {lab=Vin}
N 390 210 400 210 {lab=Vin}
N 390 370 440 370 {lab=Vout}
N 440 280 440 370 {lab=Vout}
N 440 370 440 380 {lab=Vout}
N 820 250 880 250 {lab=net11}
N 820 250 820 300 {lab=net11}
N 760 250 820 250 {lab=net11}
N 1330 210 1340 210 {lab=in}
N 1330 180 1330 210 {lab=in}
N 1220 180 1330 180 {lab=in}
N 1220 180 1220 250 {lab=in}
N 1160 250 1220 250 {lab=in}
N 1280 280 1280 300 {lab=P1}
N 1240 300 1280 300 {lab=P1}
N 1240 300 1240 380 {lab=P1}
N 1280 300 1330 300 {lab=P1}
N 560 280 560 290 {lab=net16}
N 560 290 560 370 {lab=net16}
N 560 370 680 370 {lab=net16}
N 680 370 680 380 {lab=net16}
N 560 290 570 290 {lab=net16}
N 570 250 570 290 {lab=net16}
N 560 250 570 250 {lab=net16}
N 570 290 710 290 {lab=net16}
N 710 250 710 290 {lab=net16}
N 710 250 720 250 {lab=net16}
N 710 290 720 290 {lab=net16}
N 720 280 720 290 {lab=net16}
N 920 280 920 290 {lab=net18}
N 920 290 930 290 {lab=net18}
N 920 290 920 370 {lab=net18}
N 920 370 960 370 {lab=net18}
N 960 370 960 380 {lab=net18}
N 1110 290 1120 290 {lab=net18}
N 1120 280 1120 290 {lab=net18}
N 1110 250 1110 290 {lab=net18}
N 1110 250 1120 250 {lab=net18}
N 930 290 1110 290 {lab=net18}
N 920 250 930 250 {lab=net18}
N 930 250 930 290 {lab=net18}
N 1030 80 1030 130 {lab=V}
N 600 130 1030 130 {lab=V}
N 1030 130 1040 130 {lab=V}
C {n2s_iopin.sym} 1330 300 0 1 {name=n2s_p1 lab=P1}
C {n2s_iopin.sym} 1330 250 0 1 {name=n2s_p2 lab=P2}
C {n2s_iopin.sym} 1030 80 0 0 {name=n2s_p3 lab=V}
C {n2s_iopin.sym} 390 250 0 0 {name=n2s_p4 lab=VPB2}
C {n2s_iopin.sym} 390 210 0 0 {name=n2s_p5 lab=Vin}
C {n2s_iopin.sym} 390 370 0 0 {name=n2s_p6 lab=Vout}
C {n2s_iopin.sym} 1340 210 0 1 {name=n2s_p7 lab=in}
C {n2s_iopin.sym} 1080 80 0 0 {name=n2s_p8 lab=P3}
C {n2s_iopin.sym} 1010 480 0 0 {name=n2s_p9 lab=VNB1}
C {n2s_iopin.sym} 360 80 0 0 {name=n2s_p10 lab=VSS}
C {n2s_nmos3.sym} 1000 380 0 1 {name=M6 disp=M6 model=nmos body=VSS}
C {n2s_nmos3.sym} 480 380 0 1 {name=M11 disp=M11 model=nmos body=VSS}
C {n2s_nmos3.sym} 640 380 0 0 {name=M5 disp=M5 model=nmos body=VSS}
C {n2s_vsrc.sym} 800 300 0 0 {name=VBias disp=VBias value=""}
C {n2s_pmos4.sym} 1040 100 0 0 {name=M8 disp=M8 model=pmos}
C {n2s_nmos4.sym} 1160 220 0 1 {name=M4 disp=M4 model=nmos}
C {n2s_nmos3.sym} 1200 380 0 0 {name=M12 disp=M12 model=nmos body=VSS}
C {n2s_pmos4.sym} 600 100 0 1 {name=M7 disp=M7 model=pmos}
C {n2s_nmos4.sym} 520 220 0 0 {name=M1 disp=M1 model=nmos}
C {n2s_pmos4.sym} 400 220 0 0 {name=M9 disp=M9 model=pmos}
C {n2s_nmos4.sym} 880 220 0 0 {name=M3 disp=M3 model=nmos}
C {n2s_nmos4.sym} 760 220 0 1 {name=M2 disp=M2 model=nmos}
C {n2s_pmos4.sym} 1320 220 0 1 {name=M10 disp=M10 model=pmos}
C {n2s_gnd.sym} 960 450 0 0 {name=n2s_g11 lab=VSS}
C {n2s_gnd.sym} 440 450 0 0 {name=n2s_g12 lab=VSS}
C {n2s_gnd.sym} 680 450 0 0 {name=n2s_g13 lab=VSS}
C {n2s_gnd.sym} 820 370 0 0 {name=n2s_g14 lab=VSS}
C {n2s_gnd.sym} 1240 450 0 0 {name=n2s_g15 lab=VSS}
C {n2s_lab_pin.sym} 1090 130 0 0 {name=n2s_l16 lab=P3}
C {n2s_lab_pin.sym} 560 90 0 0 {name=n2s_l17 lab=P3}
C {n2s_lab_pin.sym} 550 130 0 1 {name=n2s_l18 lab=P3}
C {n2s_lab_pin.sym} 490 410 0 0 {name=n2s_l19 lab=VNB1}
C {n2s_lab_pin.sym} 630 410 0 1 {name=n2s_l20 lab=VNB1}
C {n2s_lab_pin.sym} 1190 410 0 1 {name=n2s_l21 lab=VNB1}
C {n2s_lab_pin.sym} 1080 170 0 0 {name=n2s_l22 lab=net5}
C {n2s_lab_pin.sym} 1120 210 0 0 {name=n2s_l23 lab=net5}
C {n2s_lab_pin.sym} 720 210 0 0 {name=n2s_l24 lab=net5}
C {n2s_lab_pin.sym} 1280 210 0 0 {name=n2s_l25 lab=net5}
C {n2s_lab_pin.sym} 1270 250 0 1 {name=n2s_l26 lab=net5}
C {n2s_lab_pin.sym} 560 170 0 0 {name=n2s_l27 lab=net6}
C {n2s_lab_pin.sym} 560 210 0 0 {name=n2s_l28 lab=net6}
C {n2s_lab_pin.sym} 440 210 0 0 {name=n2s_l29 lab=net6}
C {n2s_lab_pin.sym} 450 250 0 0 {name=n2s_l30 lab=net6}
C {n2s_lab_pin.sym} 920 210 0 0 {name=n2s_l31 lab=net6}
