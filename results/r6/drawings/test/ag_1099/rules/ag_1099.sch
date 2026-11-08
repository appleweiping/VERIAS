v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 160 590 380 590 {}
N 380 590 380 710 {}
N 380 710 1880 710 {}
N 1880 550 1880 710 {}
N 1920 550 1920 560 {}
N 1880 550 1920 550 {}
N 1880 350 1890 350 {}
N 1880 350 1880 550 {}
N 1650 110 1660 110 {}
N 1660 110 1660 350 {}
N 1650 350 1660 350 {}
N 1660 350 1660 380 {}
N 1620 380 1660 380 {}
N 1620 380 1620 550 {}
N 1660 110 1890 110 {}
N 1620 550 1620 560 {}
N 1590 550 1620 550 {}
N 1590 550 1590 590 {}
N 1060 590 1590 590 {}
N 2550 110 2560 110 {}
N 2560 110 2560 350 {}
N 2520 380 2520 540 {}
N 2520 380 2560 380 {}
N 2560 350 2560 380 {}
N 2520 540 2520 560 {}
N 1950 350 1970 350 {}
N 1970 350 2220 350 {}
N 2220 350 2220 540 {}
N 2220 540 2520 540 {}
N 2550 350 2560 350 {}
N 1970 110 1970 350 {}
N 1950 110 1970 110 {}
N 2220 540 2220 560 {}
N 420 390 420 560 {}
N 720 380 720 390 {}
N 420 390 720 390 {}
N 420 380 420 390 {}
N 120 140 120 310 {}
N 80 310 120 310 {}
N 80 310 80 350 {}
N 120 380 120 560 {}
N 80 380 120 380 {}
N 80 350 80 380 {}
N 80 350 90 350 {}
N 1050 350 1060 350 {}
N 1060 310 1060 350 {}
N 1020 310 1060 310 {}
N 1020 140 1020 310 {}
N 1060 350 1060 380 {}
N 1020 380 1060 380 {}
N 1020 380 1020 560 {}
N 1570 350 1590 350 {}
N 1570 110 1570 350 {}
N 1550 110 1570 110 {}
N 1570 110 1590 110 {}
N 2470 110 2470 350 {}
N 2470 350 2490 350 {}
N 2450 110 2470 110 {}
N 2470 110 2490 110 {}
N 150 350 380 350 {}
N 760 350 990 350 {}
N 720 150 720 320 {}
N 720 140 720 150 {}
N 690 150 720 150 {}
N 690 140 690 150 {}
N 680 140 690 140 {}
N 380 140 390 140 {}
N 390 140 390 150 {}
N 390 150 420 150 {}
N 420 140 420 150 {}
N 420 150 420 320 {}
N 1040 620 1040 680 {}
N 140 620 140 680 {}
N 2520 620 2520 630 {}
N 2220 620 2220 630 {}
N 1920 620 1920 630 {}
N 1620 620 1620 630 {}
N 1020 620 1020 630 {}
N 420 620 420 630 {}
N 120 620 120 630 {}
N 1020 70 1020 80 {}
N 720 70 720 80 {}
N 420 70 420 80 {}
N 120 70 120 80 {}
N 740 380 740 390 {}
N 400 380 400 390 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 630 0 0 {name=p7 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 1550 110 0 0 {name=p19 lab=VRF1 sim_pinnumber=3}
C {n2s_iopin.sym} 2450 110 0 0 {name=p18 lab=VLO1 sim_pinnumber=4}
C {n2s_iopin.sym} 380 140 0 0 {name=p16 lab=VIF1 sim_pinnumber=5}
C {n2s_iopin.sym} 680 140 0 0 {name=p17 lab=VIF2 sim_pinnumber=6}
C {n2s_res_v.sym} 110 80 0 0 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 410 80 0 0 {name=R2 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 730 80 0 1 {name=R3 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 1010 80 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 1590 100 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_h.sym} 1890 100 0 0 {name=L2 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_h.sym} 2490 100 0 0 {name=L1 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 150 340 0 1 {name=C6 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 380 320 0 0 {name=Q2 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 760 320 0 1 {name=Q3 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 990 340 0 0 {name=C7 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_h.sym} 1590 340 0 0 {name=L0 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_ind_h.sym} 1950 340 0 1 {name=L3 model=inductor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 2490 340 0 0 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 160 560 0 1 {name=Q1 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 410 560 0 0 {name=R4 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 1060 560 0 1 {name=Q0 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 1610 560 0 0 {name=C2 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 1910 560 0 0 {name=C5 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 2210 560 0 0 {name=C3 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 2510 560 0 0 {name=C4 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 420 70 0 0 {name=r5 lab=VDD}
C {n2s_vdd.sym} 720 70 0 0 {name=r6 lab=VDD}
C {n2s_vdd.sym} 1020 70 0 0 {name=r7 lab=VDD}
C {n2s_gnd.sym} 400 390 0 0 {name=r8 lab=0}
C {n2s_gnd.sym} 740 390 0 0 {name=r9 lab=0}
C {n2s_gnd.sym} 140 680 0 0 {name=r10 lab=0}
C {n2s_gnd_named.sym} 420 630 0 0 {name=r11 lab=VSS}
C {n2s_gnd_named.sym} 1020 630 0 0 {name=r12 lab=VSS}
C {n2s_gnd.sym} 1040 680 0 0 {name=r13 lab=0}
C {n2s_gnd_named.sym} 1620 630 0 0 {name=r14 lab=VSS}
C {n2s_gnd_named.sym} 1920 630 0 0 {name=r15 lab=VSS}
C {n2s_gnd_named.sym} 2220 630 0 0 {name=r16 lab=VSS}
C {n2s_gnd_named.sym} 2520 630 0 0 {name=r17 lab=VSS}
