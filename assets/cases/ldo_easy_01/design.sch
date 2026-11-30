v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 230 90 230 100 {lab=VDD}
N 520 90 520 100 {lab=VDD}
N 430 90 430 100 {lab=VDD}
N 120 400 120 410 {lab=VSS}
N 230 400 230 410 {lab=VSS}
N 430 280 430 290 {lab=VSS}
N 520 520 520 530 {lab=VSS}
N 120 330 120 340 {lab=IBIAS}
N 160 370 170 370 {lab=IBIAS}
N 170 330 170 370 {lab=IBIAS}
N 120 330 170 330 {lab=IBIAS}
N 170 370 190 370 {lab=IBIAS}
N 110 330 120 330 {lab=IBIAS}
N 460 130 480 130 {lab=net3}
N 460 130 460 170 {lab=net3}
N 430 170 460 170 {lab=net3}
N 430 160 430 170 {lab=net3}
N 430 170 430 220 {lab=net3}
N 520 160 520 170 {lab=Vour}
N 520 170 540 170 {lab=Vour}
N 520 170 520 340 {lab=Vour}
N 110 500 310 500 {lab=VREF}
N 520 450 520 460 {lab=net9}
N 370 480 490 480 {lab=net9}
N 490 450 490 480 {lab=net9}
N 490 450 520 450 {lab=net9}
N 520 400 520 450 {lab=net9}
N 300 480 310 480 {lab=net6}
N 300 250 300 480 {lab=net6}
N 300 250 390 250 {lab=net6}
N 270 130 280 130 {lab=net2}
N 230 170 230 340 {lab=net2}
N 230 160 230 170 {lab=net2}
N 230 170 280 170 {lab=net2}
N 280 130 280 170 {lab=net2}
N 280 130 390 130 {lab=net2}
N 220 90 230 90 {lab=VDD}
N 230 90 380 90 {lab=VDD}
N 380 90 430 90 {lab=VDD}
N 430 90 520 90 {lab=VDD}
N 520 90 530 90 {lab=VDD}
C {n2s_iopin.sym} 110 330 0 0 {name=n2s_p1 lab=IBIAS}
C {n2s_iopin.sym} 110 500 0 0 {name=n2s_p2 lab=VREF}
C {n2s_iopin.sym} 540 170 0 1 {name=n2s_p3 lab=Vour}
C {n2s_iopin.sym} 80 90 0 0 {name=n2s_p4 lab=VDD}
C {n2s_iopin.sym} 80 120 0 0 {name=n2s_p5 lab=VSS}
C {n2s_nmos3.sym} 160 340 0 1 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 190 340 0 0 {name=M4 disp=M4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 270 100 0 1 {name=M1 disp=M1 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 480 100 0 0 {name=MP disp=MP model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 390 100 0 0 {name=M2 disp=M2 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 390 220 0 0 {name=MO disp=MO model=pmos format="@name @pinlist @@s @model"}
C {n2s_sub3.sym} 310 460 0 0 {name=XU1 disp=XU1 model=opamp}
C {n2s_res_v.sym} 510 340 0 0 {name=R1 disp=R1 value=""}
C {n2s_res_v.sym} 510 460 0 0 {name=R2 disp=R2 value=""}
C {n2s_gnd.sym} 120 410 0 0 {name=n2s_g6 lab=VSS}
C {n2s_gnd.sym} 230 410 0 0 {name=n2s_g7 lab=VSS}
C {n2s_gnd.sym} 430 290 0 0 {name=n2s_g8 lab=VSS}
C {n2s_gnd.sym} 520 530 0 0 {name=n2s_g9 lab=VSS}
C {n2s_vdd.sym} 380 90 0 0 {name=n2s_v10 lab=VDD}
