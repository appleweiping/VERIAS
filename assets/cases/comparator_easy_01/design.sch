v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 160 140 160 160 {lab=P1}
N 200 140 200 200 {lab=P1}
N 120 160 430 160 {lab=P1}
N 430 110 430 340 {lab=P1}
N 430 110 460 110 {lab=P1}
N 430 340 460 340 {lab=P1}
N 500 140 500 200 {lab=Vout_2}
N 540 140 540 180 {lab=Vout_2}
N 270 180 580 180 {lab=Vout_2}
N 270 110 270 340 {lab=Vout_2}
N 240 110 270 110 {lab=Vout_2}
N 240 340 270 340 {lab=Vout_2}
N 80 110 120 110 {lab=Vout_1}
N 580 110 620 110 {lab=clk}
N 240 230 320 230 {lab=P2}
N 420 230 460 230 {lab=P3}
N 240 450 320 450 {lab=Vin}
N 420 450 460 450 {lab=Vramp}
N 200 480 200 510 {lab=VSS}
N 500 480 500 510 {lab=VSS}
N 160 50 200 50 {lab=net1}
N 160 50 160 80 {lab=net1}
N 200 50 500 50 {lab=net1}
N 200 50 200 80 {lab=net1}
N 500 50 540 50 {lab=net1}
N 500 50 500 80 {lab=net1}
N 540 50 540 80 {lab=net1}
N 200 260 200 310 {lab=net16}
N 500 260 500 310 {lab=net17}
N 500 370 500 420 {lab=net19}
N 200 370 200 420 {lab=net20}
C {n2s_ipin.sym} 80 650 0 0 {name=n2s_p1 lab=VSS}
C {n2s_ipin.sym} 80 110 0 0 {name=n2s_p2 lab=Vout_1}
C {n2s_ipin.sym} 620 110 0 1 {name=n2s_p3 lab=clk}
C {n2s_ipin.sym} 320 230 0 1 {name=n2s_p4 lab=P2}
C {n2s_ipin.sym} 420 230 0 0 {name=n2s_p5 lab=P3}
C {n2s_ipin.sym} 320 450 0 1 {name=n2s_p6 lab=Vin}
C {n2s_ipin.sym} 420 450 0 0 {name=n2s_p7 lab=Vramp}
C {n2s_opin.sym} 120 160 0 0 {name=n2s_p8 lab=P1}
C {n2s_opin.sym} 580 180 0 1 {name=n2s_p9 lab=Vout_2}
C {n2s_pmos3.sym} 120 80 0 0 {name=M7 disp=M7 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 240 80 0 1 {name=Mg_1 disp=Mg_1 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 460 80 0 0 {name=M10 disp=M10 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 580 80 0 1 {name=Mg_2 disp=Mg_2 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 240 200 0 1 {name=M5 disp=M5 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 460 200 0 0 {name=M6 disp=M6 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 240 310 0 1 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 460 310 0 0 {name=M4 disp=M4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 240 420 0 1 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 460 420 0 0 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_gnd.sym} 200 510 0 0 {name=n2s_g10 lab=VSS}
C {n2s_gnd.sym} 500 510 0 0 {name=n2s_g11 lab=VSS}
C {n2s_lab_pin.sym} 200 140 0 0 {name=n2s_l12 lab=P1}
C {n2s_lab_pin.sym} 500 140 0 0 {name=n2s_l13 lab=Vout_2}
