v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 460 130 460 140 {lab=VDD}
N 560 370 560 380 {lab=VDD}
N 230 130 230 140 {lab=VDD}
N 120 370 120 380 {lab=VDD}
N 560 800 560 810 {lab=VSS}
N 120 800 120 810 {lab=VSS}
N 320 800 320 810 {lab=VSS}
N 230 200 230 260 {lab=net10}
N 460 200 460 260 {lab=net11}
N 230 560 230 620 {lab=net20}
N 460 560 460 620 {lab=net21}
N 110 650 190 650 {lab=Vin1}
N 500 650 570 650 {lab=Vin2}
N 270 170 410 170 {lab=Vb3}
N 410 100 410 170 {lab=Vb3}
N 400 100 410 100 {lab=Vb3}
N 400 90 400 100 {lab=Vb3}
N 410 170 420 170 {lab=Vb3}
N 160 410 230 410 {lab=net14}
N 230 410 230 500 {lab=net14}
N 230 320 230 410 {lab=net14}
N 460 410 460 500 {lab=net15}
N 460 320 460 410 {lab=net15}
N 460 410 520 410 {lab=net15}
N 560 730 560 740 {lab=Vout2}
N 560 730 570 730 {lab=Vout2}
N 560 440 560 730 {lab=Vout2}
N 320 730 320 740 {lab=net24}
N 320 730 460 730 {lab=net24}
N 460 680 460 730 {lab=net24}
N 320 720 320 730 {lab=net24}
N 230 720 320 720 {lab=net24}
N 230 680 230 720 {lab=net24}
N 120 710 120 740 {lab=Vout1}
N 120 440 120 710 {lab=Vout1}
N 80 710 120 710 {lab=Vout1}
N 80 710 80 720 {lab=Vout1}
N 70 720 80 720 {lab=Vout1}
N 400 120 400 140 {lab=Vb2}
N 390 140 400 140 {lab=Vb2}
N 390 140 390 290 {lab=Vb2}
N 390 290 420 290 {lab=Vb2}
N 270 290 390 290 {lab=Vb2}
N 110 520 190 520 {lab=Vb1}
N 190 490 190 520 {lab=Vb1}
N 190 490 280 490 {lab=Vb1}
N 280 490 280 530 {lab=Vb1}
N 270 530 280 530 {lab=Vb1}
N 280 530 420 530 {lab=Vb1}
N 160 770 170 770 {lab=Vb4}
N 170 730 170 770 {lab=Vb4}
N 110 730 170 730 {lab=Vb4}
N 370 770 520 770 {lab=Vb4}
N 370 710 370 770 {lab=Vb4}
N 170 710 370 710 {lab=Vb4}
N 170 710 170 730 {lab=Vb4}
N 110 810 120 810 {lab=VSS}
N 120 810 320 810 {lab=VSS}
N 320 810 340 810 {lab=VSS}
N 340 810 560 810 {lab=VSS}
N 560 810 570 810 {lab=VSS}
C {n2s_iopin.sym} 110 520 0 0 {name=n2s_p1 lab=Vb1}
C {n2s_iopin.sym} 400 120 0 0 {name=n2s_p2 lab=Vb2}
C {n2s_iopin.sym} 400 90 0 0 {name=n2s_p3 lab=Vb3}
C {n2s_iopin.sym} 110 730 0 0 {name=n2s_p4 lab=Vb4}
C {n2s_iopin.sym} 110 650 0 0 {name=n2s_p5 lab=Vin1}
C {n2s_iopin.sym} 570 650 0 1 {name=n2s_p6 lab=Vin2}
C {n2s_iopin.sym} 70 720 0 0 {name=n2s_p7 lab=Vout1}
C {n2s_iopin.sym} 570 730 0 1 {name=n2s_p8 lab=Vout2}
C {n2s_iopin.sym} 40 90 0 0 {name=n2s_p9 lab=VDD}
C {n2s_iopin.sym} 40 120 0 0 {name=n2s_p10 lab=VSS}
C {n2s_pmos3.sym} 420 260 0 0 {name=M6 disp=M6 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 520 740 0 0 {name=M12 disp=M12 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 500 620 0 1 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 420 140 0 0 {name=Mg_1 disp=Mg_1 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 160 740 0 1 {name=M11 disp=M11 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 520 380 0 0 {name=M10 disp=M10 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 420 500 0 0 {name=M4 disp=M4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 270 500 0 1 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 190 620 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_isrc.sym} 300 740 0 0 {name=Iss disp=Iss value=""}
C {n2s_pmos3.sym} 270 260 0 1 {name=M5 disp=M5 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 270 140 0 1 {name=M7 disp=M7 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 160 380 0 1 {name=Mg_2 disp=Mg_2 model=pmos format="@name @pinlist @@s @model"}
C {n2s_vdd.sym} 460 130 0 0 {name=n2s_v11 lab=VDD}
C {n2s_vdd.sym} 560 370 0 0 {name=n2s_v12 lab=VDD}
C {n2s_vdd.sym} 230 130 0 0 {name=n2s_v13 lab=VDD}
C {n2s_vdd.sym} 120 370 0 0 {name=n2s_v14 lab=VDD}
C {n2s_gnd.sym} 340 810 0 0 {name=n2s_g15 lab=VSS}
