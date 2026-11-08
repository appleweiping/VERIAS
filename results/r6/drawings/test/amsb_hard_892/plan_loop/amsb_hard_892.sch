v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 2220 790 2520 790 {}
N 2520 790 2520 800 {}
N 2220 790 2220 800 {}
N 2220 680 2220 790 {}
N 2220 620 2220 680 {}
N 760 590 780 590 {}
N 160 590 680 590 {}
N 680 590 680 660 {}
N 680 660 780 660 {}
N 780 590 780 660 {}
N 1000 680 2220 680 {}
N 1000 590 1000 680 {}
N 780 590 1000 590 {}
N 1320 380 1320 530 {}
N 620 530 1320 530 {}
N 620 530 620 830 {}
N 160 830 620 830 {}
N 1360 590 1580 590 {}
N 1360 550 1360 590 {}
N 1320 550 1360 550 {}
N 1320 550 1320 560 {}
N 1320 530 1320 550 {}
N 1020 790 1020 800 {}
N 1020 590 1020 790 {}
N 1020 590 1280 590 {}
N 720 620 720 790 {}
N 720 790 720 800 {}
N 720 790 1020 790 {}
N 1620 380 1620 390 {}
N 1620 390 1920 390 {}
N 1920 590 2180 590 {}
N 1920 390 1920 590 {}
N 1920 380 1920 390 {}
N 1620 390 1620 560 {}
N 720 140 720 320 {}
N 120 140 120 320 {}
N 1620 140 1620 320 {}
N 1320 140 1320 320 {}
N 720 380 720 560 {}
N 1620 620 1620 800 {}
N 1620 860 1620 1040 {}
N 140 1100 140 1160 {}
N 140 620 140 680 {}
N 120 860 120 870 {}
N 100 870 120 870 {}
N 100 860 100 870 {}
N 80 860 100 860 {}
N 80 380 100 380 {}
N 100 380 100 390 {}
N 100 390 120 390 {}
N 120 380 120 390 {}
N 1620 1100 1620 1110 {}
N 120 1100 120 1110 {}
N 2520 860 2520 870 {}
N 2220 860 2220 870 {}
N 1020 860 1020 870 {}
N 720 860 720 870 {}
N 1320 620 1320 630 {}
N 120 620 120 630 {}
N 120 790 120 800 {}
N 2220 550 2220 560 {}
N 1920 310 1920 320 {}
N 1620 70 1620 80 {}
N 1320 70 1320 80 {}
N 720 70 720 80 {}
N 120 70 120 80 {}
N 160 1070 170 1070 {}
N 120 1030 120 1040 {}
N 2170 830 2180 830 {}
N 1570 830 1580 830 {}
N 670 830 680 830 {}
N 120 550 120 560 {}
N 1570 350 1580 350 {}
N 1270 350 1280 350 {}
N 760 350 770 350 {}
N 160 350 170 350 {}
N 2200 860 2200 870 {}
N 700 860 700 870 {}
N 1300 620 1300 630 {}
N 1600 860 1600 870 {}
N 140 860 140 870 {}
N 2200 620 2200 630 {}
N 1600 620 1600 630 {}
N 740 620 740 630 {}
N 1600 380 1600 390 {}
N 1300 380 1300 390 {}
N 740 380 740 390 {}
N 140 380 140 390 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 630 0 0 {name=p10 lab=VSS sim_pinnumber=2}
C {n2s_opin.sym} 80 380 0 0 {name=p30 lab=VB1 sim_pinnumber=3}
C {n2s_opin.sym} 80 860 0 0 {name=p36 lab=VB2 sim_pinnumber=4}
C {n2s_res_v.sym} 110 80 0 0 {name=R54 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 710 80 0 0 {name=R47 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 1310 80 0 0 {name=R50 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 1610 80 0 0 {name=R58 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp4.sym} 160 320 0 1 {name=Q54 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp4.sym} 760 320 0 1 {name=Q47 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp4.sym} 1280 320 0 0 {name=Q50 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp4.sym} 1580 320 0 0 {name=Q58 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 1910 320 0 0 {name=C58 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp4.sym} 160 560 0 1 {name=Q55 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp4.sym} 760 560 0 1 {name=Q48 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp4.sym} 1280 560 0 0 {name=Q51 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 1580 560 0 0 {name=Q59 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 2180 560 0 0 {name=Q56 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 160 800 0 1 {name=Q52 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 680 800 0 0 {name=Q49 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 1010 800 0 0 {name=C49 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 1580 800 0 0 {name=Q60 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 2180 800 0 0 {name=Q57 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 2510 800 0 0 {name=R57 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 160 1040 0 1 {name=Q53 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 1610 1040 0 0 {name=R60 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 720 70 0 0 {name=r2 lab=VDD}
C {n2s_vdd.sym} 1320 70 0 0 {name=r3 lab=VDD}
C {n2s_vdd.sym} 1620 70 0 0 {name=r4 lab=VDD}
C {n2s_gnd.sym} 140 390 0 0 {name=r5 lab=0}
C {n2s_gnd.sym} 740 390 0 0 {name=r6 lab=0}
C {n2s_gnd.sym} 1300 390 0 0 {name=r7 lab=0}
C {n2s_gnd.sym} 1600 390 0 0 {name=r8 lab=0}
C {n2s_vdd.sym} 1920 310 0 0 {name=r9 lab=VDD}
C {n2s_gnd.sym} 140 680 0 0 {name=r11 lab=0}
C {n2s_gnd.sym} 740 630 0 0 {name=r12 lab=0}
C {n2s_gnd_named.sym} 1320 630 0 0 {name=r13 lab=VSS}
C {n2s_lab_below.sym} 1300 630 0 1 {name=n14 lab=0}
C {n2s_gnd.sym} 1600 630 0 0 {name=r15 lab=0}
C {n2s_vdd.sym} 2220 550 0 0 {name=r16 lab=VDD}
C {n2s_gnd.sym} 2200 630 0 0 {name=r17 lab=0}
C {n2s_vdd.sym} 120 790 0 0 {name=r18 lab=VDD}
C {n2s_gnd.sym} 140 870 0 0 {name=r19 lab=0}
C {n2s_gnd_named.sym} 720 870 0 0 {name=r20 lab=VSS}
C {n2s_lab_below.sym} 700 870 0 1 {name=n21 lab=0}
C {n2s_gnd_named.sym} 1020 870 0 0 {name=r22 lab=VSS}
C {n2s_gnd.sym} 1600 870 0 0 {name=r23 lab=0}
C {n2s_gnd_named.sym} 2220 870 0 0 {name=r24 lab=VSS}
C {n2s_lab_below.sym} 2200 870 0 1 {name=n25 lab=0}
C {n2s_gnd_named.sym} 2520 870 0 0 {name=r26 lab=VSS}
C {n2s_gnd_named.sym} 120 1110 0 0 {name=r27 lab=VSS}
C {n2s_gnd.sym} 140 1160 0 0 {name=r28 lab=0}
C {n2s_gnd_named.sym} 1620 1110 0 0 {name=r29 lab=VSS}
C {n2s_lab.sym} 170 350 0 0 {name=n31 lab=VB1}
C {n2s_lab.sym} 770 350 0 0 {name=n32 lab=VB1}
C {n2s_lab.sym} 1270 350 0 1 {name=n33 lab=VB1}
C {n2s_lab.sym} 1570 350 0 1 {name=n34 lab=VB1}
C {n2s_lab.sym} 120 550 0 0 {name=n35 lab=VB1}
C {n2s_lab.sym} 670 830 0 1 {name=n37 lab=VB2}
C {n2s_lab.sym} 1570 830 0 1 {name=n38 lab=VB2}
C {n2s_lab.sym} 2170 830 0 1 {name=n39 lab=VB2}
C {n2s_lab.sym} 120 1030 0 0 {name=n40 lab=VB2}
C {n2s_lab.sym} 170 1070 0 0 {name=n41 lab=VB2}
