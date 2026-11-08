v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 2820 550 2820 560 {}
N 2820 790 2820 800 {}
N 2820 790 2850 790 {}
N 2820 550 2860 550 {}
N 2860 550 2860 790 {}
N 2850 790 2860 790 {}
N 160 590 380 590 {}
N 380 590 380 1490 {}
N 380 1490 1380 1490 {}
N 1380 1490 1380 1550 {}
N 2850 790 2850 1550 {}
N 1380 1550 2850 1550 {}
N 1360 1550 1380 1550 {}
N 2820 140 2820 550 {}
N 1540 350 1550 350 {}
N 1550 350 1550 380 {}
N 1420 380 1550 380 {}
N 1420 380 1420 430 {}
N 1420 430 1680 430 {}
N 1680 350 1680 430 {}
N 1680 350 2180 350 {}
N 1360 1310 1370 1310 {}
N 1550 350 1580 350 {}
N 1320 1340 1320 1380 {}
N 1370 1310 1370 1380 {}
N 1320 1380 1370 1380 {}
N 160 350 1010 350 {}
N 1010 350 1010 480 {}
N 1010 480 1420 480 {}
N 1370 1310 1420 1310 {}
N 1420 480 1420 1310 {}
N 1420 430 1420 480 {}
N 1320 1380 1320 1520 {}
N 1020 790 1070 790 {}
N 1070 790 1070 830 {}
N 1060 830 1070 830 {}
N 1020 140 1020 340 {}
N 1020 340 1250 340 {}
N 1250 340 1250 590 {}
N 1020 790 1020 800 {}
N 980 790 1020 790 {}
N 980 790 980 830 {}
N 460 830 980 830 {}
N 1260 590 1280 590 {}
N 1250 590 1260 590 {}
N 1260 590 1260 830 {}
N 1080 830 1260 830 {}
N 1070 830 1080 830 {}
N 2260 830 2780 830 {}
N 2260 830 2260 940 {}
N 1080 940 2260 940 {}
N 1080 830 1080 940 {}
N 1240 590 1250 590 {}
N 420 770 420 780 {}
N 420 770 1090 770 {}
N 1090 770 1090 910 {}
N 1090 910 1570 910 {}
N 1570 830 1570 910 {}
N 1570 830 2180 830 {}
N 420 780 420 800 {}
N 120 780 420 780 {}
N 120 620 120 780 {}
N 120 780 120 800 {}
N 2220 380 2220 440 {}
N 2220 440 2220 800 {}
N 1060 110 1290 110 {}
N 1290 110 1290 280 {}
N 1290 280 1370 280 {}
N 1370 280 1370 350 {}
N 1380 440 2220 440 {}
N 1380 350 1380 440 {}
N 1370 350 1380 350 {}
N 1360 350 1370 350 {}
N 1320 140 1320 260 {}
N 1320 260 1390 260 {}
N 1390 260 1390 310 {}
N 1620 380 1620 390 {}
N 1390 310 1480 310 {}
N 1480 310 1480 420 {}
N 1480 420 1620 420 {}
N 1620 390 1620 420 {}
N 1320 310 1390 310 {}
N 1320 310 1320 320 {}
N 1620 390 1660 390 {}
N 1660 290 1660 390 {}
N 1660 290 2270 290 {}
N 2270 110 2270 290 {}
N 2270 110 2780 110 {}
N 120 140 120 320 {}
N 1320 1100 1320 1280 {}
N 1620 140 1620 320 {}
N 2220 140 2220 320 {}
N 120 380 120 560 {}
N 1320 380 1320 560 {}
N 1320 620 1320 800 {}
N 1340 1580 1340 1640 {}
N 1040 860 1040 920 {}
N 440 860 440 920 {}
N 1320 1580 1320 1590 {}
N 2820 860 2820 870 {}
N 2220 860 2220 870 {}
N 1320 860 1320 870 {}
N 1020 860 1020 870 {}
N 420 860 420 870 {}
N 120 860 120 870 {}
N 2820 620 2820 630 {}
N 1320 1030 1320 1040 {}
N 2820 70 2820 80 {}
N 2220 70 2220 80 {}
N 1620 70 1620 80 {}
N 1320 70 1320 80 {}
N 1020 70 1020 80 {}
N 120 70 120 80 {}
N 2800 860 2800 870 {}
N 2200 860 2200 870 {}
N 1340 1340 1340 1350 {}
N 1300 620 1300 630 {}
N 140 620 140 630 {}
N 2200 380 2200 390 {}
N 1600 380 1600 390 {}
N 1340 380 1340 390 {}
N 140 380 140 390 {}
N 2800 140 2800 150 {}
N 1040 140 1040 150 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 2820 630 0 0 {name=p15 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 1540 350 0 0 {name=p30 lab=VB1 sim_pinnumber=3}
C {n2s_iopin.sym} 1240 590 0 0 {name=p31 lab=VB2 sim_pinnumber=4}
C {n2s_res_v.sym} 110 80 0 0 {name=R47 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 1060 80 0 1 {name=Q52 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 1310 80 0 0 {name=C58 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 1610 80 0 0 {name=R58 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 2210 80 0 0 {name=R50 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 2780 80 0 0 {name=Q56 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp4.sym} 160 320 0 1 {name=Q47 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 1360 320 0 1 {name=Q59 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp4.sym} 1580 320 0 0 {name=Q58 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp4.sym} 2180 320 0 0 {name=Q50 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp4.sym} 160 560 0 1 {name=Q48 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 1280 560 0 0 {name=Q60 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 2810 560 0 0 {name=R57 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 110 800 0 0 {name=C49 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 460 800 0 1 {name=Q49 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 1060 800 0 1 {name=Q53 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 1310 800 0 0 {name=R60 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp4.sym} 2180 800 0 0 {name=Q51 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 2780 800 0 0 {name=Q57 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 1310 1040 0 0 {name=R54 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp4.sym} 1360 1280 0 1 {name=Q54 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp4.sym} 1360 1520 0 1 {name=Q55 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 1020 70 0 0 {name=r2 lab=VDD}
C {n2s_gnd.sym} 1040 150 0 0 {name=r3 lab=0}
C {n2s_vdd.sym} 1320 70 0 0 {name=r4 lab=VDD}
C {n2s_vdd.sym} 1620 70 0 0 {name=r5 lab=VDD}
C {n2s_vdd.sym} 2220 70 0 0 {name=r6 lab=VDD}
C {n2s_vdd.sym} 2820 70 0 0 {name=r7 lab=VDD}
C {n2s_gnd.sym} 2800 150 0 0 {name=r8 lab=0}
C {n2s_gnd.sym} 140 390 0 0 {name=r9 lab=0}
C {n2s_gnd.sym} 1340 390 0 0 {name=r10 lab=0}
C {n2s_gnd.sym} 1600 390 0 0 {name=r11 lab=0}
C {n2s_gnd.sym} 2200 390 0 0 {name=r12 lab=0}
C {n2s_gnd.sym} 140 630 0 0 {name=r13 lab=0}
C {n2s_gnd.sym} 1300 630 0 0 {name=r14 lab=0}
C {n2s_gnd_named.sym} 120 870 0 0 {name=r16 lab=VSS}
C {n2s_gnd_named.sym} 420 870 0 0 {name=r17 lab=VSS}
C {n2s_gnd.sym} 440 920 0 0 {name=r18 lab=0}
C {n2s_gnd_named.sym} 1020 870 0 0 {name=r19 lab=VSS}
C {n2s_gnd.sym} 1040 920 0 0 {name=r20 lab=0}
C {n2s_gnd_named.sym} 1320 870 0 0 {name=r21 lab=VSS}
C {n2s_gnd_named.sym} 2220 870 0 0 {name=r22 lab=VSS}
C {n2s_lab_below.sym} 2200 870 0 1 {name=n23 lab=0}
C {n2s_gnd_named.sym} 2820 870 0 0 {name=r24 lab=VSS}
C {n2s_lab_below.sym} 2800 870 0 1 {name=n25 lab=0}
C {n2s_vdd.sym} 1320 1030 0 0 {name=r26 lab=VDD}
C {n2s_gnd.sym} 1340 1350 0 0 {name=r27 lab=0}
C {n2s_gnd_named.sym} 1320 1590 0 0 {name=r28 lab=VSS}
C {n2s_gnd.sym} 1340 1640 0 0 {name=r29 lab=0}
