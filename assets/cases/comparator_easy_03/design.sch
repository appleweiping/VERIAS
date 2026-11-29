v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 370 270 370 280 {lab=VSS}
N 450 270 450 280 {lab=VSS}
N 230 200 230 210 {lab=VSS}
N 80 120 90 120 {lab=RST_2}
N 80 240 90 240 {lab=Vsense}
N 320 240 330 240 {lab=RST_1}
N 320 240 320 290 {lab=RST_1}
N 130 280 130 300 {lab=Vramp}
N 130 270 130 280 {lab=Vramp}
N 130 280 140 280 {lab=Vramp}
N 140 240 140 280 {lab=Vramp}
N 130 240 140 240 {lab=Vramp}
N 370 200 450 200 {lab=Vout}
N 450 200 450 210 {lab=Vout}
N 450 190 450 200 {lab=Vout}
N 450 190 470 190 {lab=Vout}
N 370 200 370 210 {lab=Vout}
N 370 150 370 200 {lab=Vout}
N 150 80 340 80 {lab=net1}
N 130 80 150 80 {lab=net1}
N 130 80 130 90 {lab=net1}
N 150 80 150 120 {lab=net1}
N 130 120 150 120 {lab=net1}
N 340 80 370 80 {lab=net1}
N 370 80 370 90 {lab=net1}
N 340 80 340 120 {lab=net1}
N 340 120 370 120 {lab=net1}
N 410 120 420 120 {lab=net3}
N 420 120 420 160 {lab=net3}
N 190 160 420 160 {lab=net3}
N 190 160 190 200 {lab=net3}
N 230 270 230 280 {lab=net3}
N 190 280 230 280 {lab=net3}
N 190 200 190 280 {lab=net3}
N 130 200 130 210 {lab=net3}
N 130 200 190 200 {lab=net3}
N 130 150 130 200 {lab=net3}
C {n2s_iopin.sym} 320 290 0 0 {name=n2s_p1 lab=RST_1}
C {n2s_iopin.sym} 80 120 0 0 {name=n2s_p2 lab=RST_2}
C {n2s_iopin.sym} 470 190 0 1 {name=n2s_p3 lab=Vout}
C {n2s_iopin.sym} 130 300 0 0 {name=n2s_p4 lab=Vramp}
C {n2s_iopin.sym} 80 240 0 0 {name=n2s_p5 lab=Vsense}
C {n2s_iopin.sym} 50 80 0 0 {name=n2s_p6 lab=VSS}
C {n2s_nmos3.sym} 330 210 0 0 {name=M4 disp=M4 model=nmos body=VSS}
C {n2s_nmos4.sym} 90 210 0 0 {name=Mcomp disp=Mcomp model=nmos}
C {n2s_pmos4.sym} 410 90 0 1 {name=M3 disp=M3 model=pmos}
C {n2s_pmos4.sym} 90 90 0 0 {name=M2 disp=M2 model=pmos}
C {n2s_cap_v.sym} 440 210 0 0 {name=Cload disp=Cload value=""}
C {n2s_cap_v.sym} 220 210 0 0 {name=C1 disp=C1 value=""}
C {n2s_gnd.sym} 370 280 0 0 {name=n2s_g7 lab=VSS}
C {n2s_gnd.sym} 450 280 0 0 {name=n2s_g8 lab=VSS}
C {n2s_gnd.sym} 230 200 2 0 {name=n2s_g9 lab=VSS}
