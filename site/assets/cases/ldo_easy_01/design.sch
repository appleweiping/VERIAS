v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 230 90 230 100 {lab=VDD}
N 530 90 530 100 {lab=VDD}
N 430 90 430 100 {lab=VDD}
N 120 280 120 290 {lab=VSS}
N 230 280 230 290 {lab=VSS}
N 430 280 430 290 {lab=VSS}
N 530 400 530 410 {lab=VSS}
N 530 160 530 170 {lab=Vour}
N 530 170 550 170 {lab=Vour}
N 530 170 530 220 {lab=Vour}
N 120 200 120 220 {lab=IBIAS}
N 110 200 120 200 {lab=IBIAS}
N 120 200 170 200 {lab=IBIAS}
N 170 200 170 250 {lab=IBIAS}
N 160 250 170 250 {lab=IBIAS}
N 170 250 190 250 {lab=IBIAS}
N 430 210 460 210 {lab=net3}
N 460 210 460 250 {lab=net3}
N 430 250 460 250 {lab=net3}
N 430 170 430 210 {lab=net3}
N 430 210 430 220 {lab=net3}
N 440 130 490 130 {lab=net3}
N 440 130 440 170 {lab=net3}
N 430 170 440 170 {lab=net3}
N 430 160 430 170 {lab=net3}
N 110 500 310 500 {lab=VREF}
N 270 130 280 130 {lab=net2}
N 230 170 230 220 {lab=net2}
N 230 160 230 170 {lab=net2}
N 230 170 280 170 {lab=net2}
N 280 130 280 170 {lab=net2}
N 280 130 390 130 {lab=net2}
N 300 480 310 480 {lab=net6}
N 300 250 300 480 {lab=net6}
N 300 250 390 250 {lab=net6}
N 370 480 500 480 {lab=net9}
N 500 330 500 480 {lab=net9}
N 500 330 530 330 {lab=net9}
N 530 330 530 340 {lab=net9}
N 530 280 530 330 {lab=net9}
C {n2s_iopin.sym} 110 200 0 0 {name=n2s_p1 lab=IBIAS}
C {n2s_iopin.sym} 110 500 0 0 {name=n2s_p2 lab=VREF}
C {n2s_iopin.sym} 550 170 0 1 {name=n2s_p3 lab=Vour}
C {n2s_iopin.sym} 80 90 0 0 {name=n2s_p4 lab=VDD}
C {n2s_iopin.sym} 80 120 0 0 {name=n2s_p5 lab=VSS}
C {n2s_nmos3.sym} 160 220 0 1 {name=M3 disp=M3 model=nmos body=VSS}
C {n2s_nmos3.sym} 190 220 0 0 {name=M4 disp=M4 model=nmos body=VSS}
C {n2s_pmos3.sym} 270 100 0 1 {name=M1 disp=M1 model=pmos body=VDD}
C {n2s_pmos3.sym} 490 100 0 0 {name=MP disp=MP model=pmos body=VDD}
C {n2s_pmos3.sym} 390 100 0 0 {name=M2 disp=M2 model=pmos body=VDD}
C {n2s_pmos4.sym} 390 220 0 0 {name=MO disp=MO model=pmos}
C {n2s_sub3.sym} 310 460 0 0 {name=XU1 disp=XU1 model=opamp}
C {n2s_res_v.sym} 520 220 0 0 {name=R1 disp=R1 value=""}
C {n2s_res_v.sym} 520 340 0 0 {name=R2 disp=R2 value=""}
C {n2s_gnd.sym} 120 290 0 0 {name=n2s_g6 lab=VSS}
C {n2s_gnd.sym} 230 290 0 0 {name=n2s_g7 lab=VSS}
C {n2s_vdd.sym} 230 90 0 0 {name=n2s_v8 lab=VDD}
C {n2s_vdd.sym} 530 90 0 0 {name=n2s_v9 lab=VDD}
C {n2s_vdd.sym} 430 90 0 0 {name=n2s_v10 lab=VDD}
C {n2s_gnd.sym} 430 290 0 0 {name=n2s_g11 lab=VSS}
C {n2s_gnd.sym} 530 410 0 0 {name=n2s_g12 lab=VSS}
