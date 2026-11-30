v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 220 70 220 80 {lab=VDD}
N 580 70 580 80 {lab=VDD}
N 120 70 120 80 {lab=VDD}
N 490 70 490 80 {lab=VDD}
N 380 480 380 490 {lab=VSS}
N 580 260 580 270 {lab=VSS}
N 120 260 120 270 {lab=VSS}
N 620 110 630 110 {lab=CLK_1}
N 70 110 80 110 {lab=CLK_2}
N 330 450 330 500 {lab=CLK_3}
N 330 450 340 450 {lab=CLK_3}
N 220 260 220 320 {lab=net44}
N 490 260 490 320 {lab=net48}
N 70 350 180 350 {lab=Inn}
N 530 350 630 350 {lab=Inp}
N 220 380 220 400 {lab=net39}
N 220 400 380 400 {lab=net39}
N 490 380 490 390 {lab=net39}
N 380 390 490 390 {lab=net39}
N 380 390 380 400 {lab=net39}
N 380 400 380 420 {lab=net39}
N 220 140 220 180 {lab=net42}
N 220 180 220 190 {lab=net42}
N 220 180 290 180 {lab=net42}
N 290 180 290 230 {lab=net42}
N 290 230 440 230 {lab=net42}
N 440 230 450 230 {lab=net42}
N 440 110 440 230 {lab=net42}
N 440 110 450 110 {lab=net42}
N 120 190 120 200 {lab=net42}
N 220 190 220 200 {lab=net42}
N 120 190 220 190 {lab=net42}
N 120 140 120 190 {lab=net42}
N 490 160 490 190 {lab=net43}
N 490 140 490 160 {lab=net43}
N 280 160 490 160 {lab=net43}
N 490 190 580 190 {lab=net43}
N 490 190 490 200 {lab=net43}
N 260 110 280 110 {lab=net43}
N 280 110 280 160 {lab=net43}
N 580 140 580 190 {lab=net43}
N 580 190 580 200 {lab=net43}
N 270 160 280 160 {lab=net43}
N 270 160 270 230 {lab=net43}
N 260 230 270 230 {lab=net43}
N 110 70 120 70 {lab=VDD}
N 120 70 220 70 {lab=VDD}
N 220 70 350 70 {lab=VDD}
N 350 70 490 70 {lab=VDD}
N 490 70 580 70 {lab=VDD}
N 580 70 590 70 {lab=VDD}
C {n2s_iopin.sym} 630 110 0 1 {name=n2s_p1 lab=CLK_1}
C {n2s_iopin.sym} 70 110 0 0 {name=n2s_p2 lab=CLK_2}
C {n2s_iopin.sym} 330 500 0 0 {name=n2s_p3 lab=CLK_3}
C {n2s_iopin.sym} 70 350 0 0 {name=n2s_p4 lab=Inn}
C {n2s_iopin.sym} 630 350 0 1 {name=n2s_p5 lab=Inp}
C {n2s_iopin.sym} 0 70 0 0 {name=n2s_p6 lab=VDD}
C {n2s_iopin.sym} 0 100 0 0 {name=n2s_p7 lab=VSS}
C {n2s_nmos3.sym} 340 420 0 0 {name=Mui1 disp=Mui1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 260 200 0 1 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 180 320 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 450 200 0 0 {name=M4 disp=M4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 260 80 0 1 {name=M7 disp=M7 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 530 320 0 1 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 620 80 0 1 {name=M6 disp=M6 model=pmos format="@name @pinlist @@s @model"}
C {n2s_cap_v.sym} 570 200 0 0 {name=CL_1 disp=CL_1 value=""}
C {n2s_cap_v.sym} 110 260 2 1 {name=CL_2 disp=CL_2 value=""}
C {n2s_pmos3.sym} 80 80 0 0 {name=M5 disp=M5 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 450 80 0 0 {name=M8 disp=M8 model=pmos format="@name @pinlist @@s @model"}
C {n2s_gnd.sym} 380 490 0 0 {name=n2s_g8 lab=VSS}
C {n2s_gnd.sym} 580 270 0 0 {name=n2s_g9 lab=VSS}
C {n2s_gnd.sym} 120 270 0 0 {name=n2s_g10 lab=VSS}
C {n2s_vdd.sym} 350 70 0 0 {name=n2s_v11 lab=VDD}
