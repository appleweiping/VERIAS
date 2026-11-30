v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 270 70 270 80 {lab=VDD}
N 150 70 150 80 {lab=VDD}
N 210 340 210 350 {lab=VSS}
N 310 220 320 220 {lab=P1}
N 100 220 110 220 {lab=Vin}
N 310 110 320 110 {lab=Vout2}
N 270 150 270 190 {lab=Vout2}
N 270 150 320 150 {lab=Vout2}
N 320 110 320 150 {lab=Vout2}
N 270 140 270 150 {lab=Vout2}
N 320 110 330 110 {lab=Vout2}
N 210 270 210 280 {lab=net101}
N 210 260 210 270 {lab=net101}
N 210 260 270 260 {lab=net101}
N 270 250 270 260 {lab=net101}
N 150 270 210 270 {lab=net101}
N 150 250 150 270 {lab=net101}
N 290 180 320 180 {lab=Vout1}
N 290 170 290 180 {lab=Vout1}
N 150 170 290 170 {lab=Vout1}
N 150 170 150 190 {lab=Vout1}
N 150 150 150 170 {lab=Vout1}
N 150 140 150 150 {lab=Vout1}
N 100 150 150 150 {lab=Vout1}
N 100 110 100 150 {lab=Vout1}
N 100 110 110 110 {lab=Vout1}
N 140 70 150 70 {lab=VDD}
N 150 70 210 70 {lab=VDD}
N 210 70 270 70 {lab=VDD}
N 270 70 280 70 {lab=VDD}
C {n2s_iopin.sym} 320 220 0 1 {name=n2s_p1 lab=P1}
C {n2s_iopin.sym} 100 220 0 0 {name=n2s_p2 lab=Vin}
C {n2s_iopin.sym} 320 180 0 1 {name=n2s_p3 lab=Vout1}
C {n2s_iopin.sym} 330 110 0 1 {name=n2s_p4 lab=Vout2}
C {n2s_iopin.sym} 70 70 0 0 {name=n2s_p5 lab=VDD}
C {n2s_iopin.sym} 70 100 0 0 {name=n2s_p6 lab=VSS}
C {n2s_isrc.sym} 190 280 0 0 {name=Iss disp=Iss value=""}
C {n2s_nmos3.sym} 110 190 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 310 190 0 1 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 310 80 0 1 {name=M4 disp=M4 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 110 80 0 0 {name=M3 disp=M3 model=pmos format="@name @pinlist @@s @model"}
C {n2s_gnd.sym} 210 350 0 0 {name=n2s_g7 lab=VSS}
C {n2s_vdd.sym} 210 70 0 0 {name=n2s_v8 lab=VDD}
