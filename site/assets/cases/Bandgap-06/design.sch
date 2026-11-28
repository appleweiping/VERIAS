v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 220 400 220 410 {lab=GND}
N 490 400 490 410 {lab=GND}
N 490 80 490 90 {lab=VCC}
N 330 80 330 90 {lab=VCC}
N 220 80 220 90 {lab=VCC}
N 120 320 120 330 {lab=net31}
N 490 240 490 250 {lab=net31}
N 410 210 420 210 {lab=net31}
N 490 330 490 340 {lab=net31}
N 220 240 220 260 {lab=net35}
N 490 150 490 160 {lab=V0}
N 490 160 510 160 {lab=V0}
N 490 160 490 180 {lab=V0}
N 120 210 180 210 {lab=net30}
N 120 210 120 260 {lab=net30}
N 260 120 270 120 {lab=net38}
N 220 160 220 180 {lab=net38}
N 220 150 220 160 {lab=net38}
N 220 160 270 160 {lab=net38}
N 270 120 270 160 {lab=net38}
N 270 120 290 120 {lab=net38}
N 370 120 450 120 {lab=net33}
N 370 120 370 160 {lab=net33}
N 370 160 370 180 {lab=net33}
N 330 160 370 160 {lab=net33}
N 330 150 330 160 {lab=net33}
N 220 320 220 330 {lab=net36}
N 370 240 370 330 {lab=net36}
N 220 330 370 330 {lab=net36}
N 220 330 220 340 {lab=net36}
C {n2s_iopin.sym} 510 160 0 1 {name=n2s_p1 lab=V0}
C {n2s_iopin.sym} 80 80 0 0 {name=n2s_p2 lab=GND}
C {n2s_iopin.sym} 80 110 0 0 {name=n2s_p3 lab=VCC}
C {n2s_res_v.sym} 110 260 0 0 {name=R3 disp=R3 value=""}
C {n2s_npn.sym} 450 90 0 0 {name=Q5 disp=Q5 model=npn}
C {n2s_res_v.sym} 210 260 0 0 {name=R2 disp=R2 value=""}
C {n2s_res_v.sym} 210 340 0 0 {name=R1 disp=R1 value=""}
C {n2s_res_v.sym} 480 180 0 0 {name=R4 disp=R4 value=""}
C {n2s_pnp.sym} 290 90 0 0 {name=Q4 disp=Q4 model=pnp}
C {n2s_npn.sym} 410 180 0 1 {name=Q1 disp=Q1 model=npn}
C {n2s_res_v.sym} 480 340 0 0 {name=R5 disp=R5 value=""}
C {n2s_npn.sym} 180 180 0 0 {name=Q2 disp=Q2 model=npn}
C {n2s_pnp.sym} 260 90 0 1 {name=Q3 disp=Q3 model=pnp}
C {n2s_vdd.sym} 490 80 0 0 {name=n2s_v4 lab=VCC}
C {n2s_gnd.sym} 220 410 0 0 {name=n2s_g5 lab=GND}
C {n2s_vdd.sym} 330 80 0 0 {name=n2s_v6 lab=VCC}
C {n2s_gnd.sym} 490 410 0 0 {name=n2s_g7 lab=GND}
C {n2s_vdd.sym} 220 80 0 0 {name=n2s_v8 lab=VCC}
C {n2s_lab_pin.sym} 120 330 0 0 {name=n2s_l9 lab=net31}
C {n2s_lab_pin.sym} 490 250 0 0 {name=n2s_l10 lab=net31}
C {n2s_lab_pin.sym} 420 210 0 0 {name=n2s_l11 lab=net31}
C {n2s_lab_pin.sym} 490 330 0 0 {name=n2s_l12 lab=net31}
