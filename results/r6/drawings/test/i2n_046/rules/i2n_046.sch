v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 110 140 110 150 {}
N 80 150 110 150 {}
N 80 10 80 150 {}
N 80 10 400 10 {}
N 430 170 430 220 {}
N 400 170 430 170 {}
N 400 10 400 170 {}
N 400 10 480 10 {}
N 470 110 480 110 {}
N 480 10 480 110 {}
N 790 250 950 250 {}
N 950 10 950 250 {}
N 630 10 950 10 {}
N 590 140 590 150 {}
N 590 150 630 150 {}
N 630 10 630 150 {}
N 480 10 630 10 {}
N 430 150 490 150 {}
N 430 140 430 150 {}
N 750 200 750 220 {}
N 910 140 910 200 {}
N 750 200 910 200 {}
N 490 150 540 150 {}
N 540 110 540 150 {}
N 540 110 550 110 {}
N 470 250 490 250 {}
N 490 200 490 250 {}
N 490 150 490 200 {}
N 490 200 750 200 {}
N 590 490 590 500 {}
N 590 480 590 490 {}
N 470 480 590 480 {}
N 430 420 430 480 {}
N 430 480 470 480 {}
N 470 390 470 480 {}
N 430 390 470 390 {}
N 590 490 710 490 {}
N 710 390 710 490 {}
N 710 390 750 390 {}
N 710 490 750 490 {}
N 750 420 750 490 {}
N 430 280 430 290 {}
N 430 290 430 360 {}
N 400 250 430 250 {}
N 400 290 430 290 {}
N 400 250 400 290 {}
N 270 250 400 250 {}
N 270 140 270 250 {}
N 730 250 750 250 {}
N 730 190 730 250 {}
N 720 110 750 110 {}
N 720 110 720 190 {}
N 720 190 730 190 {}
N 750 140 750 190 {}
N 730 190 750 190 {}
N 720 250 730 250 {}
N 720 250 720 290 {}
N 720 290 750 290 {}
N 750 280 750 290 {}
N 750 290 750 360 {}
N 150 110 230 110 {}
N 790 110 870 110 {}
N 630 530 670 530 {}
N 350 390 390 390 {}
N 790 390 830 390 {}
N 110 70 110 80 {}
N 270 70 270 80 {}
N 430 70 430 80 {}
N 590 70 590 80 {}
N 750 70 750 80 {}
N 910 70 910 80 {}
N 590 560 590 570 {}
C {n2s_vdd_pin.sym} 910 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_iopin.sym} 830 390 0 1 {name=p8 lab=V1P sim_pinnumber=2}
C {n2s_iopin.sym} 670 530 0 1 {name=p10 lab=latch sim_pinnumber=3}
C {n2s_iopin.sym} 350 390 0 0 {name=p9 lab=VIN sim_pinnumber=4}
C {n2s_pmos3.sym} 870 80 0 0 {name=M3 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 790 80 0 1 {name=M4 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 550 80 0 0 {name=M5 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 470 80 0 1 {name=M6 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 230 80 0 0 {name=M1 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 150 80 0 1 {name=M2 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 790 220 0 1 {name=M10 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 470 220 0 1 {name=M11 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 790 360 0 1 {name=M7 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 390 360 0 0 {name=M9 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 630 500 0 1 {name=M8 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 750 70 0 0 {name=r2 lab=VDD}
C {n2s_vdd.sym} 590 70 0 0 {name=r3 lab=VDD}
C {n2s_vdd.sym} 430 70 0 0 {name=r4 lab=VDD}
C {n2s_vdd.sym} 270 70 0 0 {name=r5 lab=VDD}
C {n2s_vdd.sym} 110 70 0 0 {name=r6 lab=VDD}
C {n2s_gnd.sym} 590 570 0 0 {name=r7 lab=0}
C {n2s_lab.sym} 490 150 0 0 {name=n11 lab=net3}
C {n2s_lab.sym} 400 10 0 0 {name=n12 lab=net4}
C {n2s_lab.sym} 470 480 0 0 {name=n13 lab=net7}
C {n2s_lab.sym} 730 250 0 0 {name=n14 lab=net8}
C {n2s_lab.sym} 400 250 0 0 {name=n15 lab=net6}
C {n2s_note_net.sym} 819 97 0 0 {name=t16 txt=net1}
C {n2s_note_net.sym} 179 97 0 0 {name=t17 txt=net2}
