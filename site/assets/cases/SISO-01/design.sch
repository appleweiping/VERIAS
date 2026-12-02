v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 740 330 740 340 {lab=Vout}
N 740 280 740 330 {lab=Vout}
N 740 330 750 330 {lab=Vout}
N 630 330 630 340 {lab=net34}
N 680 370 700 370 {lab=net34}
N 670 370 680 370 {lab=net34}
N 680 330 680 370 {lab=net34}
N 630 330 680 330 {lab=net34}
N 630 160 630 330 {lab=net34}
N 510 160 510 210 {lab=net35}
N 400 210 510 210 {lab=net35}
N 400 210 400 220 {lab=net35}
N 510 210 510 250 {lab=net35}
N 510 250 700 250 {lab=net35}
N 510 250 510 340 {lab=net35}
N 120 280 120 410 {lab=Vss}
N 120 410 320 410 {lab=Vss}
N 320 400 320 410 {lab=Vss}
N 320 410 510 410 {lab=Vss}
N 510 400 510 410 {lab=Vss}
N 510 410 630 410 {lab=Vss}
N 630 400 630 410 {lab=Vss}
N 630 410 740 410 {lab=Vss}
N 740 400 740 410 {lab=Vss}
N 120 90 120 100 {lab=Vdd}
N 120 90 320 90 {lab=Vdd}
N 320 90 320 100 {lab=Vdd}
N 320 90 510 90 {lab=Vdd}
N 510 90 510 100 {lab=Vdd}
N 510 90 560 90 {lab=Vdd}
N 560 90 630 90 {lab=Vdd}
N 630 90 630 100 {lab=Vdd}
N 630 90 740 90 {lab=Vdd}
N 740 90 740 220 {lab=Vdd}
N 120 160 120 170 {lab=net30}
N 120 170 120 220 {lab=net30}
N 120 170 170 170 {lab=net30}
N 160 130 170 130 {lab=net30}
N 170 130 170 170 {lab=net30}
N 170 130 280 130 {lab=net30}
N 280 130 470 130 {lab=net30}
N 470 130 590 130 {lab=net30}
N 210 280 210 290 {lab=net31}
N 210 290 320 290 {lab=net31}
N 320 160 320 290 {lab=net31}
N 320 290 320 330 {lab=net31}
N 320 330 320 340 {lab=net31}
N 320 330 360 330 {lab=net31}
N 360 330 360 370 {lab=net31}
N 360 330 400 330 {lab=net31}
N 400 280 400 330 {lab=net31}
N 400 330 400 370 {lab=net31}
N 400 370 470 370 {lab=net31}
N 190 220 210 220 {lab=Vin}
C {n2s_iopin.sym} 190 220 0 0 {name=n2s_p1 lab=Vin}
C {n2s_iopin.sym} 750 330 0 1 {name=n2s_p2 lab=Vout}
C {n2s_iopin.sym} 60 90 0 0 {name=n2s_p3 lab=Vdd}
C {n2s_iopin.sym} 60 120 0 0 {name=n2s_p4 lab=Vss}
C {n2s_isrc.sym} 100 220 0 0 {name=Ibias disp=Ibias value=""}
C {n2s_pmos3.sym} 280 100 0 0 {name=M5 disp=M5 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 700 340 0 0 {name=M9 disp=M9 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 360 340 0 1 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 470 340 0 0 {name=M2223333 disp=M2223333 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 700 220 0 0 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 670 340 0 1 {name=M8 disp=M8 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 590 100 0 0 {name=M7 disp=M7 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 470 100 0 0 {name=M6 disp=M6 model=pmos format="@name @pinlist @@s @model"}
C {n2s_res_v.sym} 390 220 0 0 {name=R2 disp=R2 value=""}
C {n2s_res_v.sym} 200 220 0 0 {name=R1 disp=R1 value=""}
C {n2s_pmos3.sym} 160 100 0 1 {name=M4 disp=M4 model=pmos format="@name @pinlist @@s @model"}
C {n2s_gnd.sym} 320 410 0 0 {name=n2s_g5 lab=Vss}
C {n2s_vdd.sym} 560 90 0 0 {name=n2s_v6 lab=Vdd}
