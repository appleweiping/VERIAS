v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 710 250 720 250 {}
N 710 110 710 250 {}
N 400 10 400 150 {}
N 400 10 700 10 {}
N 700 10 700 110 {}
N 700 110 710 110 {}
N 400 150 440 150 {}
N 440 140 440 150 {}
N 440 150 440 220 {}
N 710 110 720 110 {}
N 280 150 400 150 {}
N 280 140 280 150 {}
N 760 150 920 150 {}
N 920 140 920 150 {}
N 760 150 760 170 {}
N 760 170 760 220 {}
N 690 170 760 170 {}
N 690 110 690 170 {}
N 510 110 690 110 {}
N 480 250 510 250 {}
N 510 110 510 250 {}
N 760 140 760 150 {}
N 480 110 510 110 {}
N 40 530 560 530 {}
N 790 300 1040 300 {}
N 790 290 790 300 {}
N 760 250 790 250 {}
N 790 250 790 290 {}
N 760 290 790 290 {}
N 760 290 760 360 {}
N 760 280 760 290 {}
N 1040 300 1080 300 {}
N 1080 280 1080 300 {}
N 1040 250 1040 300 {}
N 1040 250 1080 250 {}
N 720 480 760 480 {}
N 760 420 760 480 {}
N 720 390 720 480 {}
N 720 390 760 390 {}
N 600 480 720 480 {}
N 600 480 600 490 {}
N 480 490 600 490 {}
N 480 390 480 490 {}
N 440 390 480 390 {}
N 600 490 600 500 {}
N 440 490 480 490 {}
N 440 420 440 490 {}
N 120 280 120 290 {}
N 120 290 410 290 {}
N 410 250 410 290 {}
N 410 250 440 250 {}
N 440 280 440 290 {}
N 410 290 440 290 {}
N 440 290 440 360 {}
N 40 390 400 390 {}
N 800 390 1160 390 {}
N 70 250 80 250 {}
N 230 110 240 110 {}
N 1120 250 1130 250 {}
N 960 110 970 110 {}
N 1080 210 1080 220 {}
N 120 210 120 220 {}
N 920 70 920 80 {}
N 760 70 760 80 {}
N 440 70 440 80 {}
N 280 70 280 80 {}
N 600 560 600 570 {}
C {n2s_vdd_pin.sym} 280 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_ipin.sym} 1160 390 0 1 {name=p8 lab=V1P sim_pinnumber=2}
C {n2s_ipin.sym} 40 530 0 0 {name=p10 lab=latch sim_pinnumber=3}
C {n2s_ipin.sym} 40 390 0 0 {name=p9 lab=VIN sim_pinnumber=4}
C {n2s_pmos3.sym} 240 80 0 0 {name=M2 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 480 80 0 1 {name=M5 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 720 80 0 0 {name=M6 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 960 80 0 1 {name=M3 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 80 220 0 0 {name=M1 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 480 220 0 1 {name=M11 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 720 220 0 0 {name=M10 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 1120 220 0 1 {name=M4 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 400 360 0 0 {name=M9 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 800 360 0 1 {name=M7 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 500 0 0 {name=M8 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 440 70 0 0 {name=r2 lab=VDD}
C {n2s_vdd.sym} 760 70 0 0 {name=r3 lab=VDD}
C {n2s_vdd.sym} 920 70 0 0 {name=r4 lab=VDD}
C {n2s_vdd.sym} 120 210 0 0 {name=r5 lab=VDD}
C {n2s_vdd.sym} 1080 210 0 0 {name=r6 lab=VDD}
C {n2s_gnd.sym} 600 570 0 0 {name=r7 lab=0}
C {n2s_lab.sym} 970 110 0 0 {name=n11 lab=net1}
C {n2s_lab.sym} 1130 250 0 0 {name=n12 lab=net1}
C {n2s_lab.sym} 230 110 0 0 {name=n13 lab=net2}
C {n2s_lab.sym} 70 250 0 0 {name=n14 lab=net2}
C {n2s_lab.sym} 510 110 0 0 {name=n15 lab=net3}
C {n2s_lab.sym} 400 150 0 0 {name=n16 lab=net4}
C {n2s_lab.sym} 480 490 0 0 {name=n17 lab=net7}
C {n2s_lab.sym} 760 290 0 0 {name=n18 lab=net8}
C {n2s_lab.sym} 410 290 0 0 {name=n19 lab=net6}
