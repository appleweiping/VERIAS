v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 470 120 490 {lab=net35}
N 160 440 190 440 {lab=net30}
N 400 320 420 320 {lab=V0}
N 400 310 400 320 {lab=V0}
N 400 320 400 330 {lab=V0}
N 320 280 320 410 {lab=net33}
N 320 230 320 280 {lab=net33}
N 320 280 360 280 {lab=net33}
N 120 560 120 570 {lab=net36}
N 120 550 120 560 {lab=net36}
N 120 560 320 560 {lab=net36}
N 320 470 320 560 {lab=net36}
N 270 400 400 400 {lab=net31}
N 270 400 270 440 {lab=net31}
N 400 390 400 400 {lab=net31}
N 400 400 400 570 {lab=net31}
N 250 440 270 440 {lab=net31}
N 270 440 280 440 {lab=net31}
N 120 240 120 410 {lab=net38}
N 120 240 170 240 {lab=net38}
N 170 200 170 240 {lab=net38}
N 120 230 120 240 {lab=net38}
N 170 200 280 200 {lab=net38}
N 160 200 170 200 {lab=net38}
N 120 160 120 170 {lab=VCC}
N 120 160 260 160 {lab=VCC}
N 260 160 320 160 {lab=VCC}
N 320 160 320 170 {lab=VCC}
N 320 160 400 160 {lab=VCC}
N 400 160 400 250 {lab=VCC}
N 120 630 120 640 {lab=GND}
N 120 640 260 640 {lab=GND}
N 260 640 400 640 {lab=GND}
N 400 630 400 640 {lab=GND}
C {n2s_iopin.sym} 420 320 0 1 {name=n2s_p1 lab=V0}
C {n2s_iopin.sym} 80 160 0 0 {name=n2s_p2 lab=GND}
C {n2s_iopin.sym} 80 190 0 0 {name=n2s_p3 lab=VCC}
C {n2s_res_h.sym} 190 430 0 0 {name=R3 disp=R3 value=""}
C {n2s_npn.sym} 360 250 0 0 {name=Q5 disp=Q5 model=npn}
C {n2s_res_v.sym} 110 490 0 0 {name=R2 disp=R2 value=""}
C {n2s_res_v.sym} 110 570 0 0 {name=R1 disp=R1 value=""}
C {n2s_res_v.sym} 390 330 0 0 {name=R4 disp=R4 value=""}
C {n2s_pnp.sym} 280 170 0 0 {name=Q4 disp=Q4 model=pnp}
C {n2s_npn.sym} 280 410 0 0 {name=Q1 disp=Q1 model=npn}
C {n2s_res_v.sym} 390 570 0 0 {name=R5 disp=R5 value=""}
C {n2s_npn.sym} 160 410 0 1 {name=Q2 disp=Q2 model=npn}
C {n2s_pnp.sym} 160 170 0 1 {name=Q3 disp=Q3 model=pnp}
C {n2s_gnd.sym} 260 640 0 0 {name=n2s_g4 lab=GND}
C {n2s_vdd.sym} 260 160 0 0 {name=n2s_v5 lab=VCC}
