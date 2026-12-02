v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 320 480 320 490 {lab=GND}
N 410 480 410 490 {lab=GND}
N 410 90 410 100 {lab=VCC}
N 320 90 320 100 {lab=VCC}
N 120 90 120 100 {lab=VCC}
N 160 300 190 300 {lab=net30}
N 320 330 320 390 {lab=net36}
N 150 390 320 390 {lab=net36}
N 320 390 320 420 {lab=net36}
N 120 170 120 270 {lab=net38}
N 120 170 170 170 {lab=net38}
N 170 130 170 170 {lab=net38}
N 120 160 120 170 {lab=net38}
N 170 130 280 130 {lab=net38}
N 160 130 170 130 {lab=net38}
N 110 90 120 90 {lab=VCC}
N 120 90 260 90 {lab=VCC}
N 260 90 320 90 {lab=VCC}
N 320 90 410 90 {lab=VCC}
N 410 90 420 90 {lab=VCC}
N 310 490 320 490 {lab=GND}
N 320 490 360 490 {lab=GND}
N 360 490 410 490 {lab=GND}
N 410 490 420 490 {lab=GND}
N 380 220 410 220 {lab=V0}
N 410 160 410 170 {lab=V0}
N 410 170 410 220 {lab=V0}
N 410 170 450 170 {lab=V0}
N 250 300 280 300 {lab=net31}
N 280 300 410 300 {lab=net31}
N 410 300 410 420 {lab=net31}
N 410 300 450 300 {lab=net31}
N 440 220 450 220 {lab=net31}
N 450 220 450 300 {lab=net31}
N 320 160 320 170 {lab=net33}
N 320 170 320 270 {lab=net33}
N 320 170 370 170 {lab=net33}
N 370 130 370 170 {lab=net33}
N 90 390 120 390 {lab=net35}
N 120 330 120 390 {lab=net35}
C {n2s_iopin.sym} 450 170 0 1 {name=n2s_p1 lab=V0}
C {n2s_iopin.sym} 50 90 0 0 {name=n2s_p2 lab=GND}
C {n2s_iopin.sym} 50 120 0 0 {name=n2s_p3 lab=VCC}
C {n2s_res_h.sym} 190 290 0 0 {name=R3 disp=R3 value=""}
C {n2s_npn.sym} 370 100 0 0 {name=Q5 disp=Q5 model=npn}
C {n2s_res_h.sym} 90 380 0 0 {name=R2 disp=R2 value=""}
C {n2s_res_v.sym} 310 420 0 0 {name=R1 disp=R1 value=""}
C {n2s_res_h.sym} 380 210 0 0 {name=R4 disp=R4 value=""}
C {n2s_pnp.sym} 280 100 0 0 {name=Q4 disp=Q4 model=pnp}
C {n2s_npn.sym} 280 270 0 0 {name=Q1 disp=Q1 model=npn}
C {n2s_res_v.sym} 400 420 0 0 {name=R5 disp=R5 value=""}
C {n2s_npn.sym} 160 270 0 1 {name=Q2 disp=Q2 model=npn}
C {n2s_pnp.sym} 160 100 0 1 {name=Q3 disp=Q3 model=pnp}
C {n2s_vdd.sym} 260 90 0 0 {name=n2s_v4 lab=VCC}
C {n2s_gnd.sym} 360 490 0 0 {name=n2s_g5 lab=GND}
