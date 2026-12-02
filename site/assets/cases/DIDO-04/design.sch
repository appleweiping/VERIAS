v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 340 80 340 90 {lab=VDD}
N 220 80 220 90 {lab=VDD}
N 120 370 120 380 {lab=VSS}
N 380 240 390 240 {lab=P1}
N 90 240 180 240 {lab=Vin}
N 340 160 340 200 {lab=Vout2}
N 340 200 390 200 {lab=Vout2}
N 340 200 340 210 {lab=Vout2}
N 290 160 340 160 {lab=Vout2}
N 290 120 290 160 {lab=Vout2}
N 290 120 300 120 {lab=Vout2}
N 340 150 340 160 {lab=Vout2}
N 260 120 270 120 {lab=Vout1}
N 270 120 270 160 {lab=Vout1}
N 270 160 270 170 {lab=Vout1}
N 270 170 380 170 {lab=Vout1}
N 380 140 380 170 {lab=Vout1}
N 380 140 390 140 {lab=Vout1}
N 220 160 270 160 {lab=Vout1}
N 220 160 220 210 {lab=Vout1}
N 220 150 220 160 {lab=Vout1}
N 120 300 120 310 {lab=net101}
N 120 300 220 300 {lab=net101}
N 220 280 220 300 {lab=net101}
N 220 280 340 280 {lab=net101}
N 340 270 340 280 {lab=net101}
N 220 270 220 280 {lab=net101}
N 210 80 220 80 {lab=VDD}
N 220 80 280 80 {lab=VDD}
N 280 80 340 80 {lab=VDD}
N 340 80 350 80 {lab=VDD}
C {n2s_iopin.sym} 390 240 0 1 {name=n2s_p1 lab=P1}
C {n2s_iopin.sym} 90 240 0 0 {name=n2s_p2 lab=Vin}
C {n2s_iopin.sym} 390 140 0 1 {name=n2s_p3 lab=Vout1}
C {n2s_iopin.sym} 390 200 0 1 {name=n2s_p4 lab=Vout2}
C {n2s_iopin.sym} 240 50 0 0 {name=n2s_p5 lab=VDD}
C {n2s_iopin.sym} 240 410 0 0 {name=n2s_p6 lab=VSS}
C {n2s_isrc.sym} 100 310 0 0 {name=Iss disp=Iss value=""}
C {n2s_nmos3.sym} 180 210 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 380 210 0 1 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 300 90 0 0 {name=M4 disp=M4 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 260 90 0 1 {name=M3 disp=M3 model=pmos format="@name @pinlist @@s @model"}
C {n2s_gnd.sym} 120 380 0 0 {name=n2s_g7 lab=VSS}
C {n2s_vdd.sym} 280 80 0 0 {name=n2s_v8 lab=VDD}
