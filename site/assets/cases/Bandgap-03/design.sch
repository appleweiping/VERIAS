v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 90 40 490 40 {lab=VDD}
N 90 40 90 90 {lab=VDD}
N 40 120 50 120 {lab=VSS}
N 40 120 40 140 {lab=VSS}
N 90 150 90 180 {lab=net29}
N 90 210 110 210 {lab=net29}
N 110 160 110 210 {lab=net29}
N 90 160 110 160 {lab=net29}
N 40 210 50 210 {lab=VSS}
N 40 210 40 230 {lab=VSS}
N 90 240 90 260 {lab=net23}
N 90 260 210 260 {lab=net23}
N 210 260 210 270 {lab=net23}
N 160 300 170 300 {lab=net23}
N 160 260 160 300 {lab=net23}
N 210 150 210 260 {lab=net23}
N 210 150 380 150 {lab=net23}
N 380 120 380 150 {lab=net23}
N 380 120 390 120 {lab=net23}
N 210 330 210 370 {lab=net25}
N 210 300 230 300 {lab=net25}
N 230 300 230 350 {lab=net25}
N 210 350 230 350 {lab=net25}
N 160 400 170 400 {lab=net25}
N 160 350 160 400 {lab=net25}
N 160 350 210 350 {lab=net25}
N 210 430 210 450 {lab=VSS}
N 210 400 230 400 {lab=VSS}
N 230 400 230 440 {lab=VSS}
N 210 440 230 440 {lab=VSS}
N 430 40 430 90 {lab=VDD}
N 490 40 490 90 {lab=VDD}
N 430 150 430 170 {lab=Vref}
N 490 150 490 170 {lab=Vref}
N 430 120 450 120 {lab=Vref}
N 450 120 450 150 {lab=Vref}
N 430 150 450 150 {lab=Vref}
N 470 120 490 120 {lab=Vref}
N 470 120 470 150 {lab=Vref}
N 470 150 490 150 {lab=Vref}
N 380 170 550 170 {lab=Vref}
N 380 170 380 220 {lab=Vref}
N 490 170 490 220 {lab=Vref}
N 380 280 380 350 {lab=net26}
N 350 300 380 300 {lab=net26}
N 330 380 340 380 {lab=net26}
N 330 340 330 380 {lab=net26}
N 330 340 380 340 {lab=net26}
N 380 410 380 430 {lab=VSS}
N 490 280 490 350 {lab=net27}
N 260 320 290 320 {lab=net27}
N 260 320 260 470 {lab=net27}
N 260 470 420 470 {lab=net27}
N 420 310 420 470 {lab=net27}
N 420 310 490 310 {lab=net27}
N 490 410 490 430 {lab=net31}
N 440 460 450 460 {lab=net31}
N 440 420 440 460 {lab=net31}
N 440 420 490 420 {lab=net31}
N 490 490 490 510 {lab=VSS}
N 280 300 290 300 {lab=net_amp_out}
N 280 240 280 300 {lab=net_amp_out}
C {n2s_iopin.sym} 250 40 0 0 {name=n2s_p1 lab=VDD}
C {n2s_iopin.sym} 180 450 0 0 {name=n2s_p2 lab=VSS}
C {n2s_opin.sym} 550 170 0 1 {name=n2s_p3 lab=Vref}
C {n2s_pmos4.sym} 50 90 0 0 {name=M6 disp=M6 model=pmos}
C {n2s_pmos4.sym} 50 180 0 0 {name=M5 disp=M5 model=pmos}
C {n2s_nmos4.sym} 170 270 0 0 {name=M4 disp=M4 model=nmos}
C {n2s_nmos4.sym} 170 370 0 0 {name=M3 disp=M3 model=nmos}
C {n2s_nmos4.sym} 390 90 0 0 {name=M1 disp=M1 model=nmos}
C {n2s_nmos4.sym} 530 90 0 1 {name=M2 disp=M2 model=nmos}
C {n2s_sub3.sym} 290 280 0 0 {name=XU1 disp=XU1 model=opamp}
C {n2s_res_v.sym} 370 220 0 0 {name=R1 disp=R1 value=""}
C {n2s_npn.sym} 340 350 0 0 {name=Q1 disp=Q1 model=npn}
C {n2s_res_v.sym} 480 220 0 0 {name=R2 disp=R2 value=""}
C {n2s_res_v.sym} 480 350 0 0 {name=R3 disp=R3 value=""}
C {n2s_npn.sym} 450 430 0 0 {name=Q2 disp=Q2 model=npn}
C {n2s_vdd.sym} 280 40 0 0 {name=n2s_v4 lab=VDD}
C {n2s_gnd.sym} 40 140 0 0 {name=n2s_g5 lab=VSS}
C {n2s_gnd.sym} 40 230 0 0 {name=n2s_g6 lab=VSS}
C {n2s_gnd.sym} 210 450 0 0 {name=n2s_g7 lab=VSS}
C {n2s_gnd.sym} 380 430 0 0 {name=n2s_g8 lab=VSS}
C {n2s_gnd.sym} 490 510 0 0 {name=n2s_g9 lab=VSS}
C {n2s_lab_pin.sym} 280 240 0 0 {name=n2s_l10 lab=net_amp_out}
C {n2s_lab_pin.sym} 530 120 0 0 {name=n2s_l11 lab=net_amp_out}
C {n2s_vdd.sym} 90 120 0 0 {name=n2s_v12 lab=VDD}
