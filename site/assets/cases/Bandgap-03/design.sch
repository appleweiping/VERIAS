v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 490 160 490 170 {lab=VDD}
N 590 160 590 170 {lab=VDD}
N 150 160 150 170 {lab=VDD}
N 230 570 230 580 {lab=VSS}
N 490 570 490 580 {lab=VSS}
N 590 650 590 660 {lab=VSS}
N 350 450 360 450 {lab=net27}
N 590 390 590 400 {lab=net27}
N 590 500 590 510 {lab=net27}
N 630 200 640 200 {lab=net_amp_out}
N 350 430 360 430 {lab=net_amp_out}
N 70 200 70 210 {lab=VSS}
N 70 200 110 200 {lab=VSS}
N 70 280 70 290 {lab=VSS}
N 70 280 110 280 {lab=VSS}
N 150 240 150 250 {lab=net29}
N 150 280 170 280 {lab=net29}
N 170 240 170 280 {lab=net29}
N 150 240 170 240 {lab=net29}
N 150 230 150 240 {lab=net29}
N 590 580 590 590 {lab=net31}
N 540 620 550 620 {lab=net31}
N 540 580 540 620 {lab=net31}
N 540 580 590 580 {lab=net31}
N 590 570 590 580 {lab=net31}
N 230 480 230 500 {lab=net25}
N 230 500 230 510 {lab=net25}
N 180 500 230 500 {lab=net25}
N 180 500 180 540 {lab=net25}
N 180 540 190 540 {lab=net25}
N 230 470 230 480 {lab=net25}
N 230 480 240 480 {lab=net25}
N 240 440 240 480 {lab=net25}
N 230 440 240 440 {lab=net25}
N 420 430 440 430 {lab=net26}
N 440 430 440 500 {lab=net26}
N 440 500 440 540 {lab=net26}
N 440 540 450 540 {lab=net26}
N 440 500 490 500 {lab=net26}
N 490 500 490 510 {lab=net26}
N 440 430 490 430 {lab=net26}
N 490 390 490 430 {lab=net26}
N 580 200 590 200 {lab=Vref}
N 580 200 580 240 {lab=Vref}
N 590 230 590 240 {lab=Vref}
N 490 240 490 330 {lab=Vref}
N 490 240 510 240 {lab=Vref}
N 510 200 510 240 {lab=Vref}
N 490 200 510 200 {lab=Vref}
N 510 240 580 240 {lab=Vref}
N 590 240 590 250 {lab=Vref}
N 580 240 590 240 {lab=Vref}
N 590 250 640 250 {lab=Vref}
N 490 230 490 240 {lab=Vref}
N 590 250 590 330 {lab=Vref}
N 180 440 190 440 {lab=net23}
N 180 400 180 440 {lab=net23}
N 150 400 180 400 {lab=net23}
N 150 320 150 400 {lab=net23}
N 180 400 230 400 {lab=net23}
N 230 400 230 410 {lab=net23}
N 150 310 150 320 {lab=net23}
N 150 320 180 320 {lab=net23}
N 180 200 180 320 {lab=net23}
N 180 200 450 200 {lab=net23}
C {n2s_iopin.sym} 640 250 0 1 {name=n2s_p1 lab=Vref}
C {n2s_iopin.sym} 40 160 0 0 {name=n2s_p2 lab=VDD}
C {n2s_iopin.sym} 40 190 0 0 {name=n2s_p3 lab=VSS}
C {n2s_nmos4.sym} 450 170 0 0 {name=M1 disp=M1 model=nmos}
C {n2s_nmos4.sym} 190 410 0 0 {name=M4 disp=M4 model=nmos}
C {n2s_nmos4.sym} 630 170 0 1 {name=M2 disp=M2 model=nmos}
C {n2s_sub3.sym} 360 410 0 0 {name=XU1 disp=XU1 model=opamp}
C {n2s_nmos3.sym} 190 510 0 0 {name=M3 disp=M3 model=nmos body=VSS}
C {n2s_pmos3.sym} 110 170 0 0 {name=M6 disp=M6 model=pmos body=VDD}
C {n2s_pmos4.sym} 110 250 0 0 {name=M5 disp=M5 model=pmos}
C {n2s_npn.sym} 450 510 0 0 {name=Q1 disp=Q1 model=npn}
C {n2s_npn.sym} 550 590 0 0 {name=Q2 disp=Q2 model=npn}
C {n2s_res_v.sym} 480 330 0 0 {name=R1 disp=R1 value=""}
C {n2s_res_v.sym} 580 330 0 0 {name=R2 disp=R2 value=""}
C {n2s_res_v.sym} 580 510 0 0 {name=R3 disp=R3 value=""}
C {n2s_vdd.sym} 490 160 0 0 {name=n2s_v4 lab=VDD}
C {n2s_vdd.sym} 590 160 0 0 {name=n2s_v5 lab=VDD}
C {n2s_gnd.sym} 230 580 0 0 {name=n2s_g6 lab=VSS}
C {n2s_gnd.sym} 70 210 0 0 {name=n2s_g7 lab=VSS}
C {n2s_vdd.sym} 150 160 0 0 {name=n2s_v8 lab=VDD}
C {n2s_gnd.sym} 70 290 0 0 {name=n2s_g9 lab=VSS}
C {n2s_gnd.sym} 490 580 0 0 {name=n2s_g10 lab=VSS}
C {n2s_gnd.sym} 590 660 0 0 {name=n2s_g11 lab=VSS}
C {n2s_lab_pin.sym} 350 450 0 1 {name=n2s_l12 lab=net27}
C {n2s_lab_pin.sym} 590 400 0 0 {name=n2s_l13 lab=net27}
C {n2s_lab_pin.sym} 590 500 0 0 {name=n2s_l14 lab=net27}
C {n2s_lab_pin.sym} 640 200 0 0 {name=n2s_l15 lab=net_amp_out}
C {n2s_lab_pin.sym} 350 430 0 1 {name=n2s_l16 lab=net_amp_out}
