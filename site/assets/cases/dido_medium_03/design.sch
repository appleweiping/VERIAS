v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 630 100 630 110 {lab=VDD}
N 510 100 510 110 {lab=VDD}
N 160 440 170 440 {lab=P4}
N 630 380 630 410 {lab=net32}
N 510 380 510 410 {lab=net33}
N 550 140 580 140 {lab=P2}
N 580 140 590 140 {lab=P2}
N 580 90 580 140 {lab=P2}
N 160 250 250 250 {lab=Vin_1}
N 690 310 690 320 {lab=net16}
N 630 310 690 310 {lab=net16}
N 630 310 630 320 {lab=net16}
N 630 280 630 310 {lab=net16}
N 510 310 510 320 {lab=net17}
N 440 310 440 320 {lab=net17}
N 440 310 510 310 {lab=net17}
N 510 280 510 310 {lab=net17}
N 510 170 510 190 {lab=Yout}
N 290 190 290 220 {lab=Yout}
N 290 190 510 190 {lab=Yout}
N 510 190 510 220 {lab=Yout}
N 210 470 210 480 {lab=VSS}
N 210 480 430 480 {lab=VSS}
N 430 480 440 480 {lab=VSS}
N 440 380 440 480 {lab=VSS}
N 440 480 510 480 {lab=VSS}
N 510 470 510 480 {lab=VSS}
N 510 480 630 480 {lab=VSS}
N 630 470 630 480 {lab=VSS}
N 690 380 690 390 {lab=VSS}
N 550 440 590 440 {lab=P3}
N 590 440 690 440 {lab=P3}
N 550 250 590 250 {lab=Vbias2}
N 590 250 670 250 {lab=Vbias2}
N 670 240 670 250 {lab=Vbias2}
N 210 290 210 410 {lab=net20}
N 210 290 290 290 {lab=net20}
N 290 280 290 290 {lab=net20}
N 290 290 340 290 {lab=net20}
N 340 280 340 290 {lab=net20}
N 340 200 340 220 {lab=net5}
N 340 200 570 200 {lab=net5}
N 570 180 570 200 {lab=net5}
N 570 180 630 180 {lab=net5}
N 630 170 630 180 {lab=net5}
N 630 180 630 220 {lab=net5}
N 550 350 560 350 {lab=P1}
N 560 350 590 350 {lab=P1}
N 380 250 400 250 {lab=Vin_2}
C {n2s_iopin.sym} 560 350 0 0 {name=n2s_p1 lab=P1}
C {n2s_iopin.sym} 580 90 0 0 {name=n2s_p2 lab=P2}
C {n2s_iopin.sym} 160 440 0 0 {name=n2s_p3 lab=P4}
C {n2s_iopin.sym} 160 250 0 0 {name=n2s_p4 lab=Vin_1}
C {n2s_iopin.sym} 400 250 0 1 {name=n2s_p5 lab=Vin_2}
C {n2s_iopin.sym} 690 440 0 1 {name=n2s_p6 lab=P3}
C {n2s_iopin.sym} 670 240 0 0 {name=n2s_p7 lab=Vbias2}
C {n2s_iopin.sym} 440 60 0 0 {name=n2s_p8 lab=VDD}
C {n2s_iopin.sym} 440 520 0 0 {name=n2s_p9 lab=VSS}
C {n2s_nmos3.sym} 250 220 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 590 110 0 0 {name=Mg disp=Mg model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 590 410 0 0 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 170 410 0 0 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 550 410 0 1 {name=M4 disp=M4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 550 110 0 1 {name=M5 disp=M5 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 380 220 0 1 {name=M6 disp=M6 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 550 220 0 1 {name=MVout disp=MVout model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 590 220 0 0 {name=M7 disp=M7 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 590 320 0 0 {name=Ms disp=Ms model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 550 320 0 1 {name=MA disp=MA model=nmos format="@name @pinlist @@s @model"}
C {n2s_cap_v.sym} 680 320 0 0 {name=C_1 disp=C_1 value=""}
C {n2s_cap_v.sym} 430 320 0 0 {name=C_2 disp=C_2 value=""}
C {n2s_vdd.sym} 630 100 0 0 {name=n2s_v10 lab=VDD}
C {n2s_vdd.sym} 510 100 0 0 {name=n2s_v11 lab=VDD}
C {n2s_gnd.sym} 690 390 0 0 {name=n2s_g12 lab=VSS}
C {n2s_gnd.sym} 430 480 0 0 {name=n2s_g13 lab=VSS}
