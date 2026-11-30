v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 960 110 960 120 {lab=VDD}
N 310 110 310 120 {lab=VDD}
N 560 110 560 120 {lab=VDD}
N 1120 110 1120 120 {lab=VDD}
N 1120 560 1120 570 {lab=VSS}
N 470 560 470 570 {lab=VSS}
N 960 560 960 570 {lab=VSS}
N 870 560 870 570 {lab=VSS}
N 1120 420 1120 430 {lab=VSS}
N 730 420 730 430 {lab=VSS}
N 130 420 130 430 {lab=VSS}
N 1160 390 1170 390 {lab=P1}
N 820 530 830 530 {lab=CLK_1}
N 820 530 820 580 {lab=CLK_1}
N 420 530 420 580 {lab=CLK_2}
N 420 530 430 530 {lab=CLK_2}
N 1120 180 1120 240 {lab=net82}
N 960 180 960 240 {lab=net84}
N 110 350 120 350 {lab=Vin1}
N 120 330 120 350 {lab=Vin1}
N 120 330 180 330 {lab=Vin1}
N 180 330 180 390 {lab=Vin1}
N 180 390 200 390 {lab=Vin1}
N 670 390 680 390 {lab=Vin2}
N 680 390 680 580 {lab=Vin2}
N 350 150 370 150 {lab=CLK}
N 370 150 520 150 {lab=CLK}
N 370 100 370 150 {lab=CLK}
N 1040 320 1120 320 {lab=Vout2}
N 1040 150 1040 320 {lab=Vout2}
N 1000 150 1040 150 {lab=Vout2}
N 1120 320 1120 350 {lab=Vout2}
N 1120 300 1120 320 {lab=Vout2}
N 1120 350 1120 360 {lab=Vout2}
N 1090 350 1090 480 {lab=Vout2}
N 1090 350 1120 350 {lab=Vout2}
N 1030 480 1090 480 {lab=Vout2}
N 1030 480 1030 530 {lab=Vout2}
N 1000 530 1030 530 {lab=Vout2}
N 1090 480 1120 480 {lab=Vout2}
N 1120 480 1170 480 {lab=Vout2}
N 1120 480 1120 500 {lab=Vout2}
N 630 420 630 430 {lab=net76}
N 470 430 630 430 {lab=net76}
N 470 430 470 440 {lab=net76}
N 470 440 470 500 {lab=net76}
N 240 420 240 440 {lab=net76}
N 240 440 470 440 {lab=net76}
N 1060 150 1080 150 {lab=Vout1}
N 1060 150 1060 310 {lab=Vout1}
N 960 310 1060 310 {lab=Vout1}
N 870 490 960 490 {lab=Vout1}
N 870 490 870 500 {lab=Vout1}
N 960 490 960 500 {lab=Vout1}
N 960 490 970 490 {lab=Vout1}
N 970 480 970 490 {lab=Vout1}
N 960 480 970 480 {lab=Vout1}
N 960 310 960 480 {lab=Vout1}
N 970 490 1050 490 {lab=Vout1}
N 1050 490 1050 530 {lab=Vout1}
N 1050 530 1070 530 {lab=Vout1}
N 960 300 960 310 {lab=Vout1}
N 1070 530 1070 580 {lab=Vout1}
N 1070 530 1080 530 {lab=Vout1}
N 730 350 730 360 {lab=net78}
N 630 350 630 360 {lab=net78}
N 630 350 730 350 {lab=net78}
N 730 340 730 350 {lab=net78}
N 730 340 1070 340 {lab=net78}
N 1070 270 1070 340 {lab=net78}
N 1070 270 1080 270 {lab=net78}
N 560 350 630 350 {lab=net78}
N 560 180 560 350 {lab=net78}
N 240 350 240 360 {lab=net71}
N 130 350 130 360 {lab=net71}
N 130 350 240 350 {lab=net71}
N 240 260 240 350 {lab=net71}
N 240 260 310 260 {lab=net71}
N 310 180 310 260 {lab=net71}
N 310 260 310 270 {lab=net71}
N 310 270 920 270 {lab=net71}
C {n2s_iopin.sym} 370 100 0 0 {name=n2s_p1 lab=CLK}
C {n2s_iopin.sym} 820 580 0 0 {name=n2s_p2 lab=CLK_1}
C {n2s_iopin.sym} 420 580 0 0 {name=n2s_p3 lab=CLK_2}
C {n2s_iopin.sym} 1170 390 0 1 {name=n2s_p4 lab=P1}
C {n2s_iopin.sym} 110 350 0 0 {name=n2s_p5 lab=Vin1}
C {n2s_iopin.sym} 680 580 0 0 {name=n2s_p6 lab=Vin2}
C {n2s_iopin.sym} 1070 580 0 0 {name=n2s_p7 lab=Vout1}
C {n2s_iopin.sym} 1170 480 0 1 {name=n2s_p8 lab=Vout2}
C {n2s_iopin.sym} 80 100 0 0 {name=n2s_p9 lab=VDD}
C {n2s_iopin.sym} 80 130 0 0 {name=n2s_p10 lab=VSS}
C {n2s_nmos3.sym} 1080 500 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 1000 500 0 1 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 830 500 0 0 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 350 120 0 1 {name=M4 disp=M4 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 200 360 0 0 {name=M5 disp=M5 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 1160 360 0 1 {name=M6 disp=M6 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 670 360 0 1 {name=M7 disp=M7 model=nmos format="@name @pinlist @@s @model"}
C {n2s_cap_v.sym} 720 420 2 1 {name=CF_1 disp=CF_1 value=""}
C {n2s_pmos3.sym} 520 120 0 0 {name=M8 disp=M8 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 1080 120 0 0 {name=M9 disp=M9 model=pmos format="@name @pinlist @@s @model"}
C {n2s_cap_v.sym} 120 360 0 0 {name=CF_2 disp=CF_2 value=""}
C {n2s_pmos3.sym} 1000 120 0 1 {name=M10 disp=M10 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 920 240 0 0 {name=M11 disp=M11 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 1080 240 0 0 {name=M12 disp=M12 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 430 500 0 0 {name=M13 disp=M13 model=nmos format="@name @pinlist @@s @model"}
C {n2s_gnd.sym} 1120 570 0 0 {name=n2s_g11 lab=VSS}
C {n2s_gnd.sym} 960 570 0 0 {name=n2s_g12 lab=VSS}
C {n2s_gnd.sym} 870 570 0 0 {name=n2s_g13 lab=VSS}
C {n2s_vdd.sym} 310 110 0 0 {name=n2s_v14 lab=VDD}
C {n2s_gnd.sym} 1120 430 0 0 {name=n2s_g15 lab=VSS}
C {n2s_gnd.sym} 730 430 0 0 {name=n2s_g16 lab=VSS}
C {n2s_vdd.sym} 560 110 0 0 {name=n2s_v17 lab=VDD}
C {n2s_vdd.sym} 1120 110 0 0 {name=n2s_v18 lab=VDD}
C {n2s_gnd.sym} 130 430 0 0 {name=n2s_g19 lab=VSS}
C {n2s_vdd.sym} 960 110 0 0 {name=n2s_v20 lab=VDD}
C {n2s_gnd.sym} 470 570 0 0 {name=n2s_g21 lab=VSS}
