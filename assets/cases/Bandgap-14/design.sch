v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 250 80 250 90 {lab=VDD}
N 450 80 450 90 {lab=VDD}
N 730 80 730 90 {lab=VDD}
N 120 80 120 90 {lab=VDD}
N 250 150 250 160 {lab=net21}
N 490 120 500 120 {lab=net21}
N 680 120 690 120 {lab=net21}
N 250 210 250 220 {lab=net21}
N 730 400 730 460 {lab=net29}
N 120 400 120 460 {lab=net30}
N 120 290 120 340 {lab=net27}
N 110 290 120 290 {lab=net27}
N 110 250 110 290 {lab=net27}
N 110 250 120 250 {lab=net27}
N 120 280 120 290 {lab=net27}
N 120 160 120 220 {lab=net19}
N 120 150 120 160 {lab=net19}
N 120 160 170 160 {lab=net19}
N 170 120 170 160 {lab=net19}
N 170 120 210 120 {lab=net19}
N 160 120 170 120 {lab=net19}
N 730 160 730 340 {lab=Vbg}
N 730 160 750 160 {lab=Vbg}
N 730 150 730 160 {lab=Vbg}
N 260 250 260 290 {lab=net25}
N 250 250 260 250 {lab=net25}
N 250 290 260 290 {lab=net25}
N 250 280 250 290 {lab=net25}
N 260 290 360 290 {lab=net25}
N 360 290 360 460 {lab=net25}
N 570 290 570 460 {lab=net26}
N 460 290 570 290 {lab=net26}
N 450 290 460 290 {lab=net26}
N 450 280 450 290 {lab=net26}
N 460 250 460 290 {lab=net26}
N 450 250 460 250 {lab=net26}
N 450 180 450 210 {lab=net23}
N 450 150 450 180 {lab=net23}
N 200 180 450 180 {lab=net23}
N 200 180 200 250 {lab=net23}
N 450 210 450 220 {lab=net23}
N 400 210 450 210 {lab=net23}
N 400 210 400 250 {lab=net23}
N 400 250 410 250 {lab=net23}
N 200 250 210 250 {lab=net23}
N 160 250 200 250 {lab=net23}
N 630 490 630 540 {lab=net28}
N 610 490 630 490 {lab=net28}
N 630 490 690 490 {lab=net28}
N 170 490 310 490 {lab=net28}
N 310 490 310 530 {lab=net28}
N 310 530 360 530 {lab=net28}
N 310 490 320 490 {lab=net28}
N 360 520 360 530 {lab=net28}
N 360 530 570 530 {lab=net28}
N 730 520 730 540 {lab=net28}
N 630 540 730 540 {lab=net28}
N 160 490 170 490 {lab=net28}
N 170 490 170 530 {lab=net28}
N 120 530 170 530 {lab=net28}
N 120 520 120 530 {lab=net28}
N 570 520 570 530 {lab=net28}
N 570 540 630 540 {lab=net28}
N 570 530 570 540 {lab=net28}
C {n2s_iopin.sym} 750 160 0 1 {name=n2s_p1 lab=Vbg}
C {n2s_iopin.sym} 80 80 0 0 {name=n2s_p2 lab=VDD}
C {n2s_pmos3.sym} 210 90 0 0 {name=M2 disp=M2 model=pmos body=VDD}
C {n2s_pmos3.sym} 490 90 0 1 {name=M5 disp=M5 model=pmos body=VDD}
C {n2s_pmos3.sym} 690 90 0 0 {name=M7 disp=M7 model=pmos body=VDD}
C {n2s_nmos4.sym} 210 220 0 0 {name=M4 disp=M4 model=nmos}
C {n2s_nmos4.sym} 410 220 0 0 {name=M6 disp=M6 model=nmos}
C {n2s_nmos4.sym} 160 220 0 1 {name=M3 disp=M3 model=nmos}
C {n2s_pnp.sym} 610 460 0 1 {name=Q3 disp=Q3 model=pnp}
C {n2s_res_v.sym} 720 340 0 0 {name=R2_1 disp=R2_1 value=""}
C {n2s_pnp.sym} 690 460 0 0 {name=Q4 disp=Q4 model=pnp}
C {n2s_pnp.sym} 320 460 0 0 {name=Q2 disp=Q2 model=pnp}
C {n2s_res_v.sym} 110 340 0 0 {name=R2_2 disp=R2_2 value=""}
C {n2s_pnp.sym} 160 460 0 1 {name=Q1 disp=Q1 model=pnp}
C {n2s_pmos3.sym} 160 90 0 1 {name=M1 disp=M1 model=pmos body=VDD}
C {n2s_vdd.sym} 250 80 0 0 {name=n2s_v3 lab=VDD}
C {n2s_vdd.sym} 450 80 0 0 {name=n2s_v4 lab=VDD}
C {n2s_vdd.sym} 730 80 0 0 {name=n2s_v5 lab=VDD}
C {n2s_vdd.sym} 120 80 0 0 {name=n2s_v6 lab=VDD}
C {n2s_lab_pin.sym} 250 160 0 0 {name=n2s_l7 lab=net21}
C {n2s_lab_pin.sym} 500 120 0 0 {name=n2s_l8 lab=net21}
C {n2s_lab_pin.sym} 680 120 0 1 {name=n2s_l9 lab=net21}
C {n2s_lab_pin.sym} 250 210 0 0 {name=n2s_l10 lab=net21}
