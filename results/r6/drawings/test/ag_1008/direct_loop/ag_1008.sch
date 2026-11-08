v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1540 490 1570 490 {}
N 1470 490 1500 490 {}
N 1500 300 1500 460 {}
N 1500 280 1500 300 {}
N 1500 300 1560 300 {}
N 1560 250 1560 300 {}
N 1560 250 1580 250 {}
N 1540 250 1560 250 {}
N 1470 250 1500 250 {}
N 1500 160 1500 220 {}
N 1470 130 1500 130 {}
N 1540 130 1590 130 {}
N 1280 440 1340 440 {}
N 1280 440 1280 490 {}
N 1220 490 1280 490 {}
N 1280 490 1300 490 {}
N 1340 490 1370 490 {}
N 1340 440 1340 460 {}
N 1340 400 1340 440 {}
N 1260 370 1300 370 {}
N 1340 370 1370 370 {}
N 1340 280 1340 340 {}
N 1260 250 1300 250 {}
N 1340 250 1370 250 {}
N 1340 190 1340 220 {}
N 1340 160 1340 190 {}
N 1340 130 1370 130 {}
N 1280 190 1340 190 {}
N 1280 130 1280 190 {}
N 1140 490 1170 490 {}
N 1070 490 1100 490 {}
N 1100 400 1100 460 {}
N 1140 370 1170 370 {}
N 1070 370 1100 370 {}
N 1040 310 1040 600 {}
N 1040 310 1100 310 {}
N 1100 310 1100 340 {}
N 1100 280 1100 310 {}
N 1140 250 1170 250 {}
N 1070 250 1100 250 {}
N 1100 160 1100 220 {}
N 1280 130 1300 130 {}
N 1140 130 1280 130 {}
N 1070 130 1100 130 {}
N 910 490 940 490 {}
N 940 400 940 460 {}
N 940 370 970 370 {}
N 940 310 1000 310 {}
N 1000 310 1000 490 {}
N 980 490 1000 490 {}
N 940 310 940 340 {}
N 940 280 940 310 {}
N 880 190 940 190 {}
N 880 190 880 370 {}
N 880 370 900 370 {}
N 940 190 990 190 {}
N 940 190 940 220 {}
N 940 160 940 190 {}
N 940 130 970 130 {}
N 740 490 770 490 {}
N 670 490 700 490 {}
N 700 430 750 430 {}
N 700 430 700 460 {}
N 700 400 700 430 {}
N 700 310 700 340 {}
N 700 280 700 310 {}
N 740 250 770 250 {}
N 670 250 700 250 {}
N 700 160 700 220 {}
N 700 310 820 310 {}
N 820 130 820 310 {}
N 820 130 900 130 {}
N 740 130 820 130 {}
N 670 130 700 130 {}
N 460 490 500 490 {}
N 540 490 570 490 {}
N 540 400 540 460 {}
N 460 370 500 370 {}
N 540 370 570 370 {}
N 600 310 600 600 {}
N 540 310 600 310 {}
N 540 310 540 340 {}
N 540 280 540 310 {}
N 460 250 500 250 {}
N 540 250 570 250 {}
N 540 160 540 220 {}
N 540 130 570 130 {}
N 300 440 360 440 {}
N 360 440 360 490 {}
N 360 490 380 490 {}
N 340 490 360 490 {}
N 270 490 300 490 {}
N 300 440 300 460 {}
N 300 400 300 440 {}
N 340 370 370 370 {}
N 270 370 300 370 {}
N 300 280 300 340 {}
N 340 250 370 250 {}
N 270 250 300 250 {}
N 300 190 300 220 {}
N 300 160 300 190 {}
N 300 190 360 190 {}
N 360 130 360 190 {}
N 360 130 500 130 {}
N 340 130 360 130 {}
N 270 130 300 130 {}
N 140 490 170 490 {}
N 50 490 100 490 {}
N 140 300 140 460 {}
N 140 280 140 300 {}
N 140 250 170 250 {}
N 80 300 140 300 {}
N 80 250 80 300 {}
N 60 250 80 250 {}
N 80 250 100 250 {}
N 140 160 140 220 {}
N 140 130 170 130 {}
N 50 130 100 130 {}
N 50 580 90 580 {}
N 50 40 90 40 {}
C {n2s_iopin.sym} 50 40 0 0 {name=n2s_p6 lab=VDD sim_pinnumber=1}
C {n2s_iopin.sym} 50 580 0 0 {name=n2s_p7 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 50 130 0 0 {name=n2s_p1 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 1590 130 0 1 {name=n2s_p5 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 600 600 0 0 {name=n2s_p3 lab=VOUT1 sim_pinnumber=5}
C {n2s_iopin.sym} 1040 600 0 0 {name=n2s_p4 lab=VOUT2 sim_pinnumber=6}
C {n2s_iopin.sym} 50 490 0 0 {name=n2s_p2 lab=VB1 sim_pinnumber=7}
C {n2s_nmos4.sym} 100 100 0 0 {name=M10 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 100 220 0 0 {name=M12 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 100 460 0 0 {name=M20 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 340 100 0 1 {name=M1 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 340 220 0 1 {name=M8 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 340 340 0 1 {name=M14 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 340 460 0 1 {name=M25 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 500 100 0 0 {name=M0 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 500 220 0 0 {name=M7 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 500 340 0 0 {name=M16 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 500 460 0 0 {name=M27 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 740 100 0 1 {name=M5 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 740 220 0 1 {name=M6 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 690 340 0 0 {name=R0 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 740 460 0 1 {name=M22 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 900 100 0 0 {name=M4 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 930 220 0 0 {name=R1 model=resistor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 900 340 0 0 {name=M17 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 980 460 0 1 {name=M23 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 1140 100 0 1 {name=M3 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 1140 220 0 1 {name=M18 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 1140 340 0 1 {name=M19 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 1140 460 0 1 {name=M26 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 1300 100 0 0 {name=M2 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 1300 220 0 0 {name=M9 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 1300 340 0 0 {name=M13 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 1300 460 0 0 {name=M24 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 1540 100 0 1 {name=M11 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 1540 220 0 1 {name=M15 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 1540 460 0 1 {name=M21 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 90 40 0 0 {name=n2s_r8 lab=VDD}
C {n2s_gnd_named.sym} 90 580 0 0 {name=n2s_r9 lab=VSS}
C {n2s_vdd.sym} 140 100 0 0 {name=n2s_r10 lab=VDD}
C {n2s_vdd.sym} 300 100 0 0 {name=n2s_r11 lab=VDD}
C {n2s_vdd.sym} 540 100 0 0 {name=n2s_r12 lab=VDD}
C {n2s_vdd.sym} 700 100 0 0 {name=n2s_r13 lab=VDD}
C {n2s_vdd.sym} 940 100 0 0 {name=n2s_r14 lab=VDD}
C {n2s_vdd.sym} 1100 100 0 0 {name=n2s_r15 lab=VDD}
C {n2s_vdd.sym} 1340 100 0 0 {name=n2s_r16 lab=VDD}
C {n2s_vdd.sym} 1500 100 0 0 {name=n2s_r17 lab=VDD}
C {n2s_vdd.sym} 170 250 0 0 {name=n2s_r18 lab=VDD}
C {n2s_vdd.sym} 270 130 0 0 {name=n2s_r19 lab=VDD}
C {n2s_vdd.sym} 270 370 0 0 {name=n2s_r20 lab=VDD}
C {n2s_vdd.sym} 570 130 0 0 {name=n2s_r21 lab=VDD}
C {n2s_vdd.sym} 570 250 0 0 {name=n2s_r22 lab=VDD}
C {n2s_vdd.sym} 670 130 0 0 {name=n2s_r23 lab=VDD}
C {n2s_vdd.sym} 670 250 0 0 {name=n2s_r24 lab=VDD}
C {n2s_vdd.sym} 970 130 0 0 {name=n2s_r25 lab=VDD}
C {n2s_vdd.sym} 1070 130 0 0 {name=n2s_r26 lab=VDD}
C {n2s_vdd.sym} 1070 250 0 0 {name=n2s_r27 lab=VDD}
C {n2s_vdd.sym} 1370 130 0 0 {name=n2s_r28 lab=VDD}
C {n2s_vdd.sym} 1370 370 0 0 {name=n2s_r29 lab=VDD}
C {n2s_vdd.sym} 1470 250 0 0 {name=n2s_r30 lab=VDD}
C {n2s_gnd_named.sym} 140 520 0 0 {name=n2s_r31 lab=VSS}
C {n2s_gnd_named.sym} 300 520 0 0 {name=n2s_r32 lab=VSS}
C {n2s_gnd_named.sym} 540 520 0 0 {name=n2s_r33 lab=VSS}
C {n2s_gnd_named.sym} 700 520 0 0 {name=n2s_r34 lab=VSS}
C {n2s_gnd_named.sym} 940 520 0 0 {name=n2s_r35 lab=VSS}
C {n2s_gnd_named.sym} 1100 520 0 0 {name=n2s_r36 lab=VSS}
C {n2s_gnd_named.sym} 1340 520 0 0 {name=n2s_r37 lab=VSS}
C {n2s_gnd_named.sym} 1500 520 0 0 {name=n2s_r38 lab=VSS}
C {n2s_gnd_named.sym} 170 130 0 0 {name=n2s_r39 lab=VSS}
C {n2s_gnd_named.sym} 270 250 0 0 {name=n2s_r40 lab=VSS}
C {n2s_gnd_named.sym} 170 490 0 0 {name=n2s_r41 lab=VSS}
C {n2s_gnd_named.sym} 270 490 0 0 {name=n2s_r42 lab=VSS}
C {n2s_gnd_named.sym} 570 370 0 0 {name=n2s_r43 lab=VSS}
C {n2s_gnd_named.sym} 570 490 0 0 {name=n2s_r44 lab=VSS}
C {n2s_gnd_named.sym} 670 490 0 0 {name=n2s_r45 lab=VSS}
C {n2s_gnd_named.sym} 970 370 0 0 {name=n2s_r46 lab=VSS}
C {n2s_gnd_named.sym} 910 490 0 0 {name=n2s_r47 lab=VSS}
C {n2s_gnd_named.sym} 1070 370 0 0 {name=n2s_r48 lab=VSS}
C {n2s_gnd_named.sym} 1070 490 0 0 {name=n2s_r49 lab=VSS}
C {n2s_gnd_named.sym} 1370 250 0 0 {name=n2s_r50 lab=VSS}
C {n2s_gnd_named.sym} 1370 490 0 0 {name=n2s_r51 lab=VSS}
C {n2s_gnd_named.sym} 1470 130 0 0 {name=n2s_r52 lab=VSS}
C {n2s_gnd_named.sym} 1470 490 0 0 {name=n2s_r53 lab=VSS}
C {n2s_lab.sym} 60 250 0 0 {name=n2s_n54 lab=net19}
C {n2s_lab.sym} 370 250 0 0 {name=n2s_n55 lab=VIN1}
C {n2s_lab.sym} 370 370 0 0 {name=n2s_n56 lab=net33}
C {n2s_lab.sym} 380 490 0 0 {name=n2s_n57 lab=net28}
C {n2s_lab.sym} 460 250 0 0 {name=n2s_n58 lab=net38}
C {n2s_lab.sym} 460 370 0 0 {name=n2s_n59 lab=net46}
C {n2s_lab.sym} 460 490 0 0 {name=n2s_n60 lab=net18}
C {n2s_lab.sym} 770 250 0 0 {name=n2s_n61 lab=net38}
C {n2s_lab.sym} 750 430 0 0 {name=n2s_n62 lab=net38}
C {n2s_lab.sym} 770 490 0 0 {name=n2s_n63 lab=VB1}
C {n2s_lab.sym} 990 190 0 0 {name=n2s_n64 lab=net46}
C {n2s_lab.sym} 1170 250 0 0 {name=n2s_n65 lab=net38}
C {n2s_lab.sym} 1170 370 0 0 {name=n2s_n66 lab=net46}
C {n2s_lab.sym} 1170 490 0 0 {name=n2s_n67 lab=net28}
C {n2s_lab.sym} 1260 250 0 0 {name=n2s_n68 lab=VIN2}
C {n2s_lab.sym} 1260 370 0 0 {name=n2s_n69 lab=net19}
C {n2s_lab.sym} 1220 490 0 0 {name=n2s_n70 lab=net18}
C {n2s_lab.sym} 1580 250 0 0 {name=n2s_n71 lab=net33}
C {n2s_lab.sym} 1570 490 0 0 {name=n2s_n72 lab=VB1}
