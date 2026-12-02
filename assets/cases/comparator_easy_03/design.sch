v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 310 360 310 370 {lab=VSS}
N 310 230 310 240 {lab=VSS}
N 210 230 210 240 {lab=VSS}
N 90 120 100 120 {lab=RST_2}
N 90 200 100 200 {lab=Vsense}
N 260 330 270 330 {lab=RST_1}
N 260 330 260 380 {lab=RST_1}
N 140 230 140 380 {lab=Vramp}
N 310 290 310 300 {lab=Vout}
N 310 160 310 170 {lab=Vout}
N 310 150 310 160 {lab=Vout}
N 280 160 310 160 {lab=Vout}
N 280 160 280 290 {lab=Vout}
N 280 290 310 290 {lab=Vout}
N 310 290 330 290 {lab=Vout}
N 310 80 310 90 {lab=net1}
N 140 80 310 80 {lab=net1}
N 140 80 140 90 {lab=net1}
N 210 160 210 170 {lab=net3}
N 140 160 140 170 {lab=net3}
N 140 160 210 160 {lab=net3}
N 210 120 210 160 {lab=net3}
N 210 120 270 120 {lab=net3}
N 140 150 140 160 {lab=net3}
C {n2s_iopin.sym} 260 380 0 0 {name=n2s_p1 lab=RST_1}
C {n2s_iopin.sym} 90 120 0 0 {name=n2s_p2 lab=RST_2}
C {n2s_iopin.sym} 330 290 0 1 {name=n2s_p3 lab=Vout}
C {n2s_iopin.sym} 140 380 0 0 {name=n2s_p4 lab=Vramp}
C {n2s_iopin.sym} 90 200 0 0 {name=n2s_p5 lab=Vsense}
C {n2s_iopin.sym} 60 80 0 0 {name=n2s_p6 lab=VSS}
C {n2s_nmos3.sym} 270 300 0 0 {name=M4 disp=M4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 100 170 0 0 {name=Mcomp disp=Mcomp model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 270 90 0 0 {name=M3 disp=M3 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 100 90 0 0 {name=M2 disp=M2 model=pmos format="@name @pinlist @@s @model"}
C {n2s_cap_v.sym} 300 170 0 0 {name=Cload disp=Cload value=""}
C {n2s_cap_v.sym} 200 230 2 1 {name=C1 disp=C1 value=""}
C {n2s_gnd.sym} 310 370 0 0 {name=n2s_g7 lab=VSS}
C {n2s_gnd.sym} 310 240 0 0 {name=n2s_g8 lab=VSS}
C {n2s_gnd.sym} 210 240 0 0 {name=n2s_g9 lab=VSS}
