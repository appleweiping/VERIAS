v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 380 70 380 80 {lab=VDD}
N 120 70 120 80 {lab=VDD}
N 280 360 280 370 {lab=VSS}
N 70 220 80 220 {lab=Vi1}
N 420 220 430 220 {lab=Vi2}
N 230 330 240 330 {lab=Vcmc}
N 230 330 230 380 {lab=Vcmc}
N 120 170 120 190 {lab=Vo1}
N 70 170 120 170 {lab=Vo1}
N 120 140 120 170 {lab=Vo1}
N 380 170 380 190 {lab=Vo2}
N 380 140 380 170 {lab=Vo2}
N 380 170 430 170 {lab=Vo2}
N 70 90 80 90 {lab=VBIAS}
N 80 30 80 90 {lab=VBIAS}
N 80 30 170 30 {lab=VBIAS}
N 170 30 170 110 {lab=VBIAS}
N 170 110 340 110 {lab=VBIAS}
N 160 110 170 110 {lab=VBIAS}
N 280 280 280 300 {lab=net139}
N 380 260 380 270 {lab=net139}
N 280 270 380 270 {lab=net139}
N 280 270 280 280 {lab=net139}
N 370 260 380 260 {lab=net139}
N 370 220 370 260 {lab=net139}
N 370 220 380 220 {lab=net139}
N 380 250 380 260 {lab=net139}
N 120 280 280 280 {lab=net139}
N 120 260 120 280 {lab=net139}
N 120 250 120 260 {lab=net139}
N 120 260 130 260 {lab=net139}
N 130 220 130 260 {lab=net139}
N 120 220 130 220 {lab=net139}
C {n2s_iopin.sym} 70 90 0 0 {name=n2s_p1 lab=VBIAS}
C {n2s_iopin.sym} 230 380 0 0 {name=n2s_p2 lab=Vcmc}
C {n2s_iopin.sym} 70 220 0 0 {name=n2s_p3 lab=Vi1}
C {n2s_iopin.sym} 430 220 0 1 {name=n2s_p4 lab=Vi2}
C {n2s_iopin.sym} 70 170 0 0 {name=n2s_p5 lab=Vo1}
C {n2s_iopin.sym} 430 170 0 1 {name=n2s_p6 lab=Vo2}
C {n2s_iopin.sym} 40 30 0 0 {name=n2s_p7 lab=VDD}
C {n2s_iopin.sym} 40 60 0 0 {name=n2s_p8 lab=VSS}
C {n2s_nmos4.sym} 80 190 0 0 {name=M1 disp=M1 model=nmos}
C {n2s_nmos4.sym} 420 190 0 1 {name=M2 disp=M2 model=nmos}
C {n2s_nmos3.sym} 240 300 0 0 {name=M5 disp=M5 model=nmos body=VSS}
C {n2s_pmos3.sym} 340 80 0 0 {name=M4 disp=M4 model=pmos body=VDD}
C {n2s_pmos3.sym} 160 80 0 1 {name=M3 disp=M3 model=pmos body=VDD}
C {n2s_gnd.sym} 280 370 0 0 {name=n2s_g9 lab=VSS}
C {n2s_vdd.sym} 380 70 0 0 {name=n2s_v10 lab=VDD}
C {n2s_vdd.sym} 120 70 0 0 {name=n2s_v11 lab=VDD}
