v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 310 90 310 100 {lab=VDD}
N 100 90 100 100 {lab=VDD}
N 410 90 410 100 {lab=VDD}
N 190 400 190 410 {lab=VSS}
N 410 400 410 410 {lab=VSS}
N 50 250 60 250 {lab=Vin-}
N 350 250 420 250 {lab=Vin+}
N 310 170 310 220 {lab=net30}
N 310 170 350 170 {lab=net30}
N 350 130 350 170 {lab=net30}
N 350 130 370 130 {lab=net30}
N 310 160 310 170 {lab=net30}
N 410 160 410 330 {lab=Vout}
N 410 330 410 340 {lab=Vout}
N 410 330 420 330 {lab=Vout}
N 250 370 370 370 {lab=Vbias}
N 230 370 250 370 {lab=Vbias}
N 250 370 250 420 {lab=Vbias}
N 100 170 100 220 {lab=net27}
N 100 170 150 170 {lab=net27}
N 150 130 150 170 {lab=net27}
N 100 160 100 170 {lab=net27}
N 150 130 270 130 {lab=net27}
N 140 130 150 130 {lab=net27}
N 190 300 190 340 {lab=net29}
N 190 290 190 300 {lab=net29}
N 100 290 190 290 {lab=net29}
N 100 280 100 290 {lab=net29}
N 190 300 310 300 {lab=net29}
N 310 280 310 300 {lab=net29}
N 90 90 100 90 {lab=VDD}
N 100 90 260 90 {lab=VDD}
N 260 90 310 90 {lab=VDD}
N 310 90 410 90 {lab=VDD}
N 410 90 420 90 {lab=VDD}
C {n2s_iopin.sym} 250 420 0 0 {name=n2s_p1 lab=Vbias}
C {n2s_iopin.sym} 420 250 0 1 {name=n2s_p2 lab=Vin+}
C {n2s_iopin.sym} 50 250 0 0 {name=n2s_p3 lab=Vin-}
C {n2s_iopin.sym} 420 330 0 1 {name=n2s_p4 lab=Vout}
C {n2s_iopin.sym} 20 90 0 0 {name=n2s_p5 lab=VDD}
C {n2s_iopin.sym} 20 120 0 0 {name=n2s_p6 lab=VSS}
C {n2s_nmos3.sym} 350 220 0 1 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 230 340 0 1 {name=M5 disp=M5 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 370 340 0 0 {name=M7 disp=M7 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 270 100 0 0 {name=M4 disp=M4 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 140 100 0 1 {name=M3 disp=M3 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 370 100 0 0 {name=M6 disp=M6 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 60 220 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_gnd.sym} 190 410 0 0 {name=n2s_g7 lab=VSS}
C {n2s_gnd.sym} 410 410 0 0 {name=n2s_g8 lab=VSS}
C {n2s_vdd.sym} 260 90 0 0 {name=n2s_v9 lab=VDD}
