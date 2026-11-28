v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 230 90 230 100 {lab=VDD}
N 120 90 120 100 {lab=VDD}
N 330 90 330 100 {lab=VDD}
N 120 400 120 410 {lab=VSS}
N 330 400 330 410 {lab=VSS}
N 70 250 80 250 {lab=Vin-}
N 270 250 340 250 {lab=Vin+}
N 120 170 120 220 {lab=net27}
N 120 160 120 170 {lab=net27}
N 120 170 170 170 {lab=net27}
N 170 130 170 170 {lab=net27}
N 170 130 190 130 {lab=net27}
N 160 130 170 130 {lab=net27}
N 230 170 230 220 {lab=net30}
N 230 160 230 170 {lab=net30}
N 230 170 240 170 {lab=net30}
N 240 130 240 170 {lab=net30}
N 240 130 290 130 {lab=net30}
N 340 320 350 320 {lab=Vout}
N 340 300 340 320 {lab=Vout}
N 340 300 400 300 {lab=Vout}
N 400 220 400 300 {lab=Vout}
N 330 220 400 220 {lab=Vout}
N 330 160 330 220 {lab=Vout}
N 330 320 340 320 {lab=Vout}
N 330 320 330 340 {lab=Vout}
N 120 290 120 340 {lab=net29}
N 120 280 120 290 {lab=net29}
N 120 290 130 290 {lab=net29}
N 130 290 220 290 {lab=net29}
N 130 250 130 290 {lab=net29}
N 120 250 130 250 {lab=net29}
N 230 280 230 290 {lab=net29}
N 220 290 230 290 {lab=net29}
N 220 250 220 290 {lab=net29}
N 220 250 230 250 {lab=net29}
N 160 370 170 370 {lab=Vbias}
N 170 370 290 370 {lab=Vbias}
N 170 370 170 440 {lab=Vbias}
N 90 440 170 440 {lab=Vbias}
N 90 400 90 440 {lab=Vbias}
N 70 400 90 400 {lab=Vbias}
C {n2s_iopin.sym} 70 400 0 0 {name=n2s_p1 lab=Vbias}
C {n2s_iopin.sym} 340 250 0 1 {name=n2s_p2 lab=Vin+}
C {n2s_iopin.sym} 70 250 0 0 {name=n2s_p3 lab=Vin-}
C {n2s_iopin.sym} 350 320 0 1 {name=n2s_p4 lab=Vout}
C {n2s_iopin.sym} 40 90 0 0 {name=n2s_p5 lab=VDD}
C {n2s_iopin.sym} 40 120 0 0 {name=n2s_p6 lab=VSS}
C {n2s_nmos4.sym} 270 220 0 1 {name=M2 disp=M2 model=nmos}
C {n2s_nmos3.sym} 160 340 0 1 {name=M5 disp=M5 model=nmos body=VSS}
C {n2s_nmos3.sym} 290 340 0 0 {name=M7 disp=M7 model=nmos body=VSS}
C {n2s_pmos3.sym} 190 100 0 0 {name=M4 disp=M4 model=pmos body=VDD}
C {n2s_pmos3.sym} 160 100 0 1 {name=M3 disp=M3 model=pmos body=VDD}
C {n2s_pmos3.sym} 290 100 0 0 {name=M6 disp=M6 model=pmos body=VDD}
C {n2s_nmos4.sym} 80 220 0 0 {name=M1 disp=M1 model=nmos}
C {n2s_gnd.sym} 120 410 0 0 {name=n2s_g7 lab=VSS}
C {n2s_gnd.sym} 330 410 0 0 {name=n2s_g8 lab=VSS}
C {n2s_vdd.sym} 230 90 0 0 {name=n2s_v9 lab=VDD}
C {n2s_vdd.sym} 120 90 0 0 {name=n2s_v10 lab=VDD}
C {n2s_vdd.sym} 330 90 0 0 {name=n2s_v11 lab=VDD}
