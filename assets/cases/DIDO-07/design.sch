v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 400 70 400 80 {lab=VDD}
N 120 70 120 80 {lab=VDD}
N 280 350 280 360 {lab=VSS}
N 70 220 80 220 {lab=Vi1}
N 440 220 450 220 {lab=Vi2}
N 120 250 120 270 {lab=net139}
N 120 270 280 270 {lab=net139}
N 280 270 280 290 {lab=net139}
N 280 270 400 270 {lab=net139}
N 400 250 400 270 {lab=net139}
N 190 320 240 320 {lab=Vcmc}
N 70 150 120 150 {lab=Vo1}
N 120 140 120 150 {lab=Vo1}
N 120 150 120 190 {lab=Vo1}
N 400 140 400 150 {lab=Vo2}
N 400 150 400 190 {lab=Vo2}
N 400 150 450 150 {lab=Vo2}
N 120 70 260 70 {lab=VDD}
N 260 70 400 70 {lab=VDD}
N 160 110 260 110 {lab=VBIAS}
N 250 140 260 140 {lab=VBIAS}
N 260 110 260 140 {lab=VBIAS}
N 260 110 360 110 {lab=VBIAS}
C {n2s_iopin.sym} 250 140 0 0 {name=n2s_p1 lab=VBIAS}
C {n2s_iopin.sym} 190 320 0 0 {name=n2s_p2 lab=Vcmc}
C {n2s_iopin.sym} 70 220 0 0 {name=n2s_p3 lab=Vi1}
C {n2s_iopin.sym} 450 220 0 1 {name=n2s_p4 lab=Vi2}
C {n2s_iopin.sym} 70 150 0 0 {name=n2s_p5 lab=Vo1}
C {n2s_iopin.sym} 450 150 0 1 {name=n2s_p6 lab=Vo2}
C {n2s_iopin.sym} 260 30 0 0 {name=n2s_p7 lab=VDD}
C {n2s_iopin.sym} 260 400 0 0 {name=n2s_p8 lab=VSS}
C {n2s_nmos3.sym} 80 190 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 440 190 0 1 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 240 290 0 0 {name=M5 disp=M5 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 360 80 0 0 {name=M4 disp=M4 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 160 80 0 1 {name=M3 disp=M3 model=pmos format="@name @pinlist @@s @model"}
C {n2s_gnd.sym} 280 360 0 0 {name=n2s_g9 lab=VSS}
C {n2s_vdd.sym} 260 70 0 0 {name=n2s_v10 lab=VDD}
