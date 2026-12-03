v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N -20 250 40 250 {lab=VPB2}
N 130 250 180 250 {lab=Vin}
N 370 250 470 250 {lab=net11}
N 420 250 420 310 {lab=net11}
N 660 250 710 250 {lab=in}
N 800 250 860 250 {lab=P2}
N 80 280 80 340 {lab=Vout}
N -20 310 80 310 {lab=Vout}
N 760 280 760 340 {lab=P1}
N 760 310 850 310 {lab=P1}
N -20 370 40 370 {lab=VNB1}
N 200 370 230 370 {lab=VNB1}
N 500 370 530 370 {lab=VNB1}
N 690 370 720 370 {lab=VNB1}
N 120 30 220 30 {lab=P3}
N 220 30 620 30 {lab=P3}
N 220 30 220 60 {lab=P3}
N 620 30 620 60 {lab=P3}
N 80 400 80 430 {lab=VSS}
N 270 400 270 430 {lab=VSS}
N 420 370 420 430 {lab=VSS}
N 570 400 570 430 {lab=VSS}
N 760 400 760 430 {lab=VSS}
N 220 280 220 310 {lab=net16}
N 220 310 270 310 {lab=net16}
N 270 310 330 310 {lab=net16}
N 270 310 270 340 {lab=net16}
N 330 280 330 310 {lab=net16}
N 510 280 510 310 {lab=net18}
N 510 310 570 310 {lab=net18}
N 570 310 620 310 {lab=net18}
N 570 310 570 340 {lab=net18}
N 620 280 620 310 {lab=net18}
N 330 190 620 190 {lab=net5}
N 330 190 330 220 {lab=net5}
N 620 120 620 190 {lab=net5}
N 620 190 760 190 {lab=net5}
N 620 190 620 220 {lab=net5}
N 760 190 760 220 {lab=net5}
N 80 160 220 160 {lab=net6}
N 80 160 80 220 {lab=net6}
N 220 120 220 160 {lab=net6}
N 220 160 510 160 {lab=net6}
N 220 160 220 220 {lab=net6}
N 510 160 510 220 {lab=net6}
N 80 430 270 430 {lab=VSS}
N 270 430 420 430 {lab=VSS}
N 420 430 570 430 {lab=VSS}
N 570 430 760 430 {lab=VSS}
N 260 90 410 90 {lab=V}
N 410 90 410 120 {lab=V}
N 410 90 580 90 {lab=V}
C {n2s_iopin.sym} -20 570 0 0 {name=n2s_p1 lab=VSS}
C {n2s_opin.sym} 850 310 0 1 {name=n2s_p2 lab=P1}
C {n2s_ipin.sym} 860 250 0 1 {name=n2s_p3 lab=P2}
C {n2s_iopin.sym} 120 30 0 0 {name=n2s_p4 lab=P3}
C {n2s_iopin.sym} 410 120 0 0 {name=n2s_p5 lab=V}
C {n2s_ipin.sym} -20 370 0 0 {name=n2s_p6 lab=VNB1}
C {n2s_ipin.sym} -20 250 0 0 {name=n2s_p7 lab=VPB2}
C {n2s_ipin.sym} 130 250 0 0 {name=n2s_p8 lab=Vin}
C {n2s_opin.sym} -20 310 0 0 {name=n2s_p9 lab=Vout}
C {n2s_ipin.sym} 710 250 0 1 {name=n2s_p10 lab=in}
C {n2s_nmos3.sym} 530 340 0 0 {name=M6 disp=M6 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 40 340 0 0 {name=M11 disp=M11 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 230 340 0 0 {name=M5 disp=M5 model=nmos format="@name @pinlist @@s @model"}
C {n2s_vsrc.sym} 400 310 0 0 {name=VBias disp=VBias value=""}
C {n2s_pmos3.sym} 580 60 0 0 {name=M8 disp=M8 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 660 220 0 1 {name=M4 disp=M4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 720 340 0 0 {name=M12 disp=M12 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 260 60 0 1 {name=M7 disp=M7 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 180 220 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 40 220 0 0 {name=M9 disp=M9 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 470 220 0 0 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 370 220 0 1 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 800 220 0 1 {name=M10 disp=M10 model=pmos format="@name @pinlist @@s @model"}
C {n2s_lab_pin.sym} 200 370 0 1 {name=n2s_l11 lab=VNB1}
C {n2s_lab_pin.sym} 500 370 0 1 {name=n2s_l12 lab=VNB1}
C {n2s_lab_pin.sym} 690 370 0 1 {name=n2s_l13 lab=VNB1}
C {n2s_gnd.sym} 420 430 0 0 {name=n2s_g14 lab=VSS}
