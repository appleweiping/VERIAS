v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 360 80 360 90 {lab=VDD}
N 120 80 120 90 {lab=VDD}
N 280 370 280 380 {lab=VSS}
N 70 240 80 240 {lab=Vi1}
N 400 240 410 240 {lab=Vi2}
N 230 340 240 340 {lab=Vcmc}
N 230 340 230 390 {lab=Vcmc}
N 120 190 120 210 {lab=Vo1}
N 70 190 120 190 {lab=Vo1}
N 120 150 120 190 {lab=Vo1}
N 360 190 360 210 {lab=Vo2}
N 360 150 360 190 {lab=Vo2}
N 360 190 410 190 {lab=Vo2}
N 70 130 80 130 {lab=VBIAS}
N 80 130 80 160 {lab=VBIAS}
N 80 160 170 160 {lab=VBIAS}
N 170 120 170 160 {lab=VBIAS}
N 170 120 320 120 {lab=VBIAS}
N 160 120 170 120 {lab=VBIAS}
N 280 290 280 310 {lab=net139}
N 280 280 280 290 {lab=net139}
N 280 280 360 280 {lab=net139}
N 360 270 360 280 {lab=net139}
N 120 290 280 290 {lab=net139}
N 120 270 120 290 {lab=net139}
N 110 80 120 80 {lab=VDD}
N 120 80 240 80 {lab=VDD}
N 240 80 360 80 {lab=VDD}
N 360 80 370 80 {lab=VDD}
C {n2s_iopin.sym} 70 130 0 0 {name=n2s_p1 lab=VBIAS}
C {n2s_iopin.sym} 230 390 0 0 {name=n2s_p2 lab=Vcmc}
C {n2s_iopin.sym} 70 240 0 0 {name=n2s_p3 lab=Vi1}
C {n2s_iopin.sym} 410 240 0 1 {name=n2s_p4 lab=Vi2}
C {n2s_iopin.sym} 70 190 0 0 {name=n2s_p5 lab=Vo1}
C {n2s_iopin.sym} 410 190 0 1 {name=n2s_p6 lab=Vo2}
C {n2s_iopin.sym} 40 80 0 0 {name=n2s_p7 lab=VDD}
C {n2s_iopin.sym} 40 110 0 0 {name=n2s_p8 lab=VSS}
C {n2s_nmos3.sym} 80 210 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 400 210 0 1 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 240 310 0 0 {name=M5 disp=M5 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 320 90 0 0 {name=M4 disp=M4 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 160 90 0 1 {name=M3 disp=M3 model=pmos format="@name @pinlist @@s @model"}
C {n2s_gnd.sym} 280 380 0 0 {name=n2s_g9 lab=VSS}
C {n2s_vdd.sym} 240 80 0 0 {name=n2s_v10 lab=VDD}
