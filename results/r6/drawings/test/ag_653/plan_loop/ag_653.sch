v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 2220 380 2220 550 {}
N 2220 550 2220 790 {}
N 2220 790 2520 790 {}
N 3150 590 3160 590 {}
N 2820 790 2820 800 {}
N 3160 590 3160 750 {}
N 2820 750 3160 750 {}
N 2820 750 2820 790 {}
N 2520 790 2820 790 {}
N 2220 790 2220 800 {}
N 2520 790 2520 1040 {}
N 1920 550 2220 550 {}
N 1920 550 1920 560 {}
N 1920 380 1920 550 {}
N 3160 590 3200 590 {}
N 820 110 1280 110 {}
N 820 110 820 430 {}
N 160 430 820 430 {}
N 120 140 120 310 {}
N 160 310 160 430 {}
N 120 310 160 310 {}
N 120 310 120 320 {}
N 160 430 160 590 {}
N 150 590 160 590 {}
N 1960 1070 1970 1070 {}
N 1970 1020 1970 1070 {}
N 1920 1020 1970 1020 {}
N 2220 860 2220 910 {}
N 1880 1020 1920 1020 {}
N 1880 910 1880 1020 {}
N 1880 830 1890 830 {}
N 1880 830 1880 910 {}
N 1880 910 2220 910 {}
N 2220 910 2220 1070 {}
N 2220 1070 2480 1070 {}
N 1920 1020 1920 1040 {}
N 1320 140 1320 300 {}
N 1320 300 1580 300 {}
N 1580 300 1580 350 {}
N 1580 350 1590 350 {}
N 1320 300 1320 320 {}
N 1580 300 1590 300 {}
N 1590 110 1590 300 {}
N 1590 110 1880 110 {}
N 670 110 680 110 {}
N 160 110 670 110 {}
N 670 110 670 180 {}
N 670 180 720 180 {}
N 720 140 720 180 {}
N 720 180 720 320 {}
N 720 380 720 390 {}
N 570 390 720 390 {}
N 570 380 570 390 {}
N 120 390 570 390 {}
N 120 380 120 390 {}
N 1320 380 1320 540 {}
N 1320 540 1320 560 {}
N 1320 540 1420 540 {}
N 1420 540 1420 620 {}
N 1420 620 1660 620 {}
N 1660 590 1660 620 {}
N 1650 590 1660 590 {}
N 1580 590 1590 590 {}
N 1580 380 1580 590 {}
N 1650 350 1660 350 {}
N 1660 350 1660 380 {}
N 1580 380 1660 380 {}
N 1360 350 1560 350 {}
N 1560 350 1560 380 {}
N 1560 380 1580 380 {}
N 1920 300 1970 300 {}
N 1970 300 1970 350 {}
N 1970 350 2180 350 {}
N 1920 300 1920 320 {}
N 1960 350 1970 350 {}
N 1920 140 1920 300 {}
N 1920 620 1920 630 {}
N 1920 630 1960 630 {}
N 1960 630 1960 830 {}
N 1960 830 2180 830 {}
N 1950 830 1960 830 {}
N 1940 1100 1940 1160 {}
N 40 350 80 350 {}
N 50 590 90 590 {}
N 3120 790 3120 800 {}
N 3080 590 3090 590 {}
N 760 350 770 350 {}
N 2520 1100 2520 1110 {}
N 1920 1100 1920 1110 {}
N 3120 860 3120 870 {}
N 2820 860 2820 870 {}
N 2220 310 2220 320 {}
N 1920 70 1920 80 {}
N 1320 70 1320 80 {}
N 720 70 720 80 {}
N 120 70 120 80 {}
N 1870 590 1880 590 {}
N 1360 590 1370 590 {}
N 1320 620 1320 630 {}
N 2500 1100 2500 1110 {}
N 2200 860 2200 870 {}
N 1900 620 1900 630 {}
N 1340 620 1340 630 {}
N 2200 380 2200 390 {}
N 1940 380 1940 390 {}
N 1340 380 1340 390 {}
N 740 380 740 390 {}
N 100 380 100 390 {}
N 1900 140 1900 150 {}
N 1300 140 1300 150 {}
N 700 140 700 150 {}
N 140 140 140 150 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 2820 870 0 0 {name=p18 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 350 0 0 {name=p25 lab=VIN1 sim_pinnumber=3}
C {n2s_opin.sym} 3200 590 0 1 {name=p26 lab=VOUT1 sim_pinnumber=4}
C {n2s_ipin.sym} 80 400 0 0 {name=p24 lab=IB1 sim_pinnumber=5}
C {n2s_ipin.sym} 50 590 0 0 {name=p27 lab=IB2 sim_pinnumber=6}
C {n2s_pnp4.sym} 160 80 0 1 {name=Q1 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp4.sym} 680 80 0 0 {name=Q0 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp4.sym} 1280 80 0 0 {name=Q2 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 1880 80 0 0 {name=Q6 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 80 320 0 0 {name=Q9 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 760 320 0 1 {name=Q10 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 1360 320 0 1 {name=Q5 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 1590 340 0 0 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 1960 320 0 1 {name=Q7 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 2180 320 0 0 {name=Q8 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 150 580 0 1 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp4.sym} 1360 560 0 1 {name=Q3 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 1590 580 0 0 {name=R2 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp4.sym} 1880 560 0 0 {name=Q4 model=pnp format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 3090 580 0 0 {name=R3 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 1950 820 0 1 {name=R5 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 2180 800 0 0 {name=Q11 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 2810 800 0 0 {name=R4 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 3110 800 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 1960 1040 0 1 {name=Q12 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 2480 1040 0 0 {name=Q13 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 140 150 0 0 {name=r6 lab=0}
C {n2s_vdd.sym} 720 70 0 0 {name=r7 lab=VDD}
C {n2s_gnd.sym} 700 150 0 0 {name=r8 lab=0}
C {n2s_vdd.sym} 1320 70 0 0 {name=r9 lab=VDD}
C {n2s_gnd.sym} 1300 150 0 0 {name=r10 lab=0}
C {n2s_vdd.sym} 1920 70 0 0 {name=r11 lab=VDD}
C {n2s_gnd.sym} 1900 150 0 0 {name=r12 lab=0}
C {n2s_gnd.sym} 100 390 0 0 {name=r13 lab=0}
C {n2s_gnd.sym} 740 390 0 0 {name=r14 lab=0}
C {n2s_gnd.sym} 1340 390 0 0 {name=r15 lab=0}
C {n2s_gnd.sym} 1940 390 0 0 {name=r16 lab=0}
C {n2s_vdd.sym} 2220 310 0 0 {name=r17 lab=VDD}
C {n2s_gnd.sym} 2200 390 0 0 {name=r18 lab=0}
C {n2s_gnd.sym} 1340 630 0 0 {name=r19 lab=0}
C {n2s_gnd.sym} 1900 630 0 0 {name=r20 lab=0}
C {n2s_gnd.sym} 2200 870 0 0 {name=r21 lab=0}
C {n2s_gnd_named.sym} 3120 870 0 0 {name=r22 lab=VSS}
C {n2s_gnd_named.sym} 1920 1110 0 0 {name=r23 lab=VSS}
C {n2s_gnd.sym} 1940 1160 0 0 {name=r24 lab=0}
C {n2s_gnd_named.sym} 2520 1110 0 0 {name=r25 lab=VSS}
C {n2s_lab_below.sym} 2500 1110 0 1 {name=n23 lab=0}
C {n2s_lab_below.sym} 1320 630 0 1 {name=n28 lab=IB2}
C {n2s_lab.sym} 1370 590 0 0 {name=n29 lab=IB2}
C {n2s_lab.sym} 1870 590 0 1 {name=n30 lab=IB2}
C {n2s_lab.sym} 770 350 0 0 {name=n31 lab=net8}
C {n2s_lab.sym} 3080 590 0 1 {name=n32 lab=net8}
C {n2s_lab.sym} 3120 790 0 0 {name=n33 lab=net8}
C {n2s_lab.sym} 570 380 0 0 {name=n34 lab=IB1}
