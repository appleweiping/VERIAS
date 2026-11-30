v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 280 90 280 100 {lab=VDD}
N 120 90 120 100 {lab=VDD}
N 440 90 440 100 {lab=VDD}
N 280 400 280 410 {lab=VSS}
N 440 400 440 410 {lab=VSS}
N 70 250 80 250 {lab=Vin-}
N 340 370 400 370 {lab=Vbias}
N 340 370 340 420 {lab=Vbias}
N 320 370 340 370 {lab=Vbias}
N 320 250 450 250 {lab=Vin+}
N 120 170 120 220 {lab=net27}
N 120 160 120 170 {lab=net27}
N 120 170 170 170 {lab=net27}
N 170 130 170 170 {lab=net27}
N 170 130 240 130 {lab=net27}
N 160 130 170 130 {lab=net27}
N 280 170 280 220 {lab=net30}
N 280 160 280 170 {lab=net30}
N 280 170 320 170 {lab=net30}
N 320 130 320 170 {lab=net30}
N 320 130 400 130 {lab=net30}
N 280 290 280 340 {lab=net29}
N 120 290 280 290 {lab=net29}
N 120 280 120 290 {lab=net29}
N 280 280 280 290 {lab=net29}
N 440 330 440 340 {lab=Vout}
N 440 160 440 330 {lab=Vout}
N 440 330 450 330 {lab=Vout}
N 110 90 120 90 {lab=VDD}
N 120 90 280 90 {lab=VDD}
N 280 90 440 90 {lab=VDD}
N 440 90 450 90 {lab=VDD}
C {n2s_iopin.sym} 340 420 0 0 {name=n2s_p1 lab=Vbias}
C {n2s_iopin.sym} 450 250 0 1 {name=n2s_p2 lab=Vin+}
C {n2s_iopin.sym} 70 250 0 0 {name=n2s_p3 lab=Vin-}
C {n2s_iopin.sym} 450 330 0 1 {name=n2s_p4 lab=Vout}
C {n2s_iopin.sym} 40 90 0 0 {name=n2s_p5 lab=VDD}
C {n2s_iopin.sym} 40 120 0 0 {name=n2s_p6 lab=VSS}
C {n2s_nmos3.sym} 320 220 0 1 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 320 340 0 1 {name=M5 disp=M5 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 400 340 0 0 {name=M7 disp=M7 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 240 100 0 0 {name=M4 disp=M4 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 160 100 0 1 {name=M3 disp=M3 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 400 100 0 0 {name=M6 disp=M6 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 80 220 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_gnd.sym} 280 410 0 0 {name=n2s_g7 lab=VSS}
C {n2s_gnd.sym} 440 410 0 0 {name=n2s_g8 lab=VSS}
C {n2s_vdd.sym} 280 90 0 0 {name=n2s_v9 lab=VDD}
