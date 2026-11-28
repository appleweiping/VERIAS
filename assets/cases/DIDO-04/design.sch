v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 240 80 240 90 {lab=VDD}
N 120 80 120 90 {lab=VDD}
N 180 330 180 340 {lab=VSS}
N 280 200 290 200 {lab=P1}
N 70 200 80 200 {lab=Vin}
N 120 160 120 170 {lab=Vout1}
N 120 150 120 160 {lab=Vout1}
N 70 160 120 160 {lab=Vout1}
N 70 120 70 160 {lab=Vout1}
N 70 120 80 120 {lab=Vout1}
N 60 120 70 120 {lab=Vout1}
N 280 120 290 120 {lab=Vout2}
N 240 160 240 170 {lab=Vout2}
N 240 160 290 160 {lab=Vout2}
N 290 120 290 160 {lab=Vout2}
N 240 150 240 160 {lab=Vout2}
N 290 120 300 120 {lab=Vout2}
N 180 260 180 270 {lab=net101}
N 240 240 240 250 {lab=net101}
N 180 250 240 250 {lab=net101}
N 180 250 180 260 {lab=net101}
N 230 240 240 240 {lab=net101}
N 230 200 230 240 {lab=net101}
N 230 200 240 200 {lab=net101}
N 240 230 240 240 {lab=net101}
N 120 260 180 260 {lab=net101}
N 120 240 120 260 {lab=net101}
N 120 230 120 240 {lab=net101}
N 120 240 130 240 {lab=net101}
N 130 200 130 240 {lab=net101}
N 120 200 130 200 {lab=net101}
C {n2s_iopin.sym} 290 200 0 1 {name=n2s_p1 lab=P1}
C {n2s_iopin.sym} 70 200 0 0 {name=n2s_p2 lab=Vin}
C {n2s_iopin.sym} 60 120 0 0 {name=n2s_p3 lab=Vout1}
C {n2s_iopin.sym} 300 120 0 1 {name=n2s_p4 lab=Vout2}
C {n2s_iopin.sym} -10 80 0 0 {name=n2s_p5 lab=VDD}
C {n2s_iopin.sym} -10 110 0 0 {name=n2s_p6 lab=VSS}
C {n2s_isrc.sym} 160 270 0 0 {name=Iss disp=Iss value=""}
C {n2s_nmos4.sym} 80 170 0 0 {name=M1 disp=M1 model=nmos}
C {n2s_nmos4.sym} 280 170 0 1 {name=M2 disp=M2 model=nmos}
C {n2s_pmos3.sym} 280 90 0 1 {name=M4 disp=M4 model=pmos body=VDD}
C {n2s_pmos3.sym} 80 90 0 0 {name=M3 disp=M3 model=pmos body=VDD}
C {n2s_gnd.sym} 180 340 0 0 {name=n2s_g7 lab=VSS}
C {n2s_vdd.sym} 240 80 0 0 {name=n2s_v8 lab=VDD}
C {n2s_vdd.sym} 120 80 0 0 {name=n2s_v9 lab=VDD}
