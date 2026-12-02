v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 230 70 230 80 {lab=VDD}
N 520 70 520 80 {lab=VDD}
N 120 70 120 80 {lab=VDD}
N 120 140 120 200 {lab=net29}
N 360 360 430 360 {lab=net27}
N 430 360 430 420 {lab=net27}
N 430 260 430 360 {lab=net27}
N 120 310 120 320 {lab=net23}
N 160 350 170 350 {lab=net23}
N 170 310 170 350 {lab=net23}
N 120 260 120 310 {lab=net23}
N 120 310 170 310 {lab=net23}
N 170 110 170 310 {lab=net23}
N 170 110 190 110 {lab=net23}
N 400 110 480 110 {lab=net_amp_out}
N 400 110 400 340 {lab=net_amp_out}
N 360 340 400 340 {lab=net_amp_out}
N 230 140 230 190 {lab=Vref}
N 230 190 230 200 {lab=Vref}
N 230 190 430 190 {lab=Vref}
N 520 140 520 160 {lab=Vref}
N 430 190 430 200 {lab=Vref}
N 430 160 430 190 {lab=Vref}
N 430 160 520 160 {lab=Vref}
N 520 160 530 160 {lab=Vref}
N 110 70 120 70 {lab=VDD}
N 120 70 230 70 {lab=VDD}
N 230 70 320 70 {lab=VDD}
N 320 70 520 70 {lab=VDD}
N 520 70 530 70 {lab=VDD}
N 60 110 60 230 {lab=VSS}
N 60 110 80 110 {lab=VSS}
N 60 230 60 590 {lab=VSS}
N 60 230 80 230 {lab=VSS}
N 60 590 120 590 {lab=VSS}
N 120 580 120 590 {lab=VSS}
N 120 590 170 590 {lab=VSS}
N 170 590 230 590 {lab=VSS}
N 230 580 230 590 {lab=VSS}
N 230 590 430 590 {lab=VSS}
N 430 580 430 590 {lab=VSS}
N 120 380 120 510 {lab=net25}
N 120 510 120 520 {lab=net25}
N 120 510 160 510 {lab=net25}
N 160 510 160 550 {lab=net25}
N 230 260 230 340 {lab=net26}
N 230 340 230 510 {lab=net26}
N 230 340 300 340 {lab=net26}
N 230 510 230 520 {lab=net26}
N 230 510 270 510 {lab=net26}
N 270 510 270 550 {lab=net26}
N 390 510 390 550 {lab=net31}
N 390 510 430 510 {lab=net31}
N 430 480 430 510 {lab=net31}
N 430 510 430 520 {lab=net31}
C {n2s_iopin.sym} 530 160 0 1 {name=n2s_p1 lab=Vref}
C {n2s_iopin.sym} 30 70 0 0 {name=n2s_p2 lab=VDD}
C {n2s_iopin.sym} 30 100 0 0 {name=n2s_p3 lab=VSS}
C {n2s_nmos3.sym} 190 80 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 160 320 0 1 {name=M4 disp=M4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 480 80 0 0 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_sub3.sym} 360 320 0 1 {name=XU1 disp=XU1 model=opamp}
C {n2s_nmos3.sym} 160 520 0 1 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 80 80 0 0 {name=M6 disp=M6 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 80 200 0 0 {name=M5 disp=M5 model=pmos format="@name @pinlist @@s @model"}
C {n2s_npn.sym} 270 520 0 1 {name=Q1 disp=Q1 model=npn}
C {n2s_npn.sym} 390 520 0 0 {name=Q2 disp=Q2 model=npn}
C {n2s_res_v.sym} 220 200 0 0 {name=R1 disp=R1 value=""}
C {n2s_res_v.sym} 420 200 0 0 {name=R2 disp=R2 value=""}
C {n2s_res_v.sym} 420 420 0 0 {name=R3 disp=R3 value=""}
C {n2s_vdd.sym} 320 70 0 0 {name=n2s_v4 lab=VDD}
C {n2s_gnd.sym} 170 590 0 0 {name=n2s_g5 lab=VSS}
