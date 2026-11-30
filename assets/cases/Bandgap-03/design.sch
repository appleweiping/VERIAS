v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 320 160 320 170 {lab=VDD}
N 420 160 420 170 {lab=VDD}
N 150 160 150 170 {lab=VDD}
N 230 600 230 610 {lab=VSS}
N 320 600 320 610 {lab=VSS}
N 420 680 420 690 {lab=VSS}
N 90 200 90 210 {lab=VSS}
N 90 200 110 200 {lab=VSS}
N 90 280 110 280 {lab=VSS}
N 90 280 90 290 {lab=VSS}
N 150 230 150 250 {lab=net29}
N 230 530 230 540 {lab=net25}
N 230 490 230 530 {lab=net25}
N 180 530 230 530 {lab=net25}
N 180 530 180 570 {lab=net25}
N 180 570 190 570 {lab=net25}
N 370 650 380 650 {lab=net31}
N 370 610 370 650 {lab=net31}
N 370 610 420 610 {lab=net31}
N 420 610 420 620 {lab=net31}
N 420 600 420 610 {lab=net31}
N 320 390 320 400 {lab=net26}
N 320 400 360 400 {lab=net26}
N 360 400 360 450 {lab=net26}
N 350 450 360 450 {lab=net26}
N 320 530 320 540 {lab=net26}
N 360 450 370 450 {lab=net26}
N 370 450 370 530 {lab=net26}
N 320 530 370 530 {lab=net26}
N 270 530 320 530 {lab=net26}
N 270 530 270 570 {lab=net26}
N 270 570 280 570 {lab=net26}
N 420 390 420 520 {lab=net27}
N 280 470 290 470 {lab=net27}
N 280 470 280 520 {lab=net27}
N 280 520 420 520 {lab=net27}
N 420 520 420 540 {lab=net27}
N 320 320 320 330 {lab=Vref}
N 320 320 420 320 {lab=Vref}
N 420 230 420 240 {lab=Vref}
N 420 320 420 330 {lab=Vref}
N 420 250 440 250 {lab=Vref}
N 420 240 420 250 {lab=Vref}
N 420 250 420 320 {lab=Vref}
N 320 240 420 240 {lab=Vref}
N 320 230 320 240 {lab=Vref}
N 280 450 290 450 {lab=net_amp_out}
N 280 250 280 450 {lab=net_amp_out}
N 280 250 370 250 {lab=net_amp_out}
N 370 200 370 250 {lab=net_amp_out}
N 370 200 380 200 {lab=net_amp_out}
N 180 460 190 460 {lab=net23}
N 180 420 180 460 {lab=net23}
N 150 420 180 420 {lab=net23}
N 150 310 150 420 {lab=net23}
N 180 420 230 420 {lab=net23}
N 230 420 230 430 {lab=net23}
N 230 200 280 200 {lab=net23}
N 230 200 230 420 {lab=net23}
N 140 160 150 160 {lab=VDD}
N 150 160 280 160 {lab=VDD}
N 280 160 320 160 {lab=VDD}
N 320 160 420 160 {lab=VDD}
N 420 160 430 160 {lab=VDD}
C {n2s_iopin.sym} 440 250 0 1 {name=n2s_p1 lab=Vref}
C {n2s_iopin.sym} 60 160 0 0 {name=n2s_p2 lab=VDD}
C {n2s_iopin.sym} 60 190 0 0 {name=n2s_p3 lab=VSS}
C {n2s_nmos3.sym} 280 170 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 190 430 0 0 {name=M4 disp=M4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 380 170 0 0 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_sub3.sym} 290 430 0 0 {name=XU1 disp=XU1 model=opamp}
C {n2s_nmos3.sym} 190 540 0 0 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 110 170 0 0 {name=M6 disp=M6 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 110 250 0 0 {name=M5 disp=M5 model=pmos format="@name @pinlist @@s @model"}
C {n2s_npn.sym} 280 540 0 0 {name=Q1 disp=Q1 model=npn}
C {n2s_npn.sym} 380 620 0 0 {name=Q2 disp=Q2 model=npn}
C {n2s_res_v.sym} 310 330 0 0 {name=R1 disp=R1 value=""}
C {n2s_res_v.sym} 410 330 0 0 {name=R2 disp=R2 value=""}
C {n2s_res_v.sym} 410 540 0 0 {name=R3 disp=R3 value=""}
C {n2s_gnd.sym} 230 610 0 0 {name=n2s_g4 lab=VSS}
C {n2s_gnd.sym} 90 210 0 0 {name=n2s_g5 lab=VSS}
C {n2s_gnd.sym} 90 290 0 0 {name=n2s_g6 lab=VSS}
C {n2s_gnd.sym} 320 610 0 0 {name=n2s_g7 lab=VSS}
C {n2s_gnd.sym} 420 690 0 0 {name=n2s_g8 lab=VSS}
C {n2s_vdd.sym} 280 160 0 0 {name=n2s_v9 lab=VDD}
