v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 260 80 260 90 {lab=VDD}
N 510 80 510 90 {lab=VDD}
N 390 80 390 90 {lab=VDD}
N 510 410 510 420 {lab=VSS}
N 390 410 390 420 {lab=VSS}
N 130 210 140 210 {lab=Vint}
N 430 290 470 290 {lab=net18}
N 430 380 470 380 {lab=net23}
N 390 150 390 180 {lab=net7}
N 510 150 510 180 {lab=net8}
N 510 250 520 250 {lab=P2}
N 510 240 510 250 {lab=P2}
N 510 250 510 260 {lab=P2}
N 130 120 220 120 {lab=P1}
N 350 70 350 210 {lab=P3}
N 340 210 350 210 {lab=P3}
N 430 120 460 120 {lab=net4}
N 390 250 390 260 {lab=net4}
N 390 240 390 250 {lab=net4}
N 390 250 440 250 {lab=net4}
N 440 210 440 250 {lab=net4}
N 440 210 460 210 {lab=net4}
N 460 120 460 210 {lab=net4}
N 460 210 470 210 {lab=net4}
N 460 120 470 120 {lab=net4}
N 430 210 440 210 {lab=net4}
N 390 330 390 350 {lab=net16}
N 300 330 390 330 {lab=net16}
N 300 240 300 330 {lab=net16}
N 390 320 390 330 {lab=net16}
N 300 160 300 180 {lab=net10}
N 260 160 300 160 {lab=net10}
N 180 170 180 180 {lab=net10}
N 180 170 260 170 {lab=net10}
N 260 160 260 170 {lab=net10}
N 260 150 260 160 {lab=net10}
N 510 340 510 350 {lab=net17}
N 510 320 510 340 {lab=net17}
N 180 240 180 340 {lab=net17}
N 180 340 510 340 {lab=net17}
N 380 420 390 420 {lab=VSS}
N 390 420 450 420 {lab=VSS}
N 450 420 510 420 {lab=VSS}
N 510 420 520 420 {lab=VSS}
C {n2s_iopin.sym} 130 120 0 0 {name=n2s_p1 lab=P1}
C {n2s_iopin.sym} 520 250 0 1 {name=n2s_p2 lab=P2}
C {n2s_iopin.sym} 350 70 0 0 {name=n2s_p3 lab=P3}
C {n2s_iopin.sym} 130 210 0 0 {name=n2s_p4 lab=Vint}
C {n2s_iopin.sym} 100 70 0 0 {name=n2s_p5 lab=VDD}
C {n2s_iopin.sym} 100 100 0 0 {name=n2s_p6 lab=VSS}
C {n2s_nmos3.sym} 470 350 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 470 180 0 0 {name=M2 disp=M2 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 220 90 0 0 {name=M3 disp=M3 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 430 180 0 1 {name=M4 disp=M4 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 430 260 0 1 {name=M5 disp=M5 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 470 90 0 0 {name=M10 disp=M10 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 430 90 0 1 {name=M6 disp=M6 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 470 260 0 0 {name=MA6 disp=MA6 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 430 350 0 1 {name=M7 disp=M7 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 340 180 0 1 {name=M8 disp=M8 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 140 180 0 0 {name=M9 disp=M9 model=pmos format="@name @pinlist @@s @model"}
C {n2s_vdd.sym} 260 80 0 0 {name=n2s_v7 lab=VDD}
C {n2s_vdd.sym} 510 80 0 0 {name=n2s_v8 lab=VDD}
C {n2s_vdd.sym} 390 80 0 0 {name=n2s_v9 lab=VDD}
C {n2s_gnd.sym} 450 420 0 0 {name=n2s_g10 lab=VSS}
