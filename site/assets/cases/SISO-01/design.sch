v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 100 120 110 {lab=Vdd}
N 340 100 340 110 {lab=Vdd}
N 820 100 820 110 {lab=Vdd}
N 650 100 650 110 {lab=Vdd}
N 550 100 550 110 {lab=Vdd}
N 120 270 120 280 {lab=Vss}
N 820 370 820 380 {lab=Vss}
N 340 370 340 380 {lab=Vss}
N 550 370 550 380 {lab=Vss}
N 710 370 710 380 {lab=Vss}
N 90 340 200 340 {lab=Vin}
N 820 170 820 300 {lab=Vout}
N 820 300 820 310 {lab=Vout}
N 820 300 830 300 {lab=Vout}
N 710 300 710 310 {lab=net34}
N 760 340 780 340 {lab=net34}
N 650 300 710 300 {lab=net34}
N 650 170 650 300 {lab=net34}
N 710 300 760 300 {lab=net34}
N 760 300 760 340 {lab=net34}
N 750 340 760 340 {lab=net34}
N 340 300 340 310 {lab=net31}
N 380 340 390 340 {lab=net31}
N 390 340 510 340 {lab=net31}
N 390 240 410 240 {lab=net31}
N 390 240 390 290 {lab=net31}
N 340 290 340 300 {lab=net31}
N 340 290 390 290 {lab=net31}
N 340 170 340 290 {lab=net31}
N 390 290 390 340 {lab=net31}
N 260 340 310 340 {lab=net31}
N 310 300 310 340 {lab=net31}
N 310 300 340 300 {lab=net31}
N 550 170 550 190 {lab=net35}
N 470 240 550 240 {lab=net35}
N 550 240 550 310 {lab=net35}
N 700 140 780 140 {lab=net35}
N 700 140 700 190 {lab=net35}
N 550 190 700 190 {lab=net35}
N 550 190 550 240 {lab=net35}
N 120 180 120 210 {lab=net30}
N 120 180 170 180 {lab=net30}
N 170 140 170 180 {lab=net30}
N 120 170 120 180 {lab=net30}
N 580 140 610 140 {lab=net30}
N 580 140 580 180 {lab=net30}
N 500 180 580 180 {lab=net30}
N 500 140 500 180 {lab=net30}
N 500 140 510 140 {lab=net30}
N 370 140 500 140 {lab=net30}
N 370 140 370 180 {lab=net30}
N 290 180 370 180 {lab=net30}
N 290 140 290 180 {lab=net30}
N 290 140 300 140 {lab=net30}
N 170 140 290 140 {lab=net30}
N 160 140 170 140 {lab=net30}
N 110 100 120 100 {lab=Vdd}
N 120 100 340 100 {lab=Vdd}
N 340 100 470 100 {lab=Vdd}
N 470 100 550 100 {lab=Vdd}
N 550 100 650 100 {lab=Vdd}
N 650 100 820 100 {lab=Vdd}
N 820 100 830 100 {lab=Vdd}
N 330 380 340 380 {lab=Vss}
N 340 380 550 380 {lab=Vss}
N 550 380 580 380 {lab=Vss}
N 580 380 710 380 {lab=Vss}
N 710 380 820 380 {lab=Vss}
N 820 380 830 380 {lab=Vss}
C {n2s_iopin.sym} 90 340 0 0 {name=n2s_p1 lab=Vin}
C {n2s_iopin.sym} 830 300 0 1 {name=n2s_p2 lab=Vout}
C {n2s_iopin.sym} 60 100 0 0 {name=n2s_p3 lab=Vdd}
C {n2s_iopin.sym} 60 130 0 0 {name=n2s_p4 lab=Vss}
C {n2s_isrc.sym} 100 210 0 0 {name=Ibias disp=Ibias value=""}
C {n2s_pmos3.sym} 300 110 0 0 {name=M5 disp=M5 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 780 310 0 0 {name=M9 disp=M9 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 380 310 0 1 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 510 310 0 0 {name=M2223333 disp=M2223333 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 780 110 0 0 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 750 310 0 1 {name=M8 disp=M8 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 610 110 0 0 {name=M7 disp=M7 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 510 110 0 0 {name=M6 disp=M6 model=pmos format="@name @pinlist @@s @model"}
C {n2s_res_h.sym} 470 230 0 1 {name=R2 disp=R2 value=""}
C {n2s_res_h.sym} 200 330 0 0 {name=R1 disp=R1 value=""}
C {n2s_pmos3.sym} 160 110 0 1 {name=M4 disp=M4 model=pmos format="@name @pinlist @@s @model"}
C {n2s_gnd.sym} 120 280 0 0 {name=n2s_g5 lab=Vss}
C {n2s_vdd.sym} 470 100 0 0 {name=n2s_v6 lab=Vdd}
C {n2s_gnd.sym} 580 380 0 0 {name=n2s_g7 lab=Vss}
