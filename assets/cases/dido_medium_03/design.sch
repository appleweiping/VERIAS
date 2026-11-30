v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 630 570 630 580 {lab=VDD}
N 480 570 480 580 {lab=VDD}
N 630 920 630 930 {lab=VSS}
N 270 820 270 830 {lab=VSS}
N 480 920 480 930 {lab=VSS}
N 690 820 690 830 {lab=VSS}
N 410 820 410 830 {lab=VSS}
N 140 700 150 700 {lab=Vin_1}
N 630 820 630 860 {lab=net32}
N 480 820 480 860 {lab=net33}
N 520 610 580 610 {lab=P2}
N 580 610 590 610 {lab=P2}
N 580 560 580 610 {lab=P2}
N 580 890 590 890 {lab=P3}
N 570 950 570 960 {lab=P3}
N 570 950 580 950 {lab=P3}
N 580 890 580 950 {lab=P3}
N 520 890 580 890 {lab=P3}
N 140 790 230 790 {lab=P4}
N 360 560 360 700 {lab=Vin_2}
N 350 700 360 700 {lab=Vin_2}
N 690 750 690 760 {lab=net16}
N 630 750 690 750 {lab=net16}
N 630 750 630 760 {lab=net16}
N 630 730 630 750 {lab=net16}
N 480 750 480 760 {lab=net17}
N 410 750 410 760 {lab=net17}
N 410 750 480 750 {lab=net17}
N 480 730 480 750 {lab=net17}
N 560 790 590 790 {lab=P1}
N 520 790 560 790 {lab=P1}
N 560 790 560 900 {lab=P1}
N 560 900 570 900 {lab=P1}
N 570 900 570 940 {lab=P1}
N 550 700 590 700 {lab=Vbias2}
N 520 700 550 700 {lab=Vbias2}
N 550 580 550 700 {lab=Vbias2}
N 540 580 550 580 {lab=Vbias2}
N 540 540 540 580 {lab=Vbias2}
N 270 750 270 760 {lab=net20}
N 270 740 270 750 {lab=net20}
N 270 740 310 740 {lab=net20}
N 310 730 310 740 {lab=net20}
N 190 750 270 750 {lab=net20}
N 190 730 190 750 {lab=net20}
N 310 660 630 660 {lab=net5}
N 310 660 310 670 {lab=net5}
N 630 660 630 670 {lab=net5}
N 630 640 630 660 {lab=net5}
N 480 640 480 650 {lab=Yout}
N 480 650 480 670 {lab=Yout}
N 190 650 480 650 {lab=Yout}
N 190 650 190 670 {lab=Yout}
C {n2s_iopin.sym} 570 940 0 0 {name=n2s_p1 lab=P1}
C {n2s_iopin.sym} 580 560 0 0 {name=n2s_p2 lab=P2}
C {n2s_iopin.sym} 570 960 0 0 {name=n2s_p3 lab=P3}
C {n2s_iopin.sym} 140 790 0 0 {name=n2s_p4 lab=P4}
C {n2s_iopin.sym} 540 540 0 0 {name=n2s_p5 lab=Vbias2}
C {n2s_iopin.sym} 140 700 0 0 {name=n2s_p6 lab=Vin_1}
C {n2s_iopin.sym} 360 560 0 0 {name=n2s_p7 lab=Vin_2}
C {n2s_iopin.sym} 110 540 0 0 {name=n2s_p8 lab=VDD}
C {n2s_iopin.sym} 110 570 0 0 {name=n2s_p9 lab=VSS}
C {n2s_nmos3.sym} 150 670 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 590 580 0 0 {name=Mg disp=Mg model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 590 860 0 0 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 230 760 0 0 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 520 860 0 1 {name=M4 disp=M4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 520 580 0 1 {name=M5 disp=M5 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 350 670 0 1 {name=M6 disp=M6 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 520 670 0 1 {name=MVout disp=MVout model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 590 670 0 0 {name=M7 disp=M7 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 590 760 0 0 {name=Ms disp=Ms model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 520 760 0 1 {name=MA disp=MA model=nmos format="@name @pinlist @@s @model"}
C {n2s_cap_v.sym} 680 760 0 0 {name=C_1 disp=C_1 value=""}
C {n2s_cap_v.sym} 400 760 0 0 {name=C_2 disp=C_2 value=""}
C {n2s_vdd.sym} 630 570 0 0 {name=n2s_v10 lab=VDD}
C {n2s_gnd.sym} 630 930 0 0 {name=n2s_g11 lab=VSS}
C {n2s_gnd.sym} 270 830 0 0 {name=n2s_g12 lab=VSS}
C {n2s_gnd.sym} 480 930 0 0 {name=n2s_g13 lab=VSS}
C {n2s_vdd.sym} 480 570 0 0 {name=n2s_v14 lab=VDD}
C {n2s_gnd.sym} 690 830 0 0 {name=n2s_g15 lab=VSS}
C {n2s_gnd.sym} 410 830 0 0 {name=n2s_g16 lab=VSS}
