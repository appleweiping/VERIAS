v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 260 500 260 510 {lab=VSS}
N 410 500 410 510 {lab=VSS}
N 90 110 100 110 {lab=Vout_1}
N 570 110 580 110 {lab=clk}
N 480 470 480 520 {lab=Vramp}
N 450 470 480 470 {lab=Vramp}
N 260 260 260 320 {lab=net16}
N 410 260 410 320 {lab=net17}
N 410 380 410 440 {lab=net19}
N 260 380 260 440 {lab=net20}
N 90 230 220 230 {lab=P2}
N 450 230 580 230 {lab=P3}
N 300 110 310 110 {lab=Vout_2}
N 310 110 310 160 {lab=Vout_2}
N 410 160 410 200 {lab=Vout_2}
N 410 150 410 160 {lab=Vout_2}
N 310 160 410 160 {lab=Vout_2}
N 530 160 580 160 {lab=Vout_2}
N 530 150 530 160 {lab=Vout_2}
N 310 160 310 350 {lab=Vout_2}
N 300 350 310 350 {lab=Vout_2}
N 410 140 410 150 {lab=Vout_2}
N 530 140 530 150 {lab=Vout_2}
N 410 150 530 150 {lab=Vout_2}
N 250 510 260 510 {lab=VSS}
N 260 510 340 510 {lab=VSS}
N 340 510 410 510 {lab=VSS}
N 410 510 420 510 {lab=VSS}
N 90 160 140 160 {lab=P1}
N 140 140 140 150 {lab=P1}
N 140 150 140 160 {lab=P1}
N 140 150 260 150 {lab=P1}
N 260 140 260 150 {lab=P1}
N 260 150 260 170 {lab=P1}
N 260 170 260 200 {lab=P1}
N 260 170 350 170 {lab=P1}
N 350 110 350 170 {lab=P1}
N 350 110 370 110 {lab=P1}
N 350 170 350 350 {lab=P1}
N 350 350 370 350 {lab=P1}
N 140 70 140 80 {lab=net1}
N 140 70 260 70 {lab=net1}
N 260 70 260 80 {lab=net1}
N 260 70 410 70 {lab=net1}
N 410 70 410 80 {lab=net1}
N 410 70 530 70 {lab=net1}
N 530 70 530 80 {lab=net1}
N 200 470 220 470 {lab=Vin}
C {n2s_iopin.sym} 90 160 0 0 {name=n2s_p1 lab=P1}
C {n2s_iopin.sym} 90 230 0 0 {name=n2s_p2 lab=P2}
C {n2s_iopin.sym} 580 230 0 1 {name=n2s_p3 lab=P3}
C {n2s_iopin.sym} 200 470 0 0 {name=n2s_p4 lab=Vin}
C {n2s_iopin.sym} 90 110 0 0 {name=n2s_p5 lab=Vout_1}
C {n2s_iopin.sym} 580 160 0 1 {name=n2s_p6 lab=Vout_2}
C {n2s_iopin.sym} 480 520 0 0 {name=n2s_p7 lab=Vramp}
C {n2s_iopin.sym} 580 110 0 1 {name=n2s_p8 lab=clk}
C {n2s_iopin.sym} 60 60 0 0 {name=n2s_p9 lab=VSS}
C {n2s_nmos3.sym} 300 320 0 1 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 220 440 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 370 320 0 0 {name=M4 disp=M4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 450 440 0 1 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 100 80 0 0 {name=M7 disp=M7 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 220 200 0 0 {name=M5 disp=M5 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 300 80 0 1 {name=Mg_1 disp=Mg_1 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 450 200 0 1 {name=M6 disp=M6 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 370 80 0 0 {name=M10 disp=M10 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 570 80 0 1 {name=Mg_2 disp=Mg_2 model=pmos format="@name @pinlist @@s @model"}
C {n2s_gnd.sym} 340 510 0 0 {name=n2s_g10 lab=VSS}
