v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 50 590 60 590 {}
N 60 590 60 600 {}
N 50 600 60 600 {}
N 50 600 50 680 {}
N 50 680 670 680 {}
N 670 830 990 830 {}
N 670 680 670 830 {}
N 670 590 670 680 {}
N 670 590 680 590 {}
N 1050 830 1360 830 {}
N 1360 560 1360 830 {}
N 1360 560 1400 560 {}
N 1350 560 1360 560 {}
N 1350 550 1350 560 {}
N 1320 550 1350 550 {}
N 1320 380 1320 550 {}
N 1320 550 1320 560 {}
N 720 250 720 320 {}
N 720 250 1070 250 {}
N 1070 250 1070 350 {}
N 1070 350 1280 350 {}
N 720 140 720 250 {}
N 120 140 120 300 {}
N 120 300 120 320 {}
N 120 300 170 300 {}
N 170 300 170 350 {}
N 170 350 680 350 {}
N 160 350 170 350 {}
N 720 380 720 390 {}
N 1020 380 1020 390 {}
N 720 390 1020 390 {}
N 720 390 720 560 {}
N 160 590 170 590 {}
N 170 550 170 590 {}
N 120 550 170 550 {}
N 120 550 120 560 {}
N 120 380 120 550 {}
N 720 590 780 590 {}
N 780 590 780 600 {}
N 80 590 120 590 {}
N 80 590 80 600 {}
N 1320 620 1320 630 {}
N 720 620 720 630 {}
N 120 620 120 630 {}
N 1320 310 1320 320 {}
N 1020 310 1020 320 {}
N 720 70 720 80 {}
N 120 70 120 80 {}
N 1300 380 1300 390 {}
N 700 380 700 390 {}
N 140 380 140 390 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 630 0 0 {name=p8 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 50 590 0 0 {name=p13 lab=VIN sim_pinnumber=3}
C {n2s_opin.sym} 1400 560 0 1 {name=p14 lab=VOUT sim_pinnumber=4}
C {n2s_res_v.sym} 110 80 0 0 {name=RL5 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 710 80 0 0 {name=RL2 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 160 320 0 1 {name=Q2 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 680 320 0 0 {name=Q1 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 1010 320 0 0 {name=RL1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 1280 320 0 0 {name=Q3 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 160 560 0 1 {name=M2 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 680 560 0 0 {name=M1 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 1310 560 0 0 {name=RL3 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 990 820 0 0 {name=RL4 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 720 70 0 0 {name=r2 lab=VDD}
C {n2s_gnd.sym} 140 390 0 0 {name=r3 lab=0}
C {n2s_gnd.sym} 700 390 0 0 {name=r4 lab=0}
C {n2s_vdd.sym} 1020 310 0 0 {name=r5 lab=VDD}
C {n2s_vdd.sym} 1320 310 0 0 {name=r6 lab=VDD}
C {n2s_gnd.sym} 1300 390 0 0 {name=r7 lab=0}
C {n2s_gnd_named.sym} 80 600 0 0 {name=r9 lab=VSS}
C {n2s_gnd_named.sym} 720 630 0 0 {name=r10 lab=VSS}
C {n2s_gnd_named.sym} 780 600 0 0 {name=r11 lab=VSS}
C {n2s_gnd_named.sym} 1320 630 0 0 {name=r12 lab=VSS}
