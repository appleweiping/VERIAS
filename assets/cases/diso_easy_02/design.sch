v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 210 90 210 100 {lab=VDD}
N 100 90 100 100 {lab=VDD}
N 100 400 100 410 {lab=VSS}
N 50 250 60 250 {lab=Vin}
N 210 210 210 220 {lab=Vout}
N 260 250 270 250 {lab=Vout}
N 260 210 260 250 {lab=Vout}
N 210 210 260 210 {lab=Vout}
N 250 250 260 250 {lab=Vout}
N 210 160 210 210 {lab=Vout}
N 100 170 100 220 {lab=MIRROR}
N 100 160 100 170 {lab=MIRROR}
N 100 170 150 170 {lab=MIRROR}
N 150 130 150 170 {lab=MIRROR}
N 150 130 170 130 {lab=MIRROR}
N 140 130 150 130 {lab=MIRROR}
N 100 290 100 340 {lab=net10}
N 100 280 100 290 {lab=net10}
N 100 290 110 290 {lab=net10}
N 110 290 200 290 {lab=net10}
N 110 250 110 290 {lab=net10}
N 100 250 110 250 {lab=net10}
N 210 280 210 290 {lab=net10}
N 200 290 210 290 {lab=net10}
N 200 250 200 290 {lab=net10}
N 200 250 210 250 {lab=net10}
C {n2s_iopin.sym} 50 250 0 0 {name=n2s_p1 lab=Vin}
C {n2s_iopin.sym} 270 250 0 1 {name=n2s_p2 lab=Vout}
C {n2s_iopin.sym} 20 90 0 0 {name=n2s_p3 lab=VDD}
C {n2s_iopin.sym} 20 120 0 0 {name=n2s_p4 lab=VSS}
C {n2s_nmos4.sym} 60 220 0 0 {name=M1 disp=M1 model=nmos}
C {n2s_pmos3.sym} 170 100 0 0 {name=M4 disp=M4 model=pmos body=VDD}
C {n2s_pmos3.sym} 140 100 0 1 {name=M3 disp=M3 model=pmos body=VDD}
C {n2s_isrc.sym} 80 340 0 0 {name=Iss disp=Iss value=""}
C {n2s_nmos4.sym} 250 220 0 1 {name=M2 disp=M2 model=nmos}
C {n2s_vdd.sym} 210 90 0 0 {name=n2s_v5 lab=VDD}
C {n2s_vdd.sym} 100 90 0 0 {name=n2s_v6 lab=VDD}
C {n2s_gnd.sym} 100 410 0 0 {name=n2s_g7 lab=VSS}
