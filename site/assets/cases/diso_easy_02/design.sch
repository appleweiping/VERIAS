v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 290 70 290 80 {lab=VDD}
N 100 70 100 80 {lab=VDD}
N 190 350 190 360 {lab=VSS}
N 50 220 60 220 {lab=Vin}
N 340 220 350 220 {lab=Vout}
N 340 180 340 220 {lab=Vout}
N 290 180 340 180 {lab=Vout}
N 330 220 340 220 {lab=Vout}
N 290 180 290 190 {lab=Vout}
N 290 140 290 180 {lab=Vout}
N 100 150 100 190 {lab=MIRROR}
N 100 150 150 150 {lab=MIRROR}
N 150 110 150 150 {lab=MIRROR}
N 100 140 100 150 {lab=MIRROR}
N 150 110 250 110 {lab=MIRROR}
N 140 110 150 110 {lab=MIRROR}
N 190 270 190 290 {lab=net10}
N 190 260 190 270 {lab=net10}
N 190 260 290 260 {lab=net10}
N 290 250 290 260 {lab=net10}
N 100 270 190 270 {lab=net10}
N 100 250 100 270 {lab=net10}
N 90 70 100 70 {lab=VDD}
N 100 70 200 70 {lab=VDD}
N 200 70 290 70 {lab=VDD}
N 290 70 300 70 {lab=VDD}
C {n2s_iopin.sym} 50 220 0 0 {name=n2s_p1 lab=Vin}
C {n2s_iopin.sym} 350 220 0 1 {name=n2s_p2 lab=Vout}
C {n2s_iopin.sym} 20 70 0 0 {name=n2s_p3 lab=VDD}
C {n2s_iopin.sym} 20 100 0 0 {name=n2s_p4 lab=VSS}
C {n2s_nmos3.sym} 60 190 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 250 80 0 0 {name=M4 disp=M4 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 140 80 0 1 {name=M3 disp=M3 model=pmos format="@name @pinlist @@s @model"}
C {n2s_isrc.sym} 170 290 0 0 {name=Iss disp=Iss value=""}
C {n2s_nmos3.sym} 330 190 0 1 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_gnd.sym} 190 360 0 0 {name=n2s_g5 lab=VSS}
C {n2s_vdd.sym} 200 70 0 0 {name=n2s_v6 lab=VDD}
