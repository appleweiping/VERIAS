v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 220 200 220 210 {lab=VDD}
N 460 70 460 80 {lab=VDD}
N 220 70 220 80 {lab=VDD}
N 460 200 460 210 {lab=VDD}
N 350 600 350 610 {lab=VSS}
N 540 380 540 390 {lab=VSS}
N 120 380 120 390 {lab=VSS}
N 220 380 220 440 {lab=net44}
N 460 380 460 440 {lab=net48}
N 500 110 560 110 {lab=CLK_1}
N 100 110 180 110 {lab=CLK_2}
N 100 470 180 470 {lab=Inn}
N 500 470 560 470 {lab=Inp}
N 100 570 310 570 {lab=CLK_3}
N 210 70 220 70 {lab=VDD}
N 220 70 340 70 {lab=VDD}
N 340 70 460 70 {lab=VDD}
N 460 70 470 70 {lab=VDD}
N 220 500 220 520 {lab=net39}
N 220 520 350 520 {lab=net39}
N 350 520 350 540 {lab=net39}
N 350 520 460 520 {lab=net39}
N 460 500 460 520 {lab=net39}
N 120 310 120 320 {lab=net42}
N 120 310 220 310 {lab=net42}
N 190 140 190 280 {lab=net42}
N 190 140 220 140 {lab=net42}
N 190 280 220 280 {lab=net42}
N 220 270 220 280 {lab=net42}
N 220 280 220 290 {lab=net42}
N 220 290 220 310 {lab=net42}
N 220 290 410 290 {lab=net42}
N 220 310 220 320 {lab=net42}
N 410 240 410 290 {lab=net42}
N 410 240 420 240 {lab=net42}
N 410 290 410 350 {lab=net42}
N 410 350 420 350 {lab=net42}
N 260 240 270 240 {lab=net43}
N 260 350 270 350 {lab=net43}
N 270 160 270 240 {lab=net43}
N 270 160 460 160 {lab=net43}
N 270 240 270 350 {lab=net43}
N 460 140 460 160 {lab=net43}
N 460 160 490 160 {lab=net43}
N 460 270 460 280 {lab=net43}
N 460 280 460 310 {lab=net43}
N 460 280 490 280 {lab=net43}
N 460 310 460 320 {lab=net43}
N 460 310 540 310 {lab=net43}
N 490 160 490 280 {lab=net43}
N 540 310 540 320 {lab=net43}
C {n2s_iopin.sym} 560 110 0 1 {name=n2s_p1 lab=CLK_1}
C {n2s_iopin.sym} 100 110 0 0 {name=n2s_p2 lab=CLK_2}
C {n2s_iopin.sym} 100 570 0 0 {name=n2s_p3 lab=CLK_3}
C {n2s_iopin.sym} 100 470 0 0 {name=n2s_p4 lab=Inn}
C {n2s_iopin.sym} 560 470 0 1 {name=n2s_p5 lab=Inp}
C {n2s_iopin.sym} 330 30 0 0 {name=n2s_p6 lab=VDD}
C {n2s_iopin.sym} 330 650 0 0 {name=n2s_p7 lab=VSS}
C {n2s_nmos3.sym} 310 540 0 0 {name=Mui1 disp=Mui1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 260 320 0 1 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 180 440 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 420 320 0 0 {name=M4 disp=M4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 260 210 0 1 {name=M7 disp=M7 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 500 440 0 1 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 500 80 0 1 {name=M6 disp=M6 model=pmos format="@name @pinlist @@s @model"}
C {n2s_cap_v.sym} 530 320 0 0 {name=CL_1 disp=CL_1 value=""}
C {n2s_cap_v.sym} 110 380 2 1 {name=CL_2 disp=CL_2 value=""}
C {n2s_pmos3.sym} 180 80 0 0 {name=M5 disp=M5 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 420 210 0 0 {name=M8 disp=M8 model=pmos format="@name @pinlist @@s @model"}
C {n2s_gnd.sym} 350 610 0 0 {name=n2s_g8 lab=VSS}
C {n2s_vdd.sym} 220 200 0 0 {name=n2s_v9 lab=VDD}
C {n2s_gnd.sym} 540 390 0 0 {name=n2s_g10 lab=VSS}
C {n2s_gnd.sym} 120 390 0 0 {name=n2s_g11 lab=VSS}
C {n2s_vdd.sym} 460 200 0 0 {name=n2s_v12 lab=VDD}
C {n2s_vdd.sym} 340 70 0 0 {name=n2s_v13 lab=VDD}
