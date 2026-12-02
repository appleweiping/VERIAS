v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 300 80 300 90 {lab=VDD}
N 700 80 700 90 {lab=VDD}
N 580 80 580 90 {lab=VDD}
N 140 510 140 520 {lab=VSS}
N 300 510 300 520 {lab=VSS}
N 580 270 580 280 {lab=VSS}
N 700 510 700 520 {lab=VSS}
N 400 230 410 230 {lab=net6}
N 400 190 400 230 {lab=net6}
N 400 190 530 190 {lab=net6}
N 530 190 530 240 {lab=net6}
N 530 240 540 240 {lab=net6}
N 190 480 260 480 {lab=IBIAS}
N 140 440 140 450 {lab=IBIAS}
N 130 440 140 440 {lab=IBIAS}
N 140 440 190 440 {lab=IBIAS}
N 190 440 190 480 {lab=IBIAS}
N 180 480 190 480 {lab=IBIAS}
N 630 120 660 120 {lab=net3}
N 630 120 630 160 {lab=net3}
N 580 160 630 160 {lab=net3}
N 580 150 580 160 {lab=net3}
N 580 160 580 210 {lab=net3}
N 700 150 700 160 {lab=Vour}
N 700 160 720 160 {lab=Vour}
N 700 160 700 330 {lab=Vour}
N 130 250 410 250 {lab=VREF}
N 470 230 520 230 {lab=net9}
N 520 230 520 400 {lab=net9}
N 520 400 700 400 {lab=net9}
N 700 400 700 450 {lab=net9}
N 700 390 700 400 {lab=net9}
N 340 120 350 120 {lab=net2}
N 300 160 300 450 {lab=net2}
N 300 150 300 160 {lab=net2}
N 300 160 350 160 {lab=net2}
N 350 120 350 160 {lab=net2}
N 350 120 540 120 {lab=net2}
N 290 80 300 80 {lab=VDD}
N 300 80 500 80 {lab=VDD}
N 500 80 580 80 {lab=VDD}
N 580 80 700 80 {lab=VDD}
N 700 80 710 80 {lab=VDD}
N 130 520 140 520 {lab=VSS}
N 140 520 300 520 {lab=VSS}
N 300 520 420 520 {lab=VSS}
N 420 520 700 520 {lab=VSS}
N 700 520 710 520 {lab=VSS}
C {n2s_iopin.sym} 130 440 0 0 {name=n2s_p1 lab=IBIAS}
C {n2s_iopin.sym} 130 250 0 0 {name=n2s_p2 lab=VREF}
C {n2s_iopin.sym} 720 160 0 1 {name=n2s_p3 lab=Vour}
C {n2s_iopin.sym} 430 50 0 0 {name=n2s_p4 lab=VDD}
C {n2s_iopin.sym} 430 560 0 0 {name=n2s_p5 lab=VSS}
C {n2s_nmos3.sym} 180 450 0 1 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 260 450 0 0 {name=M4 disp=M4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 340 90 0 1 {name=M1 disp=M1 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 660 90 0 0 {name=MP disp=MP model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 540 90 0 0 {name=M2 disp=M2 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 540 210 0 0 {name=MO disp=MO model=pmos format="@name @pinlist @@s @model"}
C {n2s_sub3.sym} 410 210 0 0 {name=XU1 disp=XU1 model=opamp}
C {n2s_res_v.sym} 690 330 0 0 {name=R1 disp=R1 value=""}
C {n2s_res_v.sym} 690 450 0 0 {name=R2 disp=R2 value=""}
C {n2s_gnd.sym} 580 280 0 0 {name=n2s_g6 lab=VSS}
C {n2s_vdd.sym} 500 80 0 0 {name=n2s_v7 lab=VDD}
C {n2s_gnd.sym} 420 520 0 0 {name=n2s_g8 lab=VSS}
