v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 290 80 290 90 {lab=VDD}
N 100 80 100 90 {lab=VDD}
N 190 390 190 400 {lab=VSS}
N 430 270 430 280 {lab=VSS}
N 50 240 60 240 {lab=P1}
N 330 240 340 240 {lab=Vn}
N 290 150 290 200 {lab=Vout}
N 290 200 430 200 {lab=Vout}
N 290 200 290 210 {lab=Vout}
N 430 200 450 200 {lab=Vout}
N 430 200 430 210 {lab=Vout}
N 100 160 100 210 {lab=net6}
N 100 160 150 160 {lab=net6}
N 150 120 150 160 {lab=net6}
N 100 150 100 160 {lab=net6}
N 150 120 250 120 {lab=net6}
N 140 120 150 120 {lab=net6}
N 190 290 190 330 {lab=TAIL}
N 190 280 190 290 {lab=TAIL}
N 100 280 190 280 {lab=TAIL}
N 100 270 100 280 {lab=TAIL}
N 190 290 290 290 {lab=TAIL}
N 290 270 290 290 {lab=TAIL}
N 90 80 100 80 {lab=VDD}
N 100 80 200 80 {lab=VDD}
N 200 80 290 80 {lab=VDD}
N 290 80 300 80 {lab=VDD}
C {n2s_iopin.sym} 50 240 0 0 {name=n2s_p1 lab=P1}
C {n2s_iopin.sym} 340 240 0 1 {name=n2s_p2 lab=Vn}
C {n2s_iopin.sym} 450 200 0 1 {name=n2s_p3 lab=Vout}
C {n2s_iopin.sym} 20 80 0 0 {name=n2s_p4 lab=VDD}
C {n2s_iopin.sym} 20 110 0 0 {name=n2s_p5 lab=VSS}
C {n2s_pmos3.sym} 250 90 0 0 {name=Ma disp=Ma model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 140 90 0 1 {name=M1 disp=M1 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 330 210 0 1 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 60 210 0 0 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_isrc.sym} 170 330 0 0 {name=Iss disp=Iss value=""}
C {n2s_cap_v.sym} 420 210 0 0 {name=C1 disp=C1 value=""}
C {n2s_gnd.sym} 190 400 0 0 {name=n2s_g6 lab=VSS}
C {n2s_gnd.sym} 430 280 0 0 {name=n2s_g7 lab=VSS}
C {n2s_vdd.sym} 200 80 0 0 {name=n2s_v8 lab=VDD}
