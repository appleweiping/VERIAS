v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 50 230 60 230 {lab=P1}
N 330 230 390 230 {lab=Vn}
N 100 150 100 200 {lab=net6}
N 100 150 150 150 {lab=net6}
N 150 110 150 150 {lab=net6}
N 100 140 100 150 {lab=net6}
N 150 110 250 110 {lab=net6}
N 140 110 150 110 {lab=net6}
N 100 70 100 80 {lab=VDD}
N 290 70 290 80 {lab=VDD}
N 100 260 100 280 {lab=TAIL}
N 100 280 190 280 {lab=TAIL}
N 190 280 190 310 {lab=TAIL}
N 190 280 290 280 {lab=TAIL}
N 290 260 290 280 {lab=TAIL}
N 190 370 190 380 {lab=VSS}
N 190 370 420 370 {lab=VSS}
N 190 380 220 380 {lab=VSS}
N 290 140 290 190 {lab=Vout}
N 290 190 290 200 {lab=Vout}
N 290 190 420 190 {lab=Vout}
N 420 190 420 290 {lab=Vout}
N 420 290 420 310 {lab=Vout}
N 420 290 430 290 {lab=Vout}
N 100 70 200 70 {lab=VDD}
N 200 70 290 70 {lab=VDD}
C {n2s_iopin.sym} 50 230 0 0 {name=n2s_p1 lab=P1}
C {n2s_iopin.sym} 390 230 0 1 {name=n2s_p2 lab=Vn}
C {n2s_iopin.sym} 430 290 0 1 {name=n2s_p3 lab=Vout}
C {n2s_iopin.sym} 20 70 0 0 {name=n2s_p4 lab=VDD}
C {n2s_iopin.sym} 20 100 0 0 {name=n2s_p5 lab=VSS}
C {n2s_pmos3.sym} 250 80 0 0 {name=Ma disp=Ma model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 140 80 0 1 {name=M1 disp=M1 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 330 200 0 1 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 60 200 0 0 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_isrc.sym} 170 310 0 0 {name=Iss disp=Iss value=""}
C {n2s_cap_v.sym} 410 310 0 0 {name=C1 disp=C1 value=""}
C {n2s_gnd.sym} 220 380 0 0 {name=n2s_g6 lab=VSS}
C {n2s_vdd.sym} 200 70 0 0 {name=n2s_v7 lab=VDD}
