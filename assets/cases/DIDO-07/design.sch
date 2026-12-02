v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 320 80 320 90 {lab=VDD}
N 200 80 200 90 {lab=VDD}
N 120 370 120 380 {lab=VSS}
N 70 340 80 340 {lab=Vcmc}
N 360 240 370 240 {lab=Vi2}
N 320 170 320 210 {lab=Vo2}
N 320 170 370 170 {lab=Vo2}
N 320 150 320 170 {lab=Vo2}
N 70 240 160 240 {lab=Vi1}
N 330 190 370 190 {lab=Vo1}
N 330 180 330 190 {lab=Vo1}
N 200 180 330 180 {lab=Vo1}
N 200 150 200 180 {lab=Vo1}
N 200 180 200 210 {lab=Vo1}
N 240 120 250 120 {lab=VBIAS}
N 70 130 160 130 {lab=VBIAS}
N 160 130 160 160 {lab=VBIAS}
N 160 160 250 160 {lab=VBIAS}
N 250 120 250 160 {lab=VBIAS}
N 250 120 280 120 {lab=VBIAS}
N 120 290 120 310 {lab=net139}
N 120 290 200 290 {lab=net139}
N 200 280 200 290 {lab=net139}
N 200 280 320 280 {lab=net139}
N 320 270 320 280 {lab=net139}
N 200 270 200 280 {lab=net139}
N 190 80 200 80 {lab=VDD}
N 200 80 260 80 {lab=VDD}
N 260 80 320 80 {lab=VDD}
N 320 80 330 80 {lab=VDD}
C {n2s_iopin.sym} 70 130 0 0 {name=n2s_p1 lab=VBIAS}
C {n2s_iopin.sym} 70 340 0 0 {name=n2s_p2 lab=Vcmc}
C {n2s_iopin.sym} 70 240 0 0 {name=n2s_p3 lab=Vi1}
C {n2s_iopin.sym} 370 240 0 1 {name=n2s_p4 lab=Vi2}
C {n2s_iopin.sym} 370 190 0 1 {name=n2s_p5 lab=Vo1}
C {n2s_iopin.sym} 370 170 0 1 {name=n2s_p6 lab=Vo2}
C {n2s_iopin.sym} 220 50 0 0 {name=n2s_p7 lab=VDD}
C {n2s_iopin.sym} 220 410 0 0 {name=n2s_p8 lab=VSS}
C {n2s_nmos3.sym} 160 210 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 360 210 0 1 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 80 310 0 0 {name=M5 disp=M5 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 280 90 0 0 {name=M4 disp=M4 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 240 90 0 1 {name=M3 disp=M3 model=pmos format="@name @pinlist @@s @model"}
C {n2s_gnd.sym} 120 380 0 0 {name=n2s_g9 lab=VSS}
C {n2s_vdd.sym} 260 80 0 0 {name=n2s_v10 lab=VDD}
