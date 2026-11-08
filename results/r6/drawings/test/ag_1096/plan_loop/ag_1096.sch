v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 950 180 1520 180 {}
N 950 70 950 180 {}
N 420 70 950 70 {}
N 420 70 420 80 {}
N 1520 70 1520 180 {}
N 1520 70 1620 70 {}
N 1620 70 1620 80 {}
N 4020 70 4020 80 {}
N 3520 70 4020 70 {}
N 3520 70 3520 180 {}
N 2880 180 3520 180 {}
N 2880 70 2880 180 {}
N 2820 70 2880 70 {}
N 1520 180 2320 180 {}
N 2320 70 2320 180 {}
N 2320 70 2820 70 {}
N 420 60 420 70 {}
N 330 60 420 60 {}
N 330 60 330 80 {}
N 50 80 330 80 {}
N 2820 70 2820 80 {}
N 2220 50 2220 80 {}
N 2220 50 3420 50 {}
N 1020 70 1020 80 {}
N 960 70 1020 70 {}
N 960 20 960 70 {}
N 960 20 2220 20 {}
N 2220 20 2220 50 {}
N 3420 50 4620 50 {}
N 4620 50 4620 60 {}
N 4620 60 4620 80 {}
N 4620 60 4680 60 {}
N 4680 60 4680 80 {}
N 4680 80 4700 80 {}
N 3420 50 3420 80 {}
N 1060 110 1070 110 {}
N 1070 50 1070 110 {}
N 1020 50 1070 50 {}
N 4650 590 4690 590 {}
N 350 590 390 590 {}
N 4660 110 4700 110 {}
N 80 560 100 560 {}
N 100 550 100 560 {}
N 100 550 120 550 {}
N 120 550 120 560 {}
N 2440 590 2480 590 {}
N 4620 310 4620 320 {}
N 4620 140 4620 150 {}
N 4020 310 4020 320 {}
N 4020 140 4020 150 {}
N 1020 310 1020 320 {}
N 1020 140 1020 150 {}
N 420 310 420 320 {}
N 420 140 420 150 {}
N 2820 310 2820 320 {}
N 2820 140 2820 150 {}
N 3420 310 3420 320 {}
N 3420 140 3420 150 {}
N 1620 310 1620 320 {}
N 1620 140 1620 150 {}
N 2220 310 2220 320 {}
N 2220 140 2220 150 {}
N 4580 590 4590 590 {}
N 4320 550 4320 560 {}
N 4620 380 4620 390 {}
N 4020 380 4020 390 {}
N 720 550 720 560 {}
N 450 590 460 590 {}
N 1020 380 1020 390 {}
N 420 380 420 390 {}
N 3380 590 3390 590 {}
N 3120 550 3120 560 {}
N 3420 380 3420 390 {}
N 2820 380 2820 390 {}
N 1920 550 1920 560 {}
N 1650 590 1660 590 {}
N 2220 380 2220 390 {}
N 1620 380 1620 390 {}
N 4320 620 4320 630 {}
N 3120 620 3120 630 {}
N 2520 620 2520 630 {}
N 1920 620 1920 630 {}
N 720 620 720 630 {}
N 120 620 120 630 {}
N 3450 590 3460 590 {}
N 1580 590 1590 590 {}
N 3460 110 3470 110 {}
N 1570 110 1580 110 {}
N 370 110 380 110 {}
N 3970 110 3980 110 {}
N 2770 110 2780 110 {}
N 2260 110 2270 110 {}
N 4270 590 4280 590 {}
N 760 590 770 590 {}
N 160 590 170 590 {}
N 3070 590 3080 590 {}
N 2520 550 2520 560 {}
N 1960 590 1970 590 {}
N 4300 620 4300 630 {}
N 3100 620 3100 630 {}
N 2500 620 2500 630 {}
N 1940 620 1940 630 {}
N 740 620 740 630 {}
N 140 620 140 630 {}
N 4640 140 4640 150 {}
N 4000 140 4000 150 {}
N 3440 140 3440 150 {}
N 2800 140 2800 150 {}
N 2240 140 2240 150 {}
N 1600 140 1600 150 {}
N 1040 140 1040 150 {}
N 400 140 400 150 {}
C {n2s_iopin.sym} -80 45 0 0 {name=p75 lab=VSS sim_pinnumber=1}
C {n2s_opin.sym} 50 80 0 0 {name=p21 lab=IOUT1 sim_pinnumber=2}
C {n2s_opin.sym} 4700 80 0 1 {name=p22 lab=IOUT2 sim_pinnumber=3}
C {n2s_ipin.sym} 2440 590 0 0 {name=p23 lab=IB1 sim_pinnumber=4}
C {n2s_ipin.sym} 80 560 0 0 {name=p27 lab=IB2 sim_pinnumber=5}
C {n2s_ipin.sym} 350 590 0 0 {name=p39 lab=VRF1 sim_pinnumber=6}
C {n2s_ipin.sym} 4690 590 0 1 {name=p41 lab=VRF2 sim_pinnumber=7}
C {n2s_ipin.sym} 1020 50 0 0 {name=p31 lab=VLO1 sim_pinnumber=8}
C {n2s_ipin.sym} 4700 110 0 1 {name=p35 lab=VLO2 sim_pinnumber=9}
C {n2s_npn4.sym} 380 80 0 0 {name=Q1 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 1060 80 0 1 {name=Q0 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 1580 80 0 0 {name=Q11 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 2260 80 0 1 {name=Q12 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 2780 80 0 0 {name=Q13 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 3460 80 0 1 {name=Q10 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 3980 80 0 0 {name=Q3 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 4660 80 0 1 {name=Q2 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 410 320 0 0 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 1030 320 0 1 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 1610 320 0 0 {name=R6 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 2230 320 0 1 {name=R7 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 2810 320 0 0 {name=R4 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 3430 320 0 1 {name=R5 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 4010 320 0 0 {name=R3 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 4630 320 0 1 {name=R2 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 160 560 0 1 {name=Q6 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 450 580 0 1 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 760 560 0 1 {name=Q4 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 1650 580 0 1 {name=C3 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 1960 560 0 1 {name=Q8 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 2480 560 0 0 {name=Q9 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 3080 560 0 0 {name=Q7 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 3390 580 0 0 {name=C2 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_npn4.sym} 4280 560 0 0 {name=Q5 model=npn format="@name @@c @@b @@e @@s @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 4590 580 0 0 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_lab.sym} 400 150 0 0 {name=n1 lab=0}
C {n2s_lab.sym} 1040 150 0 0 {name=n2 lab=0}
C {n2s_lab.sym} 1600 150 0 0 {name=n3 lab=0}
C {n2s_lab.sym} 2240 150 0 0 {name=n4 lab=0}
C {n2s_lab.sym} 2800 150 0 0 {name=n5 lab=0}
C {n2s_lab.sym} 3440 150 0 0 {name=n6 lab=0}
C {n2s_lab.sym} 4000 150 0 0 {name=n7 lab=0}
C {n2s_lab.sym} 4640 150 0 0 {name=n8 lab=0}
C {n2s_lab.sym} 120 630 0 0 {name=n9 lab=VSS}
C {n2s_lab.sym} 140 630 0 0 {name=n10 lab=0}
C {n2s_lab.sym} 720 630 0 0 {name=n11 lab=VSS}
C {n2s_lab.sym} 740 630 0 0 {name=n12 lab=0}
C {n2s_lab.sym} 1920 630 0 0 {name=n13 lab=VSS}
C {n2s_lab.sym} 1940 630 0 0 {name=n14 lab=0}
C {n2s_lab.sym} 2520 630 0 0 {name=n15 lab=VSS}
C {n2s_lab.sym} 2500 630 0 0 {name=n16 lab=0}
C {n2s_lab.sym} 3120 630 0 0 {name=n17 lab=VSS}
C {n2s_lab.sym} 3100 630 0 0 {name=n18 lab=0}
C {n2s_lab.sym} 4320 630 0 0 {name=n19 lab=VSS}
C {n2s_lab.sym} 4300 630 0 0 {name=n20 lab=0}
C {n2s_lab.sym} 1970 590 0 0 {name=n24 lab=IB1}
C {n2s_lab.sym} 2520 550 0 0 {name=n25 lab=IB1}
C {n2s_lab.sym} 3070 590 0 0 {name=n26 lab=IB1}
C {n2s_lab.sym} 170 590 0 0 {name=n28 lab=IB2}
C {n2s_lab.sym} 770 590 0 0 {name=n29 lab=IB2}
C {n2s_lab.sym} 4270 590 0 0 {name=n30 lab=IB2}
C {n2s_lab.sym} 2270 110 0 0 {name=n32 lab=VLO1}
C {n2s_lab.sym} 2770 110 0 0 {name=n33 lab=VLO1}
C {n2s_lab.sym} 3970 110 0 0 {name=n34 lab=VLO1}
C {n2s_lab.sym} 370 110 0 0 {name=n36 lab=VLO2}
C {n2s_lab.sym} 1570 110 0 0 {name=n37 lab=VLO2}
C {n2s_lab.sym} 3470 110 0 0 {name=n38 lab=VLO2}
C {n2s_lab.sym} 1580 590 0 0 {name=n40 lab=VRF1}
C {n2s_lab.sym} 3460 590 0 0 {name=n42 lab=VRF2}
C {n2s_lab.sym} 1620 390 0 0 {name=n43 lab=net25}
C {n2s_lab.sym} 2220 390 0 0 {name=n44 lab=net25}
C {n2s_lab.sym} 1660 590 0 0 {name=n45 lab=net25}
C {n2s_lab.sym} 1920 550 0 0 {name=n46 lab=net25}
C {n2s_lab.sym} 2820 390 0 0 {name=n47 lab=net29}
C {n2s_lab.sym} 3420 390 0 0 {name=n48 lab=net29}
C {n2s_lab.sym} 3120 550 0 0 {name=n49 lab=net29}
C {n2s_lab.sym} 3380 590 0 0 {name=n50 lab=net29}
C {n2s_lab.sym} 420 390 0 0 {name=n51 lab=net35}
C {n2s_lab.sym} 1020 390 0 0 {name=n52 lab=net35}
C {n2s_lab.sym} 460 590 0 0 {name=n53 lab=net35}
C {n2s_lab.sym} 720 550 0 0 {name=n54 lab=net35}
C {n2s_lab.sym} 4020 390 0 0 {name=n55 lab=net39}
C {n2s_lab.sym} 4620 390 0 0 {name=n56 lab=net39}
C {n2s_lab.sym} 4320 550 0 0 {name=n57 lab=net39}
C {n2s_lab.sym} 4580 590 0 0 {name=n58 lab=net39}
C {n2s_lab.sym} 2220 150 0 0 {name=n59 lab=net54}
C {n2s_lab.sym} 2220 310 0 0 {name=n60 lab=net54}
C {n2s_lab.sym} 1620 150 0 0 {name=n61 lab=net55}
C {n2s_lab.sym} 1620 310 0 0 {name=n62 lab=net55}
C {n2s_lab.sym} 3420 150 0 0 {name=n63 lab=net56}
C {n2s_lab.sym} 3420 310 0 0 {name=n64 lab=net56}
C {n2s_lab.sym} 2820 150 0 0 {name=n65 lab=net57}
C {n2s_lab.sym} 2820 310 0 0 {name=n66 lab=net57}
C {n2s_lab.sym} 420 150 0 0 {name=n67 lab=net58}
C {n2s_lab.sym} 420 310 0 0 {name=n68 lab=net58}
C {n2s_lab.sym} 1020 150 0 0 {name=n69 lab=net59}
C {n2s_lab.sym} 1020 310 0 0 {name=n70 lab=net59}
C {n2s_lab.sym} 4020 150 0 0 {name=n71 lab=net60}
C {n2s_lab.sym} 4020 310 0 0 {name=n72 lab=net60}
C {n2s_lab.sym} 4620 150 0 0 {name=n73 lab=net61}
C {n2s_lab.sym} 4620 310 0 0 {name=n74 lab=net61}
