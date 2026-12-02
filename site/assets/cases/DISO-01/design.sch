v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 300 90 300 100 {lab=VDD}
N 110 90 110 100 {lab=VDD}
N 200 370 200 380 {lab=VSS}
N 390 280 390 290 {lab=VSS}
N 60 250 70 250 {lab=Vin1}
N 300 170 390 170 {lab=Vout}
N 300 160 300 170 {lab=Vout}
N 300 170 300 220 {lab=Vout}
N 390 170 390 220 {lab=Vout}
N 390 170 410 170 {lab=Vout}
N 410 170 410 190 {lab=Vout}
N 410 190 420 190 {lab=Vout}
N 110 170 110 220 {lab=net42}
N 110 170 160 170 {lab=net42}
N 160 130 160 170 {lab=net42}
N 110 160 110 170 {lab=net42}
N 160 130 260 130 {lab=net42}
N 150 130 160 130 {lab=net42}
N 200 300 200 310 {lab=net_2}
N 200 290 200 300 {lab=net_2}
N 200 290 300 290 {lab=net_2}
N 300 280 300 290 {lab=net_2}
N 110 300 200 300 {lab=net_2}
N 110 280 110 300 {lab=net_2}
N 100 90 110 90 {lab=VDD}
N 110 90 200 90 {lab=VDD}
N 200 90 300 90 {lab=VDD}
N 300 90 310 90 {lab=VDD}
N 340 250 350 250 {lab=Vin2}
N 350 210 350 250 {lab=Vin2}
N 350 210 410 210 {lab=Vin2}
C {n2s_iopin.sym} 60 250 0 0 {name=n2s_p1 lab=Vin1}
C {n2s_iopin.sym} 410 210 0 1 {name=n2s_p2 lab=Vin2}
C {n2s_iopin.sym} 420 190 0 1 {name=n2s_p3 lab=Vout}
C {n2s_iopin.sym} 30 90 0 0 {name=n2s_p4 lab=VDD}
C {n2s_iopin.sym} 30 120 0 0 {name=n2s_p5 lab=VSS}
C {n2s_isrc.sym} 180 310 0 0 {name=ISS disp=ISS value=""}
C {n2s_pmos3.sym} 260 100 0 0 {name=M4 disp=M4 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 70 220 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_cap_v.sym} 380 280 2 1 {name=CL disp=CL value=""}
C {n2s_nmos3.sym} 340 220 0 1 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 150 100 0 1 {name=M3 disp=M3 model=pmos format="@name @pinlist @@s @model"}
C {n2s_gnd.sym} 200 380 0 0 {name=n2s_g6 lab=VSS}
C {n2s_gnd.sym} 390 290 0 0 {name=n2s_g7 lab=VSS}
C {n2s_vdd.sym} 200 90 0 0 {name=n2s_v8 lab=VDD}
