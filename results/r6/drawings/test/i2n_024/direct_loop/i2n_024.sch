v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 1960 230 2020 230 {}
N 790 230 840 230 {}
N 580 100 600 100 {}
N 580 100 580 130 {}
N 560 130 580 130 {}
N 280 130 340 130 {}
N 1550 130 1600 130 {}
N 1400 130 1460 130 {}
N 1160 130 1220 130 {}
N 920 130 980 130 {}
N 140 130 200 130 {}
N 1550 30 1600 30 {}
N 1400 30 1460 30 {}
N 1160 30 1220 30 {}
N 920 30 980 30 {}
N 140 30 200 30 {}
N 660 30 720 30 {}
N 350 30 410 30 {}
N 2060 180 2100 180 {}
N 1920 180 2060 180 {}
N 2060 180 2060 200 {}
N 1920 180 1920 200 {}
N 1920 80 1920 180 {}
N 1920 60 1920 80 {}
N 1860 80 1920 80 {}
N 1860 30 1860 80 {}
N 1860 30 1880 30 {}
N 1850 150 1850 180 {}
N 1850 230 1880 230 {}
N 1850 180 1850 230 {}
N 1780 180 1850 180 {}
N 1780 180 1780 200 {}
N 1780 160 1780 180 {}
N 1780 80 1800 80 {}
N 1800 80 1800 130 {}
N 1780 130 1800 130 {}
N 1780 80 1780 100 {}
N 1780 60 1780 80 {}
N 1720 130 1740 130 {}
N 1720 30 1740 30 {}
N 1640 180 1710 180 {}
N 1710 180 1710 230 {}
N 1710 230 1740 230 {}
N 1680 230 1710 230 {}
N 1600 190 1640 190 {}
N 1640 190 1640 200 {}
N 1640 180 1640 190 {}
N 1640 160 1640 180 {}
N 1640 80 1660 80 {}
N 1660 80 1660 130 {}
N 1640 130 1660 130 {}
N 1640 80 1640 100 {}
N 1640 60 1640 80 {}
N 1500 160 1500 200 {}
N 1500 80 1520 80 {}
N 1520 80 1520 130 {}
N 1500 130 1520 130 {}
N 1500 80 1500 100 {}
N 1500 60 1500 80 {}
N 1380 330 1400 330 {}
N 1260 280 1280 280 {}
N 1260 280 1260 300 {}
N 1260 260 1260 280 {}
N 1340 180 1340 300 {}
N 1260 180 1340 180 {}
N 1260 180 1260 200 {}
N 1260 160 1260 180 {}
N 1260 80 1280 80 {}
N 1280 80 1280 130 {}
N 1260 130 1280 130 {}
N 1260 80 1260 100 {}
N 1260 60 1260 80 {}
N 1100 280 1140 280 {}
N 1100 280 1100 300 {}
N 1100 260 1100 280 {}
N 960 330 980 330 {}
N 1020 260 1020 300 {}
N 1100 180 1100 200 {}
N 1020 180 1100 180 {}
N 1020 180 1020 200 {}
N 1020 160 1020 180 {}
N 1020 80 1040 80 {}
N 1040 80 1040 130 {}
N 1020 130 1040 130 {}
N 1020 80 1020 100 {}
N 1020 60 1020 80 {}
N 820 100 820 140 {}
N 880 140 880 200 {}
N 820 140 880 140 {}
N 760 140 820 140 {}
N 760 180 760 200 {}
N 760 140 760 180 {}
N 760 60 760 140 {}
N 540 230 720 230 {}
N 540 180 540 230 {}
N 700 180 760 180 {}
N 620 180 640 180 {}
N 540 180 560 180 {}
N 520 180 540 180 {}
N 380 180 450 180 {}
N 450 180 450 230 {}
N 450 230 480 230 {}
N 420 230 450 230 {}
N 520 180 520 200 {}
N 520 160 520 180 {}
N 380 180 380 200 {}
N 380 160 380 180 {}
N 500 80 500 130 {}
N 500 130 520 130 {}
N 400 80 400 130 {}
N 380 130 400 130 {}
N 450 60 450 80 {}
N 520 80 520 100 {}
N 500 80 520 80 {}
N 450 80 500 80 {}
N 400 80 450 80 {}
N 380 80 400 80 {}
N 380 80 380 100 {}
N 240 180 240 200 {}
N 240 160 240 180 {}
N 240 80 260 80 {}
N 260 80 260 130 {}
N 240 130 260 130 {}
N 240 80 240 100 {}
N 240 60 240 80 {}
N 170 180 240 180 {}
N 170 180 170 230 {}
N 170 230 200 230 {}
N 140 230 170 230 {}
N 100 80 100 200 {}
N 100 60 100 80 {}
N 0 30 40 30 {}
N 40 80 100 80 {}
N 40 30 40 80 {}
N 40 30 60 30 {}
C {n2s_iopin.sym} -50 -25 0 0 {name=n2s_p1 lab=vdd! sim_pinnumber=1}
C {n2s_pmos3.sym} 60 0 0 0 {name=M21 body=vdd! model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 140 200 0 1 {name=M7 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 200 0 0 0 {name=M23 body=vdd! model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 200 100 0 0 {name=M22 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 200 200 0 0 {name=M6 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 410 0 0 0 {name=M18 body=vdd! model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 340 100 0 0 {name=M20 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 560 100 0 1 {name=M19 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 420 200 0 1 {name=M8 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 480 200 0 0 {name=M9 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 560 170 0 0 {name=R1 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 640 170 0 0 {name=C1 model=cap format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 720 0 0 0 {name=M17 body=vdd! model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 720 200 0 0 {name=M10 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 840 200 0 0 {name=M1 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 980 0 0 0 {name=M16 body=vdd! model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 980 100 0 0 {name=M15 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 1010 200 0 0 {name=R4 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 980 300 0 0 {name=Q1 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 1090 200 0 0 {name=R2 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 1090 300 0 0 {name=R3 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1220 0 0 0 {name=M13 body=vdd! model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 1220 100 0 0 {name=M14 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 1250 200 0 0 {name=R6 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 1250 300 0 0 {name=R5 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pnp.sym} 1380 300 0 1 {name=Q2 model=pnp format="@name @@c @@b @@e @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1460 0 0 0 {name=M12 body=vdd! model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 1460 100 0 0 {name=M11 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 1490 200 0 0 {name=R7 model=res format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1600 0 0 0 {name=M24 body=vdd! model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 1600 100 0 0 {name=M25 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1680 200 0 1 {name=M5 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1740 0 0 0 {name=M27 body=vdd! model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 1740 100 0 0 {name=M28 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1740 200 0 0 {name=M3 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1880 0 0 0 {name=M26 body=vdd! model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1880 200 0 0 {name=M2 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 2020 200 0 0 {name=M4 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 100 0 0 0 {name=n2s_r2 lab=vdd!}
C {n2s_vdd.sym} 240 0 0 0 {name=n2s_r3 lab=vdd!}
C {n2s_vdd.sym} 450 0 0 0 {name=n2s_r4 lab=vdd!}
C {n2s_vdd.sym} 760 0 0 0 {name=n2s_r5 lab=vdd!}
C {n2s_vdd.sym} 1020 0 0 0 {name=n2s_r6 lab=vdd!}
C {n2s_vdd.sym} 1260 0 0 0 {name=n2s_r7 lab=vdd!}
C {n2s_vdd.sym} 1500 0 0 0 {name=n2s_r8 lab=vdd!}
C {n2s_vdd.sym} 1640 0 0 0 {name=n2s_r9 lab=vdd!}
C {n2s_vdd.sym} 1780 0 0 0 {name=n2s_r10 lab=vdd!}
C {n2s_vdd.sym} 1920 0 0 0 {name=n2s_r11 lab=vdd!}
C {n2s_gnd.sym} 100 260 0 0 {name=n2s_r12 lab=0}
C {n2s_gnd.sym} 240 260 0 0 {name=n2s_r13 lab=0}
C {n2s_gnd.sym} 380 260 0 0 {name=n2s_r14 lab=0}
C {n2s_gnd.sym} 520 260 0 0 {name=n2s_r15 lab=0}
C {n2s_gnd.sym} 760 260 0 0 {name=n2s_r16 lab=0}
C {n2s_gnd.sym} 880 260 0 0 {name=n2s_r17 lab=0}
C {n2s_gnd.sym} 1020 360 0 0 {name=n2s_r18 lab=0}
C {n2s_gnd.sym} 960 330 0 0 {name=n2s_r19 lab=0}
C {n2s_gnd.sym} 1100 360 0 0 {name=n2s_r20 lab=0}
C {n2s_gnd.sym} 1260 360 0 0 {name=n2s_r21 lab=0}
C {n2s_gnd.sym} 1340 360 0 0 {name=n2s_r22 lab=0}
C {n2s_gnd.sym} 1400 330 0 0 {name=n2s_r23 lab=0}
C {n2s_gnd.sym} 1500 260 0 0 {name=n2s_r24 lab=0}
C {n2s_gnd.sym} 1640 260 0 0 {name=n2s_r25 lab=0}
C {n2s_gnd.sym} 1780 260 0 0 {name=n2s_r26 lab=0}
C {n2s_gnd.sym} 1920 260 0 0 {name=n2s_r27 lab=0}
C {n2s_gnd.sym} 2060 260 0 0 {name=n2s_r28 lab=0}
C {n2s_gnd.sym} 1720 30 0 0 {name=n2s_r29 lab=0}
C {n2s_gnd.sym} 1720 130 0 0 {name=n2s_r30 lab=0}
C {n2s_lab.sym} 0 30 0 0 {name=n2s_n31 lab=net6}
C {n2s_lab.sym} 350 30 0 0 {name=n2s_n32 lab=net6}
C {n2s_lab.sym} 660 30 0 0 {name=n2s_n33 lab=net6}
C {n2s_lab.sym} 140 30 0 0 {name=n2s_n34 lab=net1}
C {n2s_lab.sym} 920 30 0 0 {name=n2s_n35 lab=net1}
C {n2s_lab.sym} 1160 30 0 0 {name=n2s_n36 lab=net1}
C {n2s_lab.sym} 1400 30 0 0 {name=n2s_n37 lab=net1}
C {n2s_lab.sym} 1550 30 0 0 {name=n2s_n38 lab=net1}
C {n2s_lab.sym} 820 100 0 0 {name=n2s_n39 lab=net1}
C {n2s_lab.sym} 140 130 0 0 {name=n2s_n40 lab=net9}
C {n2s_lab.sym} 920 130 0 0 {name=n2s_n41 lab=net9}
C {n2s_lab.sym} 1160 130 0 0 {name=n2s_n42 lab=net9}
C {n2s_lab.sym} 1400 130 0 0 {name=n2s_n43 lab=net9}
C {n2s_lab.sym} 1550 130 0 0 {name=n2s_n44 lab=net9}
C {n2s_lab.sym} 2100 180 0 0 {name=n2s_n45 lab=net9}
C {n2s_lab.sym} 280 130 0 0 {name=n2s_n46 lab=net19}
C {n2s_lab.sym} 1280 280 0 0 {name=n2s_n47 lab=net19}
C {n2s_lab.sym} 600 100 0 0 {name=n2s_n48 lab=net21}
C {n2s_lab.sym} 1140 280 0 0 {name=n2s_n49 lab=net21}
C {n2s_lab.sym} 790 230 0 0 {name=n2s_n50 lab=net10}
C {n2s_lab.sym} 1850 150 0 0 {name=n2s_n51 lab=net10}
C {n2s_lab.sym} 1960 230 0 0 {name=n2s_n52 lab=net8}
C {n2s_lab.sym} 1600 190 0 0 {name=n2s_n53 lab=net8}
