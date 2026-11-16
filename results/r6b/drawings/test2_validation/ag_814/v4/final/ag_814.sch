v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 400 170 490 170 {}
N 400 170 400 310 {}
N 200 310 400 310 {}
N 490 110 490 170 {}
N 490 110 500 110 {}
N 200 280 200 310 {}
N 200 310 200 360 {}
N 490 170 590 170 {}
N 590 110 590 170 {}
N 590 110 800 110 {}
N 800 110 820 110 {}
N 910 110 1020 110 {}
N 910 110 910 170 {}
N 800 170 910 170 {}
N 800 110 800 170 {}
N 960 290 960 500 {}
N 860 280 860 290 {}
N 860 290 960 290 {}
N 1060 280 1060 290 {}
N 960 290 1060 290 {}
N 1060 290 1060 330 {}
N 1060 330 1230 330 {}
N 360 280 360 350 {}
N 360 350 360 360 {}
N 310 530 320 530 {}
N 360 350 390 350 {}
N 390 350 390 450 {}
N 310 450 390 450 {}
N 310 450 310 530 {}
N 240 530 310 530 {}
N 860 210 860 220 {}
N 860 140 860 210 {}
N 800 210 860 210 {}
N 800 210 800 220 {}
N 540 280 540 290 {}
N 540 290 540 500 {}
N 480 250 500 250 {}
N 500 250 500 290 {}
N 500 290 540 290 {}
N 1060 210 1150 210 {}
N 1150 210 1150 220 {}
N 1060 210 1060 220 {}
N 1060 140 1060 210 {}
N 360 210 360 220 {}
N 360 210 440 210 {}
N 440 210 440 220 {}
N 360 140 360 210 {}
N 200 210 200 220 {}
N 120 210 200 210 {}
N 120 210 120 220 {}
N 200 140 200 210 {}
N 240 110 290 110 {}
N 290 110 320 110 {}
N 290 70 290 110 {}
N 280 70 290 70 {}
N 240 390 290 390 {}
N 290 390 320 390 {}
N 280 350 290 350 {}
N 290 350 290 390 {}
N 290 250 320 250 {}
N 280 210 290 210 {}
N 290 210 290 250 {}
N 240 250 290 250 {}
N 360 420 360 500 {}
N 200 420 200 500 {}
N 540 140 540 220 {}
N 40 290 120 290 {}
N 120 280 120 290 {}
N 980 210 1010 210 {}
N 1010 210 1010 250 {}
N 1010 250 1020 250 {}
N 40 250 80 250 {}
N 1190 250 1230 250 {}
N 740 250 760 250 {}
N 900 250 940 250 {}
N 580 250 600 250 {}
N 960 560 960 570 {}
N 540 560 540 570 {}
N 360 560 360 570 {}
N 200 560 200 570 {}
N 800 280 800 290 {}
N 1150 280 1150 290 {}
N 1060 70 1060 80 {}
N 860 70 860 80 {}
N 540 70 540 80 {}
N 360 70 360 80 {}
N 200 70 200 80 {}
N 440 280 440 290 {}
C {n2s_vdd_pin.sym} 200 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 1150 290 0 0 {name=n2s_p6 lab=VSS sim_pinnumber=2}
C {n2s_opin.sym} 1230 330 0 1 {name=n2s_p18 lab=VOUT1 sim_pinnumber=3}
C {n2s_ipin.sym} 280 210 0 0 {name=n2s_p12 lab=VB1 sim_pinnumber=4}
C {n2s_ipin.sym} 280 350 0 0 {name=n2s_p13 lab=VB2 sim_pinnumber=5}
C {n2s_ipin.sym} 280 70 0 0 {name=n2s_p14 lab=VB3 sim_pinnumber=6}
C {n2s_ipin.sym} 600 250 0 1 {name=n2s_p15 lab=VB4 sim_pinnumber=7}
C {n2s_ipin.sym} 940 250 0 1 {name=n2s_p16 lab=VB5 sim_pinnumber=8}
C {n2s_ipin.sym} 980 210 0 0 {name=n2s_p17 lab=VB6 sim_pinnumber=9}
C {n2s_ipin.sym} 40 290 0 0 {name=n2s_p20 lab=IB1 sim_pinnumber=10}
C {n2s_ipin.sym} 740 250 0 0 {name=n2s_p21 lab=VCLK1 sim_pinnumber=11}
C {n2s_ipin.sym} 1230 250 0 1 {name=n2s_p22 lab=VCLK2 sim_pinnumber=12}
C {n2s_ipin.sym} 40 250 0 0 {name=n2s_p19 lab=VREF1 sim_pinnumber=13}
C {n2s_pmos3__t1.sym} 240 80 0 1 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 320 80 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 500 80 0 0 {name=M10 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 820 80 0 0 {name=M12 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 1020 80 0 0 {name=M15 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 80 220 0 0 {name=M9 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 240 220 0 1 {name=M3 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 320 220 0 0 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 480 220 0 1 {name=M8 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 580 220 0 1 {name=M11 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 760 220 0 0 {name=M13 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 900 220 0 1 {name=M14 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 1020 220 0 0 {name=M17 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 1190 220 0 1 {name=M16 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 240 360 0 1 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 320 360 0 0 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 240 500 0 1 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 320 500 0 0 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 530 500 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 950 500 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 360 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 540 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 860 70 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 1060 70 0 0 {name=n2s_r5 lab=VDD}
C {n2s_gnd_named.sym} 800 290 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 200 570 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 360 570 0 0 {name=n2s_r9 lab=VSS}
C {n2s_gnd_named.sym} 540 570 0 0 {name=n2s_r10 lab=VSS}
C {n2s_gnd_named.sym} 960 570 0 0 {name=n2s_r11 lab=VSS}
C {n2s_lab_below.sym} 440 290 0 0 {name=n2s_n23 lab=IB1}
C {n2s_lab.sym} 200 310 0 0 {name=n2s_n24 lab=net87}
C {n2s_lab.sym} 310 530 0 1 {name=n2s_n25 lab=net106}
C {n2s_lab_below.sym} 540 290 0 0 {name=n2s_n26 lab=net104}
C {n2s_lab.sym} 200 210 0 1 {name=n2s_n27 lab=net105}
C {n2s_lab.sym} 360 210 0 1 {name=n2s_n28 lab=net107}
C {n2s_lab.sym} 860 210 0 0 {name=n2s_n29 lab=net88}
C {n2s_lab.sym} 1060 210 0 0 {name=n2s_n30 lab=net91}
C {n2s_note_net.sym} 545 196 0 0 {name=n2s_t31 txt=net102}
C {n2s_note_net.sym} 205 456 0 0 {name=n2s_t32 txt=net103}
C {n2s_note_net.sym} 365 476 0 0 {name=n2s_t33 txt=net108}
