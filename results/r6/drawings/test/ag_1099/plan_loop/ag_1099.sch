v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1950 1070 2870 1070 {}
N 2870 350 2870 1070 {}
N 2860 350 2870 350 {}
N 420 1270 420 1280 {}
N 150 1070 170 1070 {}
N 170 1070 170 1310 {}
N 150 1310 170 1310 {}
N 390 1270 420 1270 {}
N 390 1270 390 1310 {}
N 170 1310 390 1310 {}
N 720 1070 990 1070 {}
N 720 1070 720 1260 {}
N 720 1260 720 1280 {}
N 460 1260 720 1260 {}
N 450 830 460 830 {}
N 460 830 460 1260 {}
N 420 1260 420 1270 {}
N 420 1260 460 1260 {}
N 150 350 170 350 {}
N 380 350 680 350 {}
N 170 350 380 350 {}
N 380 830 390 830 {}
N 380 550 380 830 {}
N 380 350 380 550 {}
N 420 550 420 560 {}
N 380 550 420 550 {}
N 170 110 170 350 {}
N 150 110 170 110 {}
N 2220 290 2220 320 {}
N 2220 290 2890 290 {}
N 2890 290 2890 300 {}
N 2890 300 2900 300 {}
N 2220 140 2220 290 {}
N 1350 350 2180 350 {}
N 2520 540 2520 550 {}
N 2520 540 2820 540 {}
N 2820 380 2820 540 {}
N 2220 550 2520 550 {}
N 2220 380 2220 550 {}
N 2520 550 2520 560 {}
N 720 140 720 310 {}
N 760 350 1290 350 {}
N 760 310 760 350 {}
N 720 310 760 310 {}
N 720 310 720 320 {}
N 1320 1070 1320 1280 {}
N 1320 1070 1580 1070 {}
N 1050 1070 1320 1070 {}
N 1620 860 1620 1030 {}
N 1620 1030 1620 1040 {}
N 1620 1030 1660 1030 {}
N 1660 1030 1660 1070 {}
N 1660 1070 1890 1070 {}
N 70 110 90 110 {}
N 70 110 70 350 {}
N 70 350 90 350 {}
N 50 110 70 110 {}
N 70 1070 90 1070 {}
N 50 1070 70 1070 {}
N 70 1310 90 1310 {}
N 70 1070 70 1310 {}
N 2820 310 2820 320 {}
N 2820 310 2880 310 {}
N 2880 310 2880 320 {}
N 2880 320 2900 320 {}
N 2820 140 2820 310 {}
N 1320 1340 1320 1350 {}
N 720 1340 720 1350 {}
N 420 1340 420 1350 {}
N 1620 1100 1620 1110 {}
N 2520 620 2520 630 {}
N 420 620 420 630 {}
N 720 380 720 390 {}
N 1620 790 1620 800 {}
N 2820 70 2820 80 {}
N 2220 70 2220 80 {}
N 720 70 720 80 {}
N 1600 1100 1600 1110 {}
N 700 380 700 390 {}
N 2840 380 2840 390 {}
N 2200 380 2200 390 {}
C {n2s_vdd_pin.sym} 720 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 720 390 0 0 {name=p4 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 50 110 0 0 {name=p19 lab=VRF1 sim_pinnumber=3}
C {n2s_ipin.sym} 50 1070 0 0 {name=p18 lab=VLO1 sim_pinnumber=4}
C {n2s_opin.sym} 2900 320 0 1 {name=p16 lab=VIF1 sim_pinnumber=5}
C {n2s_opin.sym} 2900 300 0 1 {name=p17 lab=VIF2 sim_pinnumber=6}
C {n2s_cap_h.sym} 90 100 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 710 80 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 2210 80 0 0 {name=R3 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 2830 80 0 1 {name=R2 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_h.sym} 90 340 0 0 {name=L0 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 680 320 0 0 {name=Q0 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 1350 340 0 1 {name=C7 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 2180 320 0 0 {name=Q3 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 2860 320 0 1 {name=Q2 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 410 560 0 0 {name=C2 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 2510 560 0 0 {name=R4 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_h.sym} 390 820 0 0 {name=L2 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 1610 800 0 0 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_h.sym} 90 1060 0 0 {name=L1 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_h.sym} 990 1060 0 0 {name=L3 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 1580 1040 0 0 {name=Q1 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 1950 1060 0 1 {name=C6 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 90 1300 0 0 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 410 1280 0 0 {name=C3 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 710 1280 0 0 {name=C4 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 1310 1280 0 0 {name=C5 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 2220 70 0 0 {name=r5 lab=VDD}
C {n2s_vdd.sym} 2820 70 0 0 {name=r6 lab=VDD}
C {n2s_lab_below.sym} 700 390 0 1 {name=n5 lab=0}
C {n2s_gnd.sym} 2200 390 0 0 {name=r7 lab=0}
C {n2s_gnd.sym} 2840 390 0 0 {name=r8 lab=0}
C {n2s_gnd_named.sym} 420 630 0 0 {name=r9 lab=VSS}
C {n2s_gnd_named.sym} 2520 630 0 0 {name=r10 lab=VSS}
C {n2s_vdd.sym} 1620 790 0 0 {name=r11 lab=VDD}
C {n2s_gnd_named.sym} 1620 1110 0 0 {name=r12 lab=VSS}
C {n2s_lab_below.sym} 1600 1110 0 1 {name=n12 lab=0}
C {n2s_gnd_named.sym} 420 1350 0 0 {name=r13 lab=VSS}
C {n2s_gnd_named.sym} 720 1350 0 0 {name=r14 lab=VSS}
C {n2s_gnd_named.sym} 1320 1350 0 0 {name=r15 lab=VSS}
