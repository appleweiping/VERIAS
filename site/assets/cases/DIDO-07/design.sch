v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 160 110 170 110 {lab=VBIAS}
N 350 110 360 110 {lab=VBIAS}
N 400 70 400 80 {lab=VDD}
N 120 70 120 80 {lab=VDD}
N 280 360 280 370 {lab=VSS}
N 70 220 80 220 {lab=Vi1}
N 440 220 450 220 {lab=Vi2}
N 230 330 240 330 {lab=Vcmc}
N 230 330 230 380 {lab=Vcmc}
N 120 170 120 190 {lab=Vo1}
N 70 170 120 170 {lab=Vo1}
N 120 140 120 170 {lab=Vo1}
N 400 170 400 190 {lab=Vo2}
N 400 140 400 170 {lab=Vo2}
N 400 170 450 170 {lab=Vo2}
N 280 280 280 300 {lab=net139}
N 400 260 400 270 {lab=net139}
N 280 270 400 270 {lab=net139}
N 280 270 280 280 {lab=net139}
N 390 260 400 260 {lab=net139}
N 390 220 390 260 {lab=net139}
N 390 220 400 220 {lab=net139}
N 400 250 400 260 {lab=net139}
N 120 280 280 280 {lab=net139}
N 120 260 120 280 {lab=net139}
N 120 250 120 260 {lab=net139}
N 120 260 130 260 {lab=net139}
N 130 220 130 260 {lab=net139}
N 120 220 130 220 {lab=net139}
C {n2s_iopin.sym} 230 380 0 0 {name=n2s_p1 lab=Vcmc}
C {n2s_iopin.sym} 70 220 0 0 {name=n2s_p2 lab=Vi1}
C {n2s_iopin.sym} 450 220 0 1 {name=n2s_p3 lab=Vi2}
C {n2s_iopin.sym} 70 170 0 0 {name=n2s_p4 lab=Vo1}
C {n2s_iopin.sym} 450 170 0 1 {name=n2s_p5 lab=Vo2}
C {n2s_iopin.sym} 170 110 0 1 {name=n2s_p6 lab=VBIAS}
C {n2s_iopin.sym} 40 70 0 0 {name=n2s_p7 lab=VDD}
C {n2s_iopin.sym} 40 100 0 0 {name=n2s_p8 lab=VSS}
C {n2s_nmos4.sym} 80 190 0 0 {name=M1 disp=M1 model=nmos}
C {n2s_nmos4.sym} 440 190 0 1 {name=M2 disp=M2 model=nmos}
C {n2s_nmos3.sym} 240 300 0 0 {name=M5 disp=M5 model=nmos body=VSS}
C {n2s_pmos3.sym} 360 80 0 0 {name=M4 disp=M4 model=pmos body=VDD}
C {n2s_pmos3.sym} 160 80 0 1 {name=M3 disp=M3 model=pmos body=VDD}
C {n2s_gnd.sym} 280 370 0 0 {name=n2s_g9 lab=VSS}
C {n2s_vdd.sym} 400 70 0 0 {name=n2s_v10 lab=VDD}
C {n2s_vdd.sym} 120 70 0 0 {name=n2s_v11 lab=VDD}
C {n2s_lab_pin.sym} 350 110 0 1 {name=n2s_l12 lab=VBIAS}
