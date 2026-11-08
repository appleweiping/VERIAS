v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 690 150 720 150 {}
N 690 110 690 150 {}
N 160 110 690 110 {}
N 720 150 720 320 {}
N 720 140 720 150 {}
N 660 550 660 590 {}
N 570 550 660 550 {}
N 570 350 570 550 {}
N 150 350 570 350 {}
N 640 590 660 590 {}
N 660 590 680 590 {}
N 720 860 720 870 {}
N 590 870 720 870 {}
N 590 350 590 870 {}
N 590 350 680 350 {}
N 720 1020 720 1040 {}
N 720 870 720 1020 {}
N 670 1070 680 1070 {}
N 670 1020 670 1070 {}
N 670 1020 720 1020 {}
N 720 380 720 390 {}
N 720 390 720 560 {}
N 720 390 1020 390 {}
N 1020 140 1020 390 {}
N 120 140 120 150 {}
N 80 150 120 150 {}
N 80 150 80 250 {}
N 80 250 80 350 {}
N 120 380 120 560 {}
N 80 380 120 380 {}
N 80 350 80 380 {}
N 80 250 90 250 {}
N 80 350 90 350 {}
N 720 1100 720 1270 {}
N 670 1310 680 1310 {}
N 670 1270 670 1310 {}
N 670 1270 720 1270 {}
N 720 1270 720 1280 {}
N 720 1310 780 1310 {}
N 780 1310 780 1320 {}
N 720 590 780 590 {}
N 780 590 780 600 {}
N 720 1340 720 1350 {}
N 720 620 720 630 {}
N 120 620 120 630 {}
N 720 790 720 800 {}
N 1020 70 1020 80 {}
N 720 70 720 80 {}
N 120 70 120 80 {}
N 700 1100 700 1110 {}
N 700 380 700 390 {}
N 140 140 140 150 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 630 0 0 {name=p6 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 640 590 0 0 {name=p13 lab=VIN sim_pinnumber=3}
C {n2s_iopin.sym} 160 160 0 1 {name=p14 lab=VOUT sim_pinnumber=4}
C {n2s_npn4.sym} 160 80 0 1 {name=Q3 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 710 80 0 0 {name=RL2 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 1010 80 0 0 {name=RL1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 150 340 0 1 {name=RL4 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 680 320 0 0 {name=Q1 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 110 560 0 0 {name=RL3 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 680 560 0 0 {name=M1 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 710 800 0 0 {name=RL5 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 680 1040 0 0 {name=Q2 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 680 1280 0 0 {name=M2 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 140 150 0 0 {name=r2 lab=0}
C {n2s_vdd.sym} 720 70 0 0 {name=r3 lab=VDD}
C {n2s_vdd.sym} 1020 70 0 0 {name=r4 lab=VDD}
C {n2s_gnd.sym} 700 390 0 0 {name=r5 lab=0}
C {n2s_gnd_named.sym} 720 630 0 0 {name=r7 lab=VSS}
C {n2s_gnd_named.sym} 780 600 0 0 {name=r8 lab=VSS}
C {n2s_vdd.sym} 720 790 0 0 {name=r9 lab=VDD}
C {n2s_gnd.sym} 700 1110 0 0 {name=r10 lab=0}
C {n2s_gnd_named.sym} 720 1350 0 0 {name=r11 lab=VSS}
C {n2s_gnd_named.sym} 780 1320 0 0 {name=r12 lab=VSS}
C {n2s_lab.sym} 90 250 0 0 {name=n15 lab=VOUT}
