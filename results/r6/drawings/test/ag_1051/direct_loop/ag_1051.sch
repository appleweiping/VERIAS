v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 780 450 810 450 {}
N 810 390 810 450 {}
N 780 170 810 170 {}
N 810 170 810 390 {}
N 1020 390 1120 390 {}
N 1020 390 1020 420 {}
N 900 390 1020 390 {}
N 810 390 900 390 {}
N 900 390 900 420 {}
N 900 340 900 390 {}
N 690 370 690 600 {}
N 830 450 860 450 {}
N 830 370 830 450 {}
N 830 170 860 170 {}
N 830 170 830 370 {}
N 740 370 830 370 {}
N 690 370 740 370 {}
N 640 370 690 370 {}
N 640 370 640 420 {}
N 740 370 740 420 {}
N 740 340 740 370 {}
N 1060 450 1080 450 {}
N 1000 450 1020 450 {}
N 560 450 600 450 {}
N 640 450 660 450 {}
N 900 450 920 450 {}
N 720 450 740 450 {}
N 880 310 900 310 {}
N 740 310 760 310 {}
N 900 200 900 280 {}
N 740 200 740 280 {}
N 900 170 920 170 {}
N 720 170 740 170 {}
N 900 100 900 140 {}
N 820 100 900 100 {}
N 740 100 820 100 {}
N 740 100 740 140 {}
N 820 60 820 100 {}
N 740 30 780 30 {}
N 820 30 840 30 {}
N 380 450 400 450 {}
N 320 450 340 450 {}
N 380 380 380 420 {}
N 460 340 460 380 {}
N 380 380 460 380 {}
N 300 380 380 380 {}
N 300 340 300 380 {}
N 560 260 560 280 {}
N 680 310 700 310 {}
N 680 260 680 310 {}
N 560 260 680 260 {}
N 460 260 560 260 {}
N 340 310 370 310 {}
N 370 260 370 310 {}
N 370 260 460 260 {}
N 460 260 460 280 {}
N 460 200 460 260 {}
N 940 310 960 310 {}
N 960 310 960 560 {}
N 250 560 960 560 {}
N 250 240 250 560 {}
N 390 310 420 310 {}
N 390 240 390 310 {}
N 300 240 390 240 {}
N 200 240 200 280 {}
N 200 240 250 240 {}
N 250 240 300 240 {}
N 300 240 300 280 {}
N 300 200 300 240 {}
N 600 310 620 310 {}
N 540 310 560 310 {}
N 120 310 160 310 {}
N 200 310 220 310 {}
N 460 310 480 310 {}
N 280 310 300 310 {}
N 520 -60 520 170 {}
N 500 170 520 170 {}
N 440 170 460 170 {}
N 40 170 260 170 {}
N 300 170 320 170 {}
N 460 100 460 140 {}
N 380 100 460 100 {}
N 300 100 380 100 {}
N 300 100 300 140 {}
N 380 60 380 100 {}
N 300 30 340 30 {}
N 380 30 400 30 {}
N 40 400 60 400 {}
N 40 90 60 90 {}
N 40 30 60 30 {}
N 40 630 60 630 {}
N 40 -60 100 -60 {}
C {n2s_vdd_pin.sym} 380 0 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 280 310 0 0 {name=n2s_p13 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 40 170 0 0 {name=n2s_p34 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 520 -60 0 0 {name=n2s_p36 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 690 600 0 0 {name=n2s_p37 lab=VOUT1 sim_pinnumber=5}
C {n2s_iopin.sym} 1120 390 0 1 {name=n2s_p38 lab=VOUT2 sim_pinnumber=6}
C {n2s_iopin.sym} 40 30 0 0 {name=n2s_p32 lab=VCLK1 sim_pinnumber=7}
C {n2s_iopin.sym} 40 400 0 0 {name=n2s_p35 lab=VCLK2 sim_pinnumber=8}
C {n2s_iopin.sym} 40 90 0 0 {name=n2s_p33 lab=VCLK3 sim_pinnumber=9}
C {n2s_pmos4.sym} 340 0 0 0 {name=M0 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 260 140 0 0 {name=M1 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 500 140 0 1 {name=M2 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 340 280 0 1 {name=M4 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 420 280 0 0 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 160 280 0 0 {name=M6 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 600 280 0 1 {name=M7 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 340 420 0 0 {name=M5 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 780 0 0 0 {name=M8 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 780 140 0 1 {name=M10 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 860 140 0 0 {name=M9 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 700 280 0 0 {name=M12 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 940 280 0 1 {name=M11 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 780 420 0 1 {name=M15 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 860 420 0 0 {name=M14 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 600 420 0 0 {name=M16 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 1060 420 0 1 {name=M13 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 400 30 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 320 170 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 440 170 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 320 450 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 820 0 0 0 {name=n2s_r6 lab=VDD}
C {n2s_vdd.sym} 840 30 0 0 {name=n2s_r7 lab=VDD}
C {n2s_vdd.sym} 720 170 0 0 {name=n2s_r8 lab=VDD}
C {n2s_vdd.sym} 920 170 0 0 {name=n2s_r9 lab=VDD}
C {n2s_vdd.sym} 760 310 0 0 {name=n2s_r10 lab=VDD}
C {n2s_vdd.sym} 880 310 0 0 {name=n2s_r11 lab=VDD}
C {n2s_vdd.sym} 100 -60 0 0 {name=n2s_r12 lab=VDD}
C {n2s_gnd_named.sym} 480 310 0 0 {name=n2s_r14 lab=VSS}
C {n2s_gnd_named.sym} 200 340 0 0 {name=n2s_r15 lab=VSS}
C {n2s_gnd_named.sym} 220 310 0 0 {name=n2s_r16 lab=VSS}
C {n2s_gnd_named.sym} 560 340 0 0 {name=n2s_r17 lab=VSS}
C {n2s_gnd_named.sym} 540 310 0 0 {name=n2s_r18 lab=VSS}
C {n2s_gnd_named.sym} 400 450 0 0 {name=n2s_r19 lab=VSS}
C {n2s_gnd_named.sym} 380 480 0 0 {name=n2s_r20 lab=VSS}
C {n2s_gnd_named.sym} 720 450 0 0 {name=n2s_r21 lab=VSS}
C {n2s_gnd_named.sym} 740 480 0 0 {name=n2s_r22 lab=VSS}
C {n2s_gnd_named.sym} 920 450 0 0 {name=n2s_r23 lab=VSS}
C {n2s_gnd_named.sym} 900 480 0 0 {name=n2s_r24 lab=VSS}
C {n2s_gnd_named.sym} 660 450 0 0 {name=n2s_r25 lab=VSS}
C {n2s_gnd_named.sym} 640 480 0 0 {name=n2s_r26 lab=VSS}
C {n2s_gnd_named.sym} 1000 450 0 0 {name=n2s_r27 lab=VSS}
C {n2s_gnd_named.sym} 1020 480 0 0 {name=n2s_r28 lab=VSS}
C {n2s_gnd_named.sym} 60 630 0 0 {name=n2s_r29 lab=VSS}
C {n2s_lab.sym} 40 -60 0 0 {name=n2s_n30 lab=VDD}
C {n2s_lab.sym} 40 630 0 0 {name=n2s_n31 lab=VSS}
C {n2s_lab.sym} 300 30 0 0 {name=n2s_n39 lab=VCLK1}
C {n2s_lab.sym} 60 30 0 0 {name=n2s_n40 lab=VCLK1}
C {n2s_lab.sym} 740 30 0 0 {name=n2s_n41 lab=VCLK3}
C {n2s_lab.sym} 60 90 0 0 {name=n2s_n42 lab=VCLK3}
C {n2s_lab.sym} 120 310 0 0 {name=n2s_n43 lab=VCLK2}
C {n2s_lab.sym} 620 310 0 0 {name=n2s_n44 lab=VCLK2}
C {n2s_lab.sym} 560 450 0 0 {name=n2s_n45 lab=VCLK2}
C {n2s_lab.sym} 1080 450 0 0 {name=n2s_n46 lab=VCLK2}
C {n2s_lab.sym} 60 400 0 0 {name=n2s_n47 lab=VCLK2}
