v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 620 110 620 120 {lab=VDD}
N 760 190 760 200 {lab=VDD}
N 440 110 440 120 {lab=VDD}
N 300 190 300 200 {lab=VDD}
N 800 510 800 520 {lab=VSS}
N 260 510 260 520 {lab=VSS}
N 520 510 520 520 {lab=VSS}
N 840 480 850 480 {lab=Vb4}
N 210 480 220 480 {lab=Vb4}
N 440 180 440 200 {lab=net10}
N 620 180 620 200 {lab=net11}
N 480 150 520 150 {lab=Vb3}
N 520 100 520 150 {lab=Vb3}
N 520 150 580 150 {lab=Vb3}
N 210 390 360 390 {lab=Vin1}
N 700 390 850 390 {lab=Vin2}
N 260 440 300 440 {lab=Vout1}
N 300 260 300 440 {lab=Vout1}
N 210 440 260 440 {lab=Vout1}
N 260 440 260 450 {lab=Vout1}
N 800 440 850 440 {lab=Vout2}
N 760 440 800 440 {lab=Vout2}
N 760 260 760 440 {lab=Vout2}
N 800 440 800 450 {lab=Vout2}
N 250 520 260 520 {lab=VSS}
N 260 520 520 520 {lab=VSS}
N 520 520 530 520 {lab=VSS}
N 530 520 800 520 {lab=VSS}
N 800 520 810 520 {lab=VSS}
N 340 230 340 270 {lab=net14}
N 340 270 440 270 {lab=net14}
N 440 260 440 270 {lab=net14}
N 440 270 440 280 {lab=net14}
N 620 260 620 270 {lab=net15}
N 620 270 620 280 {lab=net15}
N 620 270 720 270 {lab=net15}
N 720 230 720 270 {lab=net15}
N 400 360 440 360 {lab=net20}
N 440 340 440 360 {lab=net20}
N 620 340 660 340 {lab=net21}
N 660 340 660 360 {lab=net21}
N 400 420 400 440 {lab=net24}
N 400 440 520 440 {lab=net24}
N 520 440 520 450 {lab=net24}
N 520 440 660 440 {lab=net24}
N 660 420 660 440 {lab=net24}
N 480 310 540 310 {lab=Vb1}
N 540 310 580 310 {lab=Vb1}
N 480 230 560 230 {lab=Vb2}
N 560 230 580 230 {lab=Vb2}
C {n2s_iopin.sym} 540 310 0 0 {name=n2s_p1 lab=Vb1}
C {n2s_iopin.sym} 560 230 0 0 {name=n2s_p2 lab=Vb2}
C {n2s_iopin.sym} 520 100 0 0 {name=n2s_p3 lab=Vb3}
C {n2s_iopin.sym} 210 390 0 0 {name=n2s_p4 lab=Vin1}
C {n2s_iopin.sym} 850 390 0 1 {name=n2s_p5 lab=Vin2}
C {n2s_iopin.sym} 210 440 0 0 {name=n2s_p6 lab=Vout1}
C {n2s_iopin.sym} 850 440 0 1 {name=n2s_p7 lab=Vout2}
C {n2s_iopin.sym} 210 480 0 0 {name=n2s_p8 lab=Vb4}
C {n2s_iopin.sym} 180 70 0 0 {name=n2s_p9 lab=VDD}
C {n2s_iopin.sym} 180 100 0 0 {name=n2s_p10 lab=VSS}
C {n2s_pmos3.sym} 580 200 0 0 {name=M6 disp=M6 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 840 450 0 1 {name=M12 disp=M12 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 700 360 0 1 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 580 120 0 0 {name=Mg_1 disp=Mg_1 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 220 450 0 0 {name=M11 disp=M11 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 720 200 0 0 {name=M10 disp=M10 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 580 280 0 0 {name=M4 disp=M4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 480 280 0 1 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 360 360 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_isrc.sym} 500 450 0 0 {name=Iss disp=Iss value=""}
C {n2s_pmos3.sym} 480 200 0 1 {name=M5 disp=M5 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 480 120 0 1 {name=M7 disp=M7 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 340 200 0 1 {name=Mg_2 disp=Mg_2 model=pmos format="@name @pinlist @@s @model"}
C {n2s_vdd.sym} 620 110 0 0 {name=n2s_v11 lab=VDD}
C {n2s_vdd.sym} 760 190 0 0 {name=n2s_v12 lab=VDD}
C {n2s_vdd.sym} 440 110 0 0 {name=n2s_v13 lab=VDD}
C {n2s_vdd.sym} 300 190 0 0 {name=n2s_v14 lab=VDD}
C {n2s_lab_pin.sym} 850 480 0 0 {name=n2s_l15 lab=Vb4}
C {n2s_gnd.sym} 530 520 0 0 {name=n2s_g16 lab=VSS}
