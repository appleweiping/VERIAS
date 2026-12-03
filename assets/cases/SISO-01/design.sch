v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 170 60 230 60 {lab=net30}
N 230 60 470 60 {lab=net30}
N 470 60 690 60 {lab=net30}
N 170 60 170 140 {lab=net30}
N 140 140 170 140 {lab=net30}
N 170 140 170 210 {lab=net30}
N 100 210 170 210 {lab=net30}
N 100 170 100 210 {lab=net30}
N 100 210 100 330 {lab=net30}
N 230 60 230 140 {lab=net30}
N 230 140 260 140 {lab=net30}
N 470 60 470 140 {lab=net30}
N 470 140 500 140 {lab=net30}
N 690 60 690 140 {lab=net30}
N 690 140 720 140 {lab=net30}
N 160 250 210 250 {lab=Vin}
N 270 250 300 250 {lab=net31}
N 300 250 390 250 {lab=net31}
N 300 170 300 250 {lab=net31}
N 300 250 300 340 {lab=net31}
N 300 340 300 370 {lab=net31}
N 300 340 370 340 {lab=net31}
N 370 340 370 400 {lab=net31}
N 340 400 370 400 {lab=net31}
N 370 400 500 400 {lab=net31}
N 450 250 540 250 {lab=net35}
N 540 250 910 250 {lab=net35}
N 540 170 540 250 {lab=net35}
N 540 250 540 370 {lab=net35}
N 760 170 760 340 {lab=net34}
N 760 340 760 370 {lab=net34}
N 760 340 830 340 {lab=net34}
N 830 340 830 400 {lab=net34}
N 800 400 830 400 {lab=net34}
N 830 400 910 400 {lab=net34}
N 950 280 1070 280 {lab=Vout}
N 950 280 950 370 {lab=Vout}
N 100 20 100 110 {lab=Vdd}
N 100 20 300 20 {lab=Vdd}
N 300 20 300 110 {lab=Vdd}
N 300 20 510 20 {lab=Vdd}
N 510 20 540 20 {lab=Vdd}
N 540 20 540 110 {lab=Vdd}
N 540 20 760 20 {lab=Vdd}
N 760 20 760 110 {lab=Vdd}
N 760 20 950 20 {lab=Vdd}
N 950 20 950 220 {lab=Vdd}
N 100 390 100 480 {lab=Vss}
N 100 480 300 480 {lab=Vss}
N 300 430 300 480 {lab=Vss}
N 300 480 510 480 {lab=Vss}
N 510 480 540 480 {lab=Vss}
N 540 430 540 480 {lab=Vss}
N 540 480 760 480 {lab=Vss}
N 760 430 760 480 {lab=Vss}
N 760 480 950 480 {lab=Vss}
N 950 430 950 480 {lab=Vss}
C {n2s_iopin.sym} 30 620 0 0 {name=n2s_p1 lab=Vdd}
C {n2s_ipin.sym} 160 250 0 0 {name=n2s_p2 lab=Vin}
C {n2s_opin.sym} 1070 280 0 1 {name=n2s_p3 lab=Vout}
C {n2s_iopin.sym} 120 620 0 0 {name=n2s_p4 lab=Vss}
C {n2s_isrc.sym} 80 330 0 0 {name=Ibias disp=Ibias value=""}
C {n2s_pmos3.sym} 260 110 0 0 {name=M5 disp=M5 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 910 370 0 0 {name=M9 disp=M9 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 340 370 0 1 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 500 370 0 0 {name=M2223333 disp=M2223333 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 910 220 0 0 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 800 370 0 1 {name=M8 disp=M8 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 720 110 0 0 {name=M7 disp=M7 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 500 110 0 0 {name=M6 disp=M6 model=pmos format="@name @pinlist @@s @model"}
C {n2s_res_v.sym} 450 240 1 0 {name=R2 disp=R2 value=""}
C {n2s_res_v.sym} 210 260 3 0 {name=R1 disp=R1 value=""}
C {n2s_pmos3.sym} 140 110 0 1 {name=M4 disp=M4 model=pmos format="@name @pinlist @@s @model"}
C {n2s_vdd.sym} 510 20 0 0 {name=n2s_v5 lab=Vdd}
C {n2s_gnd.sym} 510 480 0 0 {name=n2s_g6 lab=Vss}
