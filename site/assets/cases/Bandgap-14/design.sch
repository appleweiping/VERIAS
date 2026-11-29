v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 250 80 250 90 {lab=VDD}
N 440 80 440 90 {lab=VDD}
N 650 80 650 90 {lab=VDD}
N 120 80 120 90 {lab=VDD}
N 650 390 650 450 {lab=net29}
N 120 390 120 450 {lab=net30}
N 120 280 120 330 {lab=net27}
N 110 280 120 280 {lab=net27}
N 110 240 110 280 {lab=net27}
N 110 240 120 240 {lab=net27}
N 120 270 120 280 {lab=net27}
N 120 160 120 210 {lab=net19}
N 120 150 120 160 {lab=net19}
N 120 160 170 160 {lab=net19}
N 170 120 170 160 {lab=net19}
N 170 120 210 120 {lab=net19}
N 160 120 170 120 {lab=net19}
N 650 160 650 330 {lab=Vbg}
N 650 160 670 160 {lab=Vbg}
N 650 150 650 160 {lab=Vbg}
N 260 240 260 280 {lab=net25}
N 250 240 260 240 {lab=net25}
N 250 280 260 280 {lab=net25}
N 250 270 250 280 {lab=net25}
N 260 280 350 280 {lab=net25}
N 350 280 350 450 {lab=net25}
N 540 280 540 450 {lab=net26}
N 450 280 540 280 {lab=net26}
N 440 280 450 280 {lab=net26}
N 440 270 440 280 {lab=net26}
N 450 240 450 280 {lab=net26}
N 440 240 450 240 {lab=net26}
N 440 150 440 200 {lab=net23}
N 440 200 440 210 {lab=net23}
N 390 200 440 200 {lab=net23}
N 390 200 390 240 {lab=net23}
N 390 240 400 240 {lab=net23}
N 390 190 390 200 {lab=net23}
N 200 190 390 190 {lab=net23}
N 200 190 200 240 {lab=net23}
N 200 240 210 240 {lab=net23}
N 160 240 200 240 {lab=net23}
N 480 120 490 120 {lab=net21}
N 250 160 250 210 {lab=net21}
N 250 160 410 160 {lab=net21}
N 410 40 410 160 {lab=net21}
N 410 40 490 40 {lab=net21}
N 490 40 490 120 {lab=net21}
N 250 150 250 160 {lab=net21}
N 490 120 610 120 {lab=net21}
N 590 480 590 530 {lab=net28}
N 580 480 590 480 {lab=net28}
N 590 480 610 480 {lab=net28}
N 170 480 300 480 {lab=net28}
N 300 480 300 520 {lab=net28}
N 300 520 350 520 {lab=net28}
N 300 480 310 480 {lab=net28}
N 350 510 350 520 {lab=net28}
N 350 520 540 520 {lab=net28}
N 650 510 650 530 {lab=net28}
N 590 530 650 530 {lab=net28}
N 160 480 170 480 {lab=net28}
N 170 480 170 520 {lab=net28}
N 120 520 170 520 {lab=net28}
N 120 510 120 520 {lab=net28}
N 540 510 540 520 {lab=net28}
N 540 530 590 530 {lab=net28}
N 540 520 540 530 {lab=net28}
C {n2s_iopin.sym} 670 160 0 1 {name=n2s_p1 lab=Vbg}
C {n2s_iopin.sym} 80 40 0 0 {name=n2s_p2 lab=VDD}
C {n2s_pmos3.sym} 210 90 0 0 {name=M2 disp=M2 model=pmos body=VDD}
C {n2s_pmos3.sym} 480 90 0 1 {name=M5 disp=M5 model=pmos body=VDD}
C {n2s_pmos3.sym} 610 90 0 0 {name=M7 disp=M7 model=pmos body=VDD}
C {n2s_nmos4.sym} 210 210 0 0 {name=M4 disp=M4 model=nmos}
C {n2s_nmos4.sym} 400 210 0 0 {name=M6 disp=M6 model=nmos}
C {n2s_nmos4.sym} 160 210 0 1 {name=M3 disp=M3 model=nmos}
C {n2s_pnp.sym} 580 450 0 1 {name=Q3 disp=Q3 model=pnp}
C {n2s_res_v.sym} 640 330 0 0 {name=R2_1 disp=R2_1 value=""}
C {n2s_pnp.sym} 610 450 0 0 {name=Q4 disp=Q4 model=pnp}
C {n2s_pnp.sym} 310 450 0 0 {name=Q2 disp=Q2 model=pnp}
C {n2s_res_v.sym} 110 330 0 0 {name=R2_2 disp=R2_2 value=""}
C {n2s_pnp.sym} 160 450 0 1 {name=Q1 disp=Q1 model=pnp}
C {n2s_pmos3.sym} 160 90 0 1 {name=M1 disp=M1 model=pmos body=VDD}
C {n2s_vdd.sym} 250 80 0 0 {name=n2s_v3 lab=VDD}
C {n2s_vdd.sym} 440 80 0 0 {name=n2s_v4 lab=VDD}
C {n2s_vdd.sym} 650 80 0 0 {name=n2s_v5 lab=VDD}
C {n2s_vdd.sym} 120 80 0 0 {name=n2s_v6 lab=VDD}
