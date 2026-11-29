v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 420 70 420 80 {lab=VDD}
N 1320 70 1320 80 {lab=VDD}
N 1020 70 1020 80 {lab=VDD}
N 120 380 120 390 {lab=VSS}
N 420 380 420 390 {lab=VSS}
N 1020 380 1020 390 {lab=VSS}
N 1320 620 1320 630 {lab=VSS}
N 1320 160 1320 320 {lab=Vour}
N 1320 160 1360 160 {lab=Vour}
N 1320 140 1320 160 {lab=Vour}
N 80 300 120 300 {lab=IBIAS}
N 160 350 170 350 {lab=IBIAS}
N 170 350 380 350 {lab=IBIAS}
N 170 300 170 350 {lab=IBIAS}
N 120 300 170 300 {lab=IBIAS}
N 120 300 120 320 {lab=IBIAS}
N 1020 140 1020 150 {lab=net3}
N 1020 310 1020 320 {lab=net3}
N 1020 350 1050 350 {lab=net3}
N 1050 310 1050 350 {lab=net3}
N 1020 310 1050 310 {lab=net3}
N 1020 150 1020 310 {lab=net3}
N 1020 150 1030 150 {lab=net3}
N 1030 110 1030 150 {lab=net3}
N 1030 110 1280 110 {lab=net3}
N 100 840 690 840 {lab=VREF}
N 680 350 980 350 {lab=net6}
N 680 350 680 820 {lab=net6}
N 680 820 690 820 {lab=net6}
N 470 110 980 110 {lab=net2}
N 470 110 470 160 {lab=net2}
N 420 160 470 160 {lab=net2}
N 460 110 470 110 {lab=net2}
N 420 140 420 160 {lab=net2}
N 420 160 420 320 {lab=net2}
N 1320 550 1320 560 {lab=net9}
N 1320 380 1320 550 {lab=net9}
N 1290 550 1320 550 {lab=net9}
N 1290 550 1290 820 {lab=net9}
N 750 820 1290 820 {lab=net9}
C {n2s_iopin.sym} 80 300 0 0 {name=n2s_p1 lab=IBIAS}
C {n2s_iopin.sym} 100 840 0 0 {name=n2s_p2 lab=VREF}
C {n2s_iopin.sym} 1360 160 0 1 {name=n2s_p3 lab=Vour}
C {n2s_iopin.sym} 50 70 0 0 {name=n2s_p4 lab=VDD}
C {n2s_iopin.sym} 50 100 0 0 {name=n2s_p5 lab=VSS}
C {n2s_nmos3.sym} 160 320 0 1 {name=M3 disp=M3 model=nmos body=VSS}
C {n2s_nmos3.sym} 380 320 0 0 {name=M4 disp=M4 model=nmos body=VSS}
C {n2s_pmos3.sym} 460 80 0 1 {name=M1 disp=M1 model=pmos body=VDD}
C {n2s_pmos3.sym} 1280 80 0 0 {name=MP disp=MP model=pmos body=VDD}
C {n2s_pmos3.sym} 980 80 0 0 {name=M2 disp=M2 model=pmos body=VDD}
C {n2s_pmos4.sym} 980 320 0 0 {name=MO disp=MO model=pmos}
C {n2s_sub3.sym} 690 800 0 0 {name=XU1 disp=XU1 model=opamp}
C {n2s_res_v.sym} 1310 320 0 0 {name=R1 disp=R1 value=""}
C {n2s_res_v.sym} 1310 560 0 0 {name=R2 disp=R2 value=""}
C {n2s_gnd.sym} 120 390 0 0 {name=n2s_g6 lab=VSS}
C {n2s_gnd.sym} 420 390 0 0 {name=n2s_g7 lab=VSS}
C {n2s_vdd.sym} 420 70 0 0 {name=n2s_v8 lab=VDD}
C {n2s_vdd.sym} 1320 70 0 0 {name=n2s_v9 lab=VDD}
C {n2s_vdd.sym} 1020 70 0 0 {name=n2s_v10 lab=VDD}
C {n2s_gnd.sym} 1020 390 0 0 {name=n2s_g11 lab=VSS}
C {n2s_gnd.sym} 1320 630 0 0 {name=n2s_g12 lab=VSS}
