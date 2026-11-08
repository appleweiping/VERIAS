v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 610 160 610 220 {}
N 650 110 650 150 {}
N 650 110 730 110 {}
N 550 160 610 160 {}
N 550 130 550 160 {}
N 340 130 550 130 {}
N 340 110 340 130 {}
N 330 110 340 110 {}
N 610 150 650 150 {}
N 610 140 610 150 {}
N 610 150 610 160 {}
N 650 150 650 160 {}
N 650 160 750 160 {}
N 770 140 770 160 {}
N 750 160 770 160 {}
N 750 160 750 530 {}
N 650 530 750 530 {}
N 290 140 290 150 {}
N 170 530 410 530 {}
N 170 160 170 530 {}
N 250 150 290 150 {}
N 170 160 250 160 {}
N 250 150 250 160 {}
N 290 150 290 220 {}
N 130 160 170 160 {}
N 130 140 130 160 {}
N 250 110 250 150 {}
N 170 110 250 110 {}
N 360 110 570 110 {}
N 360 10 360 110 {}
N 260 10 360 10 {}
N 260 10 260 110 {}
N 250 110 260 110 {}
N 130 620 130 640 {}
N 130 560 130 620 {}
N 170 670 180 670 {}
N 180 620 180 670 {}
N 380 390 410 390 {}
N 380 390 380 610 {}
N 180 610 380 610 {}
N 180 610 180 620 {}
N 130 620 180 620 {}
N 570 250 570 350 {}
N 570 250 610 250 {}
N 570 350 610 350 {}
N 610 280 610 350 {}
N 450 350 570 350 {}
N 450 350 450 360 {}
N 450 330 450 350 {}
N 330 330 450 330 {}
N 290 250 330 250 {}
N 330 250 330 330 {}
N 290 280 290 330 {}
N 290 330 330 330 {}
N 500 670 570 670 {}
N 490 670 500 670 {}
N 450 620 450 640 {}
N 450 560 450 620 {}
N 500 620 500 670 {}
N 450 620 500 620 {}
N 610 560 610 570 {}
N 610 570 610 640 {}
N 590 570 610 570 {}
N 590 560 590 570 {}
N 570 560 590 560 {}
N 650 250 690 250 {}
N 210 250 250 250 {}
N 130 700 130 710 {}
N 450 700 450 710 {}
N 610 700 610 710 {}
N 450 420 450 430 {}
N 450 490 450 500 {}
N 130 490 130 500 {}
N 610 490 610 500 {}
N 130 70 130 80 {}
N 290 70 290 80 {}
N 610 70 610 80 {}
N 770 70 770 80 {}
C {n2s_gnd_named_pin.sym} 450 430 0 0 {name=p5 lab=VSS sim_pinnumber=1}
C {n2s_iopin.sym} 570 560 0 0 {name=p14 lab=Vout sim_pinnumber=2}
C {n2s_iopin.sym} 690 250 0 1 {name=p13 lab=Vi2 sim_pinnumber=3}
C {n2s_iopin.sym} 210 250 0 0 {name=p12 lab=Vi1 sim_pinnumber=4}
C {n2s_vdd_pin.sym} 770 70 0 0 {name=p1 lab=VDD sim_pinnumber=5}
C {n2s_pmos3.sym} 730 80 0 0 {name=M12 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 570 80 0 0 {name=M10 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 330 80 0 1 {name=M9 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 170 80 0 1 {name=M8 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 650 220 0 1 {name=M5 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 250 220 0 0 {name=M6 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 410 360 0 0 {name=M3 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 650 500 0 1 {name=M11 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 410 500 0 0 {name=M7 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_isrc.sym} 150 500 0 1 {name=I1 value="DC 0" format="@name @@p @@n @value" n2s_t1=0 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 570 640 0 0 {name=M2 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 490 640 0 1 {name=M4 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 170 640 0 1 {name=M1 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 610 70 0 0 {name=r2 lab=VDD}
C {n2s_vdd.sym} 290 70 0 0 {name=r3 lab=VDD}
C {n2s_vdd.sym} 130 70 0 0 {name=r4 lab=VDD}
C {n2s_vdd.sym} 610 490 0 0 {name=r6 lab=VDD}
C {n2s_lab.sym} 450 490 0 0 {name=n7 lab=VDD}
C {n2s_vdd.sym} 130 490 0 0 {name=r8 lab=VDD}
C {n2s_gnd_named.sym} 610 710 0 0 {name=r9 lab=VSS}
C {n2s_gnd_named.sym} 450 710 0 0 {name=r10 lab=VSS}
C {n2s_gnd_named.sym} 130 710 0 0 {name=r11 lab=VSS}
C {n2s_lab.sym} 170 160 0 0 {name=n15 lab=net1}
C {n2s_lab.sym} 610 150 0 0 {name=n16 lab=net3}
C {n2s_lab.sym} 330 330 0 0 {name=n17 lab=net2}
C {n2s_lab.sym} 450 620 0 0 {name=n18 lab=net4}
C {n2s_lab.sym} 130 620 0 0 {name=n19 lab=net5}
