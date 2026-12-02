v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 810 120 810 130 {lab=VDD}
N 330 120 330 130 {lab=VDD}
N 530 120 530 130 {lab=VDD}
N 930 120 930 130 {lab=VDD}
N 930 490 930 500 {lab=VSS}
N 450 490 450 500 {lab=VSS}
N 810 490 810 500 {lab=VSS}
N 730 490 730 500 {lab=VSS}
N 980 490 980 500 {lab=VSS}
N 630 280 630 290 {lab=VSS}
N 230 280 230 290 {lab=VSS}
N 1020 460 1030 460 {lab=P1}
N 930 190 930 220 {lab=net82}
N 810 190 810 220 {lab=net84}
N 210 370 290 370 {lab=Vin1}
N 370 160 390 160 {lab=CLK}
N 390 110 390 160 {lab=CLK}
N 390 160 490 160 {lab=CLK}
N 810 410 880 410 {lab=Vout1}
N 880 410 880 460 {lab=Vout1}
N 810 410 810 420 {lab=Vout1}
N 810 290 810 410 {lab=Vout1}
N 880 460 880 510 {lab=Vout1}
N 810 280 810 290 {lab=Vout1}
N 730 420 730 430 {lab=Vout1}
N 730 420 810 420 {lab=Vout1}
N 870 160 890 160 {lab=Vout1}
N 870 160 870 290 {lab=Vout1}
N 810 290 870 290 {lab=Vout1}
N 810 420 810 430 {lab=Vout1}
N 880 460 890 460 {lab=Vout1}
N 930 420 980 420 {lab=Vout2}
N 980 420 980 430 {lab=Vout2}
N 980 410 980 420 {lab=Vout2}
N 980 410 1030 410 {lab=Vout2}
N 930 280 930 300 {lab=Vout2}
N 860 300 930 300 {lab=Vout2}
N 860 160 860 300 {lab=Vout2}
N 850 160 860 160 {lab=Vout2}
N 930 300 930 400 {lab=Vout2}
N 930 400 930 420 {lab=Vout2}
N 870 400 930 400 {lab=Vout2}
N 870 400 870 460 {lab=Vout2}
N 850 460 870 460 {lab=Vout2}
N 930 420 930 430 {lab=Vout2}
N 330 330 680 330 {lab=net71}
N 680 250 680 330 {lab=net71}
N 680 250 770 250 {lab=net71}
N 330 330 330 340 {lab=net71}
N 330 210 330 330 {lab=net71}
N 230 210 230 220 {lab=net71}
N 230 210 330 210 {lab=net71}
N 330 190 330 210 {lab=net71}
N 330 400 330 420 {lab=net76}
N 330 420 450 420 {lab=net76}
N 450 420 450 430 {lab=net76}
N 450 420 530 420 {lab=net76}
N 530 400 530 420 {lab=net76}
N 530 190 530 210 {lab=net78}
N 530 210 530 340 {lab=net78}
N 530 210 630 210 {lab=net78}
N 630 210 630 220 {lab=net78}
N 630 210 890 210 {lab=net78}
N 890 210 890 250 {lab=net78}
N 670 460 690 460 {lab=CLK_1}
N 390 460 410 460 {lab=CLK_2}
N 570 370 590 370 {lab=Vin2}
C {n2s_iopin.sym} 390 110 0 0 {name=n2s_p1 lab=CLK}
C {n2s_iopin.sym} 670 460 0 0 {name=n2s_p2 lab=CLK_1}
C {n2s_iopin.sym} 390 460 0 0 {name=n2s_p3 lab=CLK_2}
C {n2s_iopin.sym} 1030 460 0 1 {name=n2s_p4 lab=P1}
C {n2s_iopin.sym} 210 370 0 0 {name=n2s_p5 lab=Vin1}
C {n2s_iopin.sym} 590 370 0 1 {name=n2s_p6 lab=Vin2}
C {n2s_iopin.sym} 880 510 0 0 {name=n2s_p7 lab=Vout1}
C {n2s_iopin.sym} 1030 410 0 1 {name=n2s_p8 lab=Vout2}
C {n2s_iopin.sym} 180 110 0 0 {name=n2s_p9 lab=VDD}
C {n2s_iopin.sym} 180 140 0 0 {name=n2s_p10 lab=VSS}
C {n2s_nmos3.sym} 890 430 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 850 430 0 1 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 690 430 0 0 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 370 130 0 1 {name=M4 disp=M4 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 290 340 0 0 {name=M5 disp=M5 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 1020 430 0 1 {name=M6 disp=M6 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 570 340 0 1 {name=M7 disp=M7 model=nmos format="@name @pinlist @@s @model"}
C {n2s_cap_v.sym} 620 280 2 1 {name=CF_1 disp=CF_1 value=""}
C {n2s_pmos3.sym} 490 130 0 0 {name=M8 disp=M8 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 890 130 0 0 {name=M9 disp=M9 model=pmos format="@name @pinlist @@s @model"}
C {n2s_cap_v.sym} 220 220 0 0 {name=CF_2 disp=CF_2 value=""}
C {n2s_pmos3.sym} 850 130 0 1 {name=M10 disp=M10 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 770 220 0 0 {name=M11 disp=M11 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 890 220 0 0 {name=M12 disp=M12 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 410 430 0 0 {name=M13 disp=M13 model=nmos format="@name @pinlist @@s @model"}
C {n2s_gnd.sym} 930 500 0 0 {name=n2s_g11 lab=VSS}
C {n2s_gnd.sym} 810 500 0 0 {name=n2s_g12 lab=VSS}
C {n2s_gnd.sym} 730 500 0 0 {name=n2s_g13 lab=VSS}
C {n2s_vdd.sym} 330 120 0 0 {name=n2s_v14 lab=VDD}
C {n2s_gnd.sym} 980 500 0 0 {name=n2s_g15 lab=VSS}
C {n2s_gnd.sym} 630 290 0 0 {name=n2s_g16 lab=VSS}
C {n2s_vdd.sym} 530 120 0 0 {name=n2s_v17 lab=VDD}
C {n2s_vdd.sym} 930 120 0 0 {name=n2s_v18 lab=VDD}
C {n2s_gnd.sym} 230 290 0 0 {name=n2s_g19 lab=VSS}
C {n2s_vdd.sym} 810 120 0 0 {name=n2s_v20 lab=VDD}
C {n2s_gnd.sym} 450 500 0 0 {name=n2s_g21 lab=VSS}
