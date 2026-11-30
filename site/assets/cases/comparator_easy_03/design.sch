v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 320 270 320 280 {lab=VSS}
N 380 270 380 280 {lab=VSS}
N 220 200 220 210 {lab=VSS}
N 90 150 100 150 {lab=RST_2}
N 140 270 140 290 {lab=Vramp}
N 90 240 100 240 {lab=Vsense}
N 270 240 280 240 {lab=RST_1}
N 270 240 270 290 {lab=RST_1}
N 320 200 380 200 {lab=Vout}
N 380 200 380 210 {lab=Vout}
N 380 190 380 200 {lab=Vout}
N 380 190 400 190 {lab=Vout}
N 320 200 320 210 {lab=Vout}
N 320 180 320 200 {lab=Vout}
N 320 110 320 120 {lab=net1}
N 140 110 320 110 {lab=net1}
N 140 110 140 120 {lab=net1}
N 190 150 190 200 {lab=net3}
N 190 150 280 150 {lab=net3}
N 190 200 200 200 {lab=net3}
N 200 200 200 280 {lab=net3}
N 200 280 220 280 {lab=net3}
N 220 270 220 280 {lab=net3}
N 140 200 190 200 {lab=net3}
N 140 200 140 210 {lab=net3}
N 140 180 140 200 {lab=net3}
N 310 280 320 280 {lab=VSS}
N 320 280 350 280 {lab=VSS}
N 350 280 380 280 {lab=VSS}
N 380 280 390 280 {lab=VSS}
C {n2s_iopin.sym} 270 290 0 0 {name=n2s_p1 lab=RST_1}
C {n2s_iopin.sym} 90 150 0 0 {name=n2s_p2 lab=RST_2}
C {n2s_iopin.sym} 400 190 0 1 {name=n2s_p3 lab=Vout}
C {n2s_iopin.sym} 140 290 0 0 {name=n2s_p4 lab=Vramp}
C {n2s_iopin.sym} 90 240 0 0 {name=n2s_p5 lab=Vsense}
C {n2s_iopin.sym} 60 110 0 0 {name=n2s_p6 lab=VSS}
C {n2s_nmos3.sym} 280 210 0 0 {name=M4 disp=M4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 100 210 0 0 {name=Mcomp disp=Mcomp model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 280 120 0 0 {name=M3 disp=M3 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 100 120 0 0 {name=M2 disp=M2 model=pmos format="@name @pinlist @@s @model"}
C {n2s_cap_v.sym} 370 210 0 0 {name=Cload disp=Cload value=""}
C {n2s_cap_v.sym} 210 210 0 0 {name=C1 disp=C1 value=""}
C {n2s_gnd.sym} 220 200 2 0 {name=n2s_g7 lab=VSS}
C {n2s_gnd.sym} 350 280 0 0 {name=n2s_g8 lab=VSS}
