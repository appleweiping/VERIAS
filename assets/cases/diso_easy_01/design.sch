v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 290 90 290 100 {lab=VDD}
N 100 90 100 100 {lab=VDD}
N 190 370 190 380 {lab=VSS}
N 380 280 380 290 {lab=VSS}
N 50 250 60 250 {lab=P1}
N 390 210 400 210 {lab=Vn}
N 390 190 390 210 {lab=Vn}
N 340 190 390 190 {lab=Vn}
N 340 190 340 250 {lab=Vn}
N 330 250 340 250 {lab=Vn}
N 290 170 380 170 {lab=Vout}
N 290 160 290 170 {lab=Vout}
N 290 170 290 220 {lab=Vout}
N 380 170 380 220 {lab=Vout}
N 380 170 400 170 {lab=Vout}
N 400 170 400 190 {lab=Vout}
N 400 190 410 190 {lab=Vout}
N 100 170 100 220 {lab=net6}
N 100 170 150 170 {lab=net6}
N 150 130 150 170 {lab=net6}
N 100 160 100 170 {lab=net6}
N 150 130 250 130 {lab=net6}
N 140 130 150 130 {lab=net6}
N 90 90 100 90 {lab=VDD}
N 100 90 200 90 {lab=VDD}
N 200 90 290 90 {lab=VDD}
N 290 90 300 90 {lab=VDD}
N 100 280 100 300 {lab=TAIL}
N 100 300 190 300 {lab=TAIL}
N 190 300 190 310 {lab=TAIL}
N 190 300 290 300 {lab=TAIL}
N 290 280 290 300 {lab=TAIL}
C {n2s_iopin.sym} 50 250 0 0 {name=n2s_p1 lab=P1}
C {n2s_iopin.sym} 400 210 0 1 {name=n2s_p2 lab=Vn}
C {n2s_iopin.sym} 410 190 0 1 {name=n2s_p3 lab=Vout}
C {n2s_iopin.sym} 20 90 0 0 {name=n2s_p4 lab=VDD}
C {n2s_iopin.sym} 20 120 0 0 {name=n2s_p5 lab=VSS}
C {n2s_pmos3.sym} 250 100 0 0 {name=Ma disp=Ma model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 140 100 0 1 {name=M1 disp=M1 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 330 220 0 1 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 60 220 0 0 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_isrc.sym} 170 310 0 0 {name=Iss disp=Iss value=""}
C {n2s_cap_v.sym} 370 220 0 0 {name=C1 disp=C1 value=""}
C {n2s_gnd.sym} 190 380 0 0 {name=n2s_g6 lab=VSS}
C {n2s_gnd.sym} 380 290 0 0 {name=n2s_g7 lab=VSS}
C {n2s_vdd.sym} 200 90 0 0 {name=n2s_v8 lab=VDD}
