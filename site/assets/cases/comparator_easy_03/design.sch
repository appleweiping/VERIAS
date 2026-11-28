v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 380 270 380 280 {lab=VSS}
N 480 270 480 280 {lab=VSS}
N 230 200 230 210 {lab=VSS}
N 150 200 150 210 {lab=net3}
N 420 120 430 120 {lab=net3}
N 150 150 150 160 {lab=net3}
N 230 270 230 280 {lab=net3}
N 100 120 110 120 {lab=RST_2}
N 100 240 110 240 {lab=Vsense}
N 330 240 340 240 {lab=RST_1}
N 330 240 330 290 {lab=RST_1}
N 150 280 150 300 {lab=Vramp}
N 150 270 150 280 {lab=Vramp}
N 150 280 160 280 {lab=Vramp}
N 160 240 160 280 {lab=Vramp}
N 150 240 160 240 {lab=Vramp}
N 380 200 480 200 {lab=Vout}
N 480 200 480 210 {lab=Vout}
N 480 190 480 200 {lab=Vout}
N 480 190 500 190 {lab=Vout}
N 380 200 380 210 {lab=Vout}
N 380 150 380 200 {lab=Vout}
N 170 80 350 80 {lab=net1}
N 150 80 170 80 {lab=net1}
N 150 80 150 90 {lab=net1}
N 170 80 170 120 {lab=net1}
N 150 120 170 120 {lab=net1}
N 350 80 380 80 {lab=net1}
N 380 80 380 90 {lab=net1}
N 350 80 350 120 {lab=net1}
N 350 120 380 120 {lab=net1}
C {n2s_iopin.sym} 330 290 0 0 {name=n2s_p1 lab=RST_1}
C {n2s_iopin.sym} 100 120 0 0 {name=n2s_p2 lab=RST_2}
C {n2s_iopin.sym} 500 190 0 1 {name=n2s_p3 lab=Vout}
C {n2s_iopin.sym} 150 300 0 0 {name=n2s_p4 lab=Vramp}
C {n2s_iopin.sym} 100 240 0 0 {name=n2s_p5 lab=Vsense}
C {n2s_iopin.sym} 70 80 0 0 {name=n2s_p6 lab=VSS}
C {n2s_nmos3.sym} 340 210 0 0 {name=M4 disp=M4 model=nmos body=VSS}
C {n2s_nmos4.sym} 110 210 0 0 {name=Mcomp disp=Mcomp model=nmos}
C {n2s_pmos4.sym} 420 90 0 1 {name=M3 disp=M3 model=pmos}
C {n2s_pmos4.sym} 110 90 0 0 {name=M2 disp=M2 model=pmos}
C {n2s_cap_v.sym} 470 210 0 0 {name=Cload disp=Cload value=""}
C {n2s_cap_v.sym} 220 210 0 0 {name=C1 disp=C1 value=""}
C {n2s_gnd.sym} 380 280 0 0 {name=n2s_g7 lab=VSS}
C {n2s_gnd.sym} 480 280 0 0 {name=n2s_g8 lab=VSS}
C {n2s_gnd.sym} 230 200 2 0 {name=n2s_g9 lab=VSS}
C {n2s_lab_pin.sym} 150 200 0 0 {name=n2s_l10 lab=net3}
C {n2s_lab_pin.sym} 430 120 0 0 {name=n2s_l11 lab=net3}
C {n2s_lab_pin.sym} 150 160 0 0 {name=n2s_l12 lab=net3}
C {n2s_lab_pin.sym} 230 280 0 0 {name=n2s_l13 lab=net3}
