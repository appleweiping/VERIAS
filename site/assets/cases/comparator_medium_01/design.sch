v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 620 90 620 100 {lab=VDD}
N 780 90 780 100 {lab=VDD}
N 260 90 260 100 {lab=VDD}
N 460 90 460 100 {lab=VDD}
N 620 260 620 270 {lab=VSS}
N 780 260 780 270 {lab=VSS}
N 520 260 520 270 {lab=VSS}
N 780 390 780 400 {lab=VSS}
N 380 260 380 270 {lab=VSS}
N 680 260 680 270 {lab=VSS}
N 260 260 260 270 {lab=VSS}
N 140 230 150 230 {lab=Vsense}
N 730 360 730 410 {lab=RST_1}
N 730 360 740 360 {lab=RST_1}
N 570 130 580 130 {lab=RST_2}
N 570 80 570 130 {lab=RST_2}
N 300 130 330 130 {lab=RST_3}
N 330 80 330 130 {lab=RST_3}
N 190 260 190 410 {lab=Vramp}
N 330 230 340 230 {lab=RST_4}
N 330 230 330 410 {lab=RST_4}
N 780 190 780 200 {lab=Vout}
N 780 160 780 190 {lab=Vout}
N 750 190 780 190 {lab=Vout}
N 750 190 750 320 {lab=Vout}
N 750 320 780 320 {lab=Vout}
N 780 320 780 330 {lab=Vout}
N 780 320 800 320 {lab=Vout}
N 680 190 680 200 {lab=net6}
N 620 190 620 200 {lab=net6}
N 680 130 680 190 {lab=net6}
N 680 130 740 130 {lab=net6}
N 620 190 680 190 {lab=net6}
N 620 160 620 190 {lab=net6}
N 260 170 260 190 {lab=net5}
N 260 160 260 170 {lab=net5}
N 260 170 340 170 {lab=net5}
N 340 130 340 170 {lab=net5}
N 340 130 420 130 {lab=net5}
N 260 190 260 200 {lab=net5}
N 190 190 190 200 {lab=net5}
N 190 190 260 190 {lab=net5}
N 520 190 570 190 {lab=net9}
N 570 190 570 230 {lab=net9}
N 570 230 580 230 {lab=net9}
N 520 180 520 190 {lab=net9}
N 460 180 520 180 {lab=net9}
N 520 190 520 200 {lab=net9}
N 460 160 460 180 {lab=net9}
N 460 180 460 190 {lab=net9}
N 380 190 460 190 {lab=net9}
N 380 190 380 200 {lab=net9}
C {n2s_iopin.sym} 730 410 0 0 {name=n2s_p1 lab=RST_1}
C {n2s_iopin.sym} 570 80 0 0 {name=n2s_p2 lab=RST_2}
C {n2s_iopin.sym} 330 80 0 0 {name=n2s_p3 lab=RST_3}
C {n2s_iopin.sym} 330 410 0 0 {name=n2s_p4 lab=RST_4}
C {n2s_iopin.sym} 800 320 0 1 {name=n2s_p5 lab=Vout}
C {n2s_iopin.sym} 190 410 0 0 {name=n2s_p6 lab=Vramp}
C {n2s_iopin.sym} 140 230 0 0 {name=n2s_p7 lab=Vsense}
C {n2s_iopin.sym} 110 80 0 0 {name=n2s_p8 lab=VSS}
C {n2s_nmos3.sym} 580 200 0 0 {name=M5 disp=M5 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 740 330 0 0 {name=Mg disp=Mg model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 580 100 0 0 {name=M6 disp=M6 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 340 200 0 0 {name=M4 disp=M4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 740 100 0 0 {name=M7 disp=M7 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 300 100 0 1 {name=M2 disp=M2 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 150 200 0 0 {name=Mcomp disp=Mcomp model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 420 100 0 0 {name=M3 disp=M3 model=pmos format="@name @pinlist @@s @model"}
C {n2s_cap_v.sym} 670 260 2 1 {name=C3 disp=C3 value=""}
C {n2s_cap_v.sym} 250 260 2 1 {name=C1 disp=C1 value=""}
C {n2s_cap_v.sym} 770 200 0 0 {name=Cload disp=Cload value=""}
C {n2s_cap_v.sym} 510 200 0 0 {name=C2 disp=C2 value=""}
C {n2s_gnd.sym} 620 270 0 0 {name=n2s_g9 lab=VSS}
C {n2s_gnd.sym} 780 400 0 0 {name=n2s_g10 lab=VSS}
C {n2s_vdd.sym} 620 90 0 0 {name=n2s_v11 lab=VDD}
C {n2s_gnd.sym} 380 270 0 0 {name=n2s_g12 lab=VSS}
C {n2s_vdd.sym} 780 90 0 0 {name=n2s_v13 lab=VDD}
C {n2s_vdd.sym} 260 90 0 0 {name=n2s_v14 lab=VDD}
C {n2s_vdd.sym} 460 90 0 0 {name=n2s_v15 lab=VDD}
C {n2s_gnd.sym} 680 270 0 0 {name=n2s_g16 lab=VSS}
C {n2s_gnd.sym} 260 270 0 0 {name=n2s_g17 lab=VSS}
C {n2s_gnd.sym} 780 270 0 0 {name=n2s_g18 lab=VSS}
C {n2s_gnd.sym} 520 270 0 0 {name=n2s_g19 lab=VSS}
