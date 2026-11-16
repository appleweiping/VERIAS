v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1300 450 1300 620 {}
N 1300 450 1370 450 {}
N 1070 410 1070 540 {}
N 1040 410 1070 410 {}
N 1040 410 1040 420 {}
N 1040 310 1040 410 {}
N 840 540 1070 540 {}
N 840 450 840 540 {}
N 800 450 840 450 {}
N 1300 620 1300 630 {}
N 1070 540 1210 540 {}
N 1210 540 1210 620 {}
N 1210 620 1300 620 {}
N 1200 620 1210 620 {}
N 760 410 760 420 {}
N 760 380 760 410 {}
N 720 410 720 580 {}
N 720 410 760 410 {}
N 760 380 850 380 {}
N 850 380 850 450 {}
N 850 450 1000 450 {}
N 500 580 500 630 {}
N 430 450 500 450 {}
N 500 450 500 580 {}
N 500 580 720 580 {}
N 720 580 720 620 {}
N 660 620 720 620 {}
N 760 310 760 380 {}
N 120 140 120 400 {}
N 210 280 210 400 {}
N 210 280 220 280 {}
N 210 400 250 400 {}
N 120 400 210 400 {}
N 250 400 250 420 {}
N 120 400 120 420 {}
N 1680 400 1680 420 {}
N 1680 140 1680 400 {}
N 1550 400 1550 420 {}
N 1590 400 1680 400 {}
N 1550 400 1590 400 {}
N 1590 280 1590 400 {}
N 1580 280 1590 280 {}
N 760 150 760 250 {}
N 760 150 900 150 {}
N 900 150 900 160 {}
N 900 160 1040 160 {}
N 1040 160 1040 250 {}
N 900 140 900 150 {}
N 290 200 290 210 {}
N 250 200 290 200 {}
N 250 140 250 200 {}
N 290 210 290 280 {}
N 280 280 290 280 {}
N 390 210 390 250 {}
N 290 210 390 210 {}
N 390 140 390 210 {}
N 1410 210 1410 250 {}
N 1410 140 1410 210 {}
N 1410 210 1510 210 {}
N 1510 280 1520 280 {}
N 1510 210 1510 280 {}
N 1550 140 1550 200 {}
N 1510 200 1550 200 {}
N 1510 200 1510 210 {}
N 670 110 680 110 {}
N 680 110 830 110 {}
N 680 110 680 160 {}
N 630 160 680 160 {}
N 630 140 630 160 {}
N 830 90 830 110 {}
N 820 90 830 90 {}
N 830 110 860 110 {}
N 390 310 390 420 {}
N 1410 310 1410 420 {}
N 1450 280 1480 280 {}
N 1480 270 1480 280 {}
N 560 620 600 620 {}
N 330 270 330 280 {}
N 330 280 350 280 {}
N 1300 690 1300 700 {}
N 500 690 500 700 {}
N 1680 480 1680 490 {}
N 1550 480 1550 490 {}
N 1410 480 1410 490 {}
N 1040 480 1040 490 {}
N 760 480 760 490 {}
N 390 480 390 490 {}
N 250 480 250 490 {}
N 120 480 120 490 {}
N 1680 70 1680 80 {}
N 1550 70 1550 80 {}
N 1410 70 1410 80 {}
N 900 70 900 80 {}
N 630 70 630 80 {}
N 390 70 390 80 {}
N 250 70 250 80 {}
N 120 70 120 80 {}
N 1130 620 1140 620 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 490 0 0 {name=n2s_p11 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 560 620 0 0 {name=n2s_p22 lab=VB1 sim_pinnumber=3}
C {n2s_ipin.sym} 820 90 0 0 {name=n2s_p21 lab=IB1 sim_pinnumber=4}
C {n2s_res_v__t1.sym} 110 80 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 240 80 0 0 {name=C4 model=capacitor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 380 80 0 0 {name=L2 model=inductor format="@name @@p @@n @model"}
C {n2s_pmos3__t1.sym} 670 80 0 1 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 860 80 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_ind_v__t1.sym} 1420 80 0 1 {name=L3 model=inductor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 1560 80 0 1 {name=C5 model=capacitor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 1690 80 0 1 {name=R2 model=resistor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 220 270 0 0 {name=C6 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 350 250 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_ind_v__t1.sym} 750 250 0 0 {name=L0 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v__t1.sym} 1050 250 0 1 {name=L1 model=inductor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 1450 250 0 1 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_h__t1.sym} 1580 270 0 1 {name=C8 model=capacitor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 110 420 0 0 {name=R1 model=resistor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 240 420 0 0 {name=C7 model=capacitor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 430 420 0 1 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 800 420 0 1 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 1000 420 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 1370 420 0 0 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_v__t1.sym} 1560 420 0 1 {name=C9 model=capacitor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 1690 420 0 1 {name=R3 model=resistor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 490 630 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 660 610 0 1 {name=C2 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_h__t1.sym} 1200 610 0 1 {name=C3 model=capacitor format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 1310 630 0 1 {name=C1 model=capacitor format="@name @@p @@n @model"}
C {n2s_vdd.sym} 250 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 390 70 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 630 70 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 900 70 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 1410 70 0 0 {name=n2s_r6 lab=VDD}
C {n2s_vdd.sym} 1550 70 0 0 {name=n2s_r7 lab=VDD}
C {n2s_vdd.sym} 1680 70 0 0 {name=n2s_r8 lab=VDD}
C {n2s_vdd.sym} 330 270 0 0 {name=n2s_r9 lab=VDD}
C {n2s_vdd.sym} 1480 270 0 0 {name=n2s_r10 lab=VDD}
C {n2s_gnd_named.sym} 250 490 0 0 {name=n2s_r12 lab=VSS}
C {n2s_gnd_named.sym} 390 490 0 0 {name=n2s_r13 lab=VSS}
C {n2s_gnd_named.sym} 760 490 0 0 {name=n2s_r14 lab=VSS}
C {n2s_gnd_named.sym} 1040 490 0 0 {name=n2s_r15 lab=VSS}
C {n2s_gnd_named.sym} 1410 490 0 0 {name=n2s_r16 lab=VSS}
C {n2s_gnd_named.sym} 1550 490 0 0 {name=n2s_r17 lab=VSS}
C {n2s_gnd_named.sym} 1680 490 0 0 {name=n2s_r18 lab=VSS}
C {n2s_gnd_named.sym} 500 700 0 0 {name=n2s_r19 lab=VSS}
C {n2s_gnd_named.sym} 1300 700 0 0 {name=n2s_r20 lab=VSS}
C {n2s_lab.sym} 1130 620 0 1 {name=n2s_n23 lab=VB1}
C {n2s_lab.sym} 500 580 0 0 {name=n2s_n24 lab=net12}
C {n2s_lab.sym} 1040 410 0 0 {name=n2s_n25 lab=net35}
C {n2s_lab.sym} 1410 210 0 0 {name=n2s_n26 lab=net27}
C {n2s_lab.sym} 1550 400 0 0 {name=n2s_n27 lab=net29}
C {n2s_lab.sym} 120 400 0 0 {name=n2s_n28 lab=net30}
C {n2s_lab.sym} 290 210 0 0 {name=n2s_n29 lab=net9}
C {n2s_lab.sym} 900 150 0 0 {name=n2s_n30 lab=net18}
C {n2s_note_net.sym} 1415 361 0 0 {name=n2s_t31 txt=net40}
C {n2s_note_net.sym} 395 361 0 0 {name=n2s_t32 txt=net41}
