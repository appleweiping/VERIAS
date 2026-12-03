v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 390 110 390 120 {lab=VDD}
N 640 110 640 120 {lab=VDD}
N 230 540 230 550 {lab=VSS}
N 550 420 550 430 {lab=VSS}
N 760 540 760 550 {lab=VSS}
N 120 420 120 430 {lab=VSS}
N 960 420 960 430 {lab=VSS}
N 230 420 230 480 {lab=net32}
N 230 350 230 360 {lab=net16}
N 120 350 120 360 {lab=net16}
N 120 350 230 350 {lab=net16}
N 230 300 230 350 {lab=net16}
N 880 350 880 360 {lab=net17}
N 960 350 960 360 {lab=net17}
N 880 350 960 350 {lab=net17}
N 880 300 880 350 {lab=net17}
N 880 420 880 470 {lab=net33}
N 760 470 880 470 {lab=net33}
N 760 470 760 480 {lab=net33}
N 390 180 390 230 {lab=net5}
N 230 230 390 230 {lab=net5}
N 230 230 230 240 {lab=net5}
N 390 230 390 240 {lab=net5}
N 430 150 450 150 {lab=P2}
N 450 150 600 150 {lab=P2}
N 450 100 450 150 {lab=P2}
N 640 180 640 230 {lab=Yout}
N 640 230 640 240 {lab=Yout}
N 640 230 880 230 {lab=Yout}
N 880 230 880 240 {lab=Yout}
N 270 510 290 510 {lab=P3}
N 290 510 290 560 {lab=P3}
N 290 510 720 510 {lab=P3}
N 830 270 840 270 {lab=Vbias2}
N 830 100 830 270 {lab=Vbias2}
N 830 270 830 330 {lab=Vbias2}
N 320 330 830 330 {lab=Vbias2}
N 320 270 320 330 {lab=Vbias2}
N 270 270 320 270 {lab=Vbias2}
N 390 300 390 320 {lab=net20}
N 390 320 550 320 {lab=net20}
N 550 320 550 360 {lab=net20}
N 550 320 640 320 {lab=net20}
N 640 300 640 320 {lab=net20}
N 490 390 510 390 {lab=P4}
N 680 270 700 270 {lab=Vin_1}
N 330 270 350 270 {lab=Vin_2}
N 170 390 190 390 {lab=P1}
N 830 390 840 390 {lab=P1}
C {n2s_iopin.sym} 450 100 0 0 {name=n2s_p1 lab=P2}
C {n2s_iopin.sym} 290 560 0 0 {name=n2s_p2 lab=P3}
C {n2s_iopin.sym} 490 390 0 0 {name=n2s_p3 lab=P4}
C {n2s_iopin.sym} 830 100 0 0 {name=n2s_p4 lab=Vbias2}
C {n2s_iopin.sym} 700 270 0 1 {name=n2s_p5 lab=Vin_1}
C {n2s_iopin.sym} 330 270 0 0 {name=n2s_p6 lab=Vin_2}
C {n2s_iopin.sym} 170 390 0 0 {name=n2s_p7 lab=P1}
C {n2s_iopin.sym} 70 100 0 0 {name=n2s_p8 lab=VDD}
C {n2s_iopin.sym} 70 130 0 0 {name=n2s_p9 lab=VSS}
C {n2s_nmos3.sym} 680 240 0 1 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 430 120 0 1 {name=Mg disp=Mg model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 270 480 0 1 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 510 360 0 0 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 720 480 0 0 {name=M4 disp=M4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 600 120 0 0 {name=M5 disp=M5 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 350 240 0 0 {name=M6 disp=M6 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 840 240 0 0 {name=MVout disp=MVout model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 270 240 0 1 {name=M7 disp=M7 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 190 360 0 0 {name=Ms disp=Ms model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 840 360 0 0 {name=MA disp=MA model=nmos format="@name @pinlist @@s @model"}
C {n2s_cap_v.sym} 110 360 0 0 {name=C_1 disp=C_1 value=""}
C {n2s_cap_v.sym} 950 360 0 0 {name=C_2 disp=C_2 value=""}
C {n2s_vdd.sym} 390 110 0 0 {name=n2s_v10 lab=VDD}
C {n2s_gnd.sym} 230 550 0 0 {name=n2s_g11 lab=VSS}
C {n2s_gnd.sym} 550 430 0 0 {name=n2s_g12 lab=VSS}
C {n2s_gnd.sym} 760 550 0 0 {name=n2s_g13 lab=VSS}
C {n2s_vdd.sym} 640 110 0 0 {name=n2s_v14 lab=VDD}
C {n2s_gnd.sym} 120 430 0 0 {name=n2s_g15 lab=VSS}
C {n2s_gnd.sym} 960 430 0 0 {name=n2s_g16 lab=VSS}
C {n2s_lab_pin.sym} 830 390 0 1 {name=n2s_l17 lab=P1}
