v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 300 80 300 90 {lab=VDD}
N 100 80 100 90 {lab=VDD}
N 190 390 190 400 {lab=VSS}
N 440 270 440 280 {lab=VSS}
N 50 240 60 240 {lab=Vin1}
N 340 240 350 240 {lab=Vin2}
N 300 150 300 200 {lab=Vout}
N 300 200 440 200 {lab=Vout}
N 300 200 300 210 {lab=Vout}
N 440 200 460 200 {lab=Vout}
N 440 200 440 210 {lab=Vout}
N 100 160 100 210 {lab=net42}
N 100 160 150 160 {lab=net42}
N 150 120 150 160 {lab=net42}
N 100 150 100 160 {lab=net42}
N 150 120 260 120 {lab=net42}
N 140 120 150 120 {lab=net42}
N 190 290 190 330 {lab=net_2}
N 190 280 190 290 {lab=net_2}
N 190 280 300 280 {lab=net_2}
N 300 270 300 280 {lab=net_2}
N 100 290 190 290 {lab=net_2}
N 100 270 100 290 {lab=net_2}
N 90 80 100 80 {lab=VDD}
N 100 80 200 80 {lab=VDD}
N 200 80 300 80 {lab=VDD}
N 300 80 310 80 {lab=VDD}
C {n2s_iopin.sym} 50 240 0 0 {name=n2s_p1 lab=Vin1}
C {n2s_iopin.sym} 350 240 0 1 {name=n2s_p2 lab=Vin2}
C {n2s_iopin.sym} 460 200 0 1 {name=n2s_p3 lab=Vout}
C {n2s_iopin.sym} 20 80 0 0 {name=n2s_p4 lab=VDD}
C {n2s_iopin.sym} 20 110 0 0 {name=n2s_p5 lab=VSS}
C {n2s_isrc.sym} 170 330 0 0 {name=ISS disp=ISS value=""}
C {n2s_pmos3.sym} 260 90 0 0 {name=M4 disp=M4 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 60 210 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_cap_v.sym} 430 270 2 1 {name=CL disp=CL value=""}
C {n2s_nmos3.sym} 340 210 0 1 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 140 90 0 1 {name=M3 disp=M3 model=pmos format="@name @pinlist @@s @model"}
C {n2s_gnd.sym} 190 400 0 0 {name=n2s_g6 lab=VSS}
C {n2s_gnd.sym} 440 280 0 0 {name=n2s_g7 lab=VSS}
C {n2s_vdd.sym} 200 80 0 0 {name=n2s_v8 lab=VDD}
