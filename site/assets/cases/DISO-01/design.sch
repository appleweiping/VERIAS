v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 100 60 280 60 {lab=VDD}
N 120 60 120 80 {lab=VDD}
N 280 60 280 80 {lab=VDD}
N 120 80 120 110 {lab=VDD}
N 280 80 280 110 {lab=VDD}
N 120 140 120 180 {lab=net42}
N 160 110 240 110 {lab=net42}
N 160 110 160 160 {lab=net42}
N 120 160 160 160 {lab=net42}
N 280 140 280 180 {lab=Vout}
N 280 160 490 160 {lab=Vout}
N 450 160 450 200 {lab=Vout}
N 450 260 450 280 {lab=VSS}
N 120 210 120 240 {lab=net_2}
N 280 210 280 240 {lab=net_2}
N 120 240 120 260 {lab=net_2}
N 120 260 280 260 {lab=net_2}
N 280 240 280 260 {lab=net_2}
N 200 260 200 280 {lab=net_2}
N 200 340 200 360 {lab=VSS}
N 200 360 250 360 {lab=VSS}
N 40 210 80 210 {lab=Vin1}
N 320 210 360 210 {lab=Vin2}
C {n2s_iopin.sym} 100 60 0 0 {name=n2s_p1 lab=VDD}
C {n2s_opin.sym} 490 160 0 1 {name=n2s_p2 lab=Vout}
C {n2s_iopin.sym} 250 360 0 1 {name=n2s_p3 lab=VSS}
C {n2s_ipin.sym} 40 210 0 0 {name=n2s_p4 lab=Vin1}
C {n2s_ipin.sym} 360 210 0 1 {name=n2s_p5 lab=Vin2}
C {n2s_pmos4.sym} 160 80 0 1 {name=M3 disp=M3 model=pmos}
C {n2s_pmos4.sym} 240 80 0 0 {name=M4 disp=M4 model=pmos}
C {n2s_nmos4.sym} 80 180 0 0 {name=M1 disp=M1 model=nmos}
C {n2s_nmos4.sym} 320 180 0 1 {name=M2 disp=M2 model=nmos}
C {n2s_isrc.sym} 180 280 0 0 {name=ISS disp=ISS value=""}
C {n2s_cap_v.sym} 460 260 2 0 {name=CL disp=CL value=""}
C {n2s_vdd.sym} 200 60 0 0 {name=n2s_v6 lab=VDD}
C {n2s_gnd.sym} 450 280 0 0 {name=n2s_g7 lab=VSS}
C {n2s_gnd.sym} 200 360 0 0 {name=n2s_g8 lab=VSS}
