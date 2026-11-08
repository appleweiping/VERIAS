v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 70 140 90 140 {}
N 90 140 90 150 {}
N 90 150 120 150 {}
N 120 140 120 150 {}
N 120 150 280 150 {}
N 280 140 280 150 {}
N 280 150 330 150 {}
N 330 150 440 150 {}
N 440 150 440 220 {}
N 330 110 330 150 {}
N 320 110 330 110 {}
N 280 490 330 490 {}
N 280 490 280 500 {}
N 330 490 330 530 {}
N 320 530 330 530 {}
N 330 490 440 490 {}
N 440 420 440 490 {}
N 120 490 120 500 {}
N 70 500 90 500 {}
N 90 490 90 500 {}
N 90 490 120 490 {}
N 120 490 280 490 {}
N 600 490 640 490 {}
N 640 490 640 530 {}
N 640 530 720 530 {}
N 600 490 600 500 {}
N 600 350 600 490 {}
N 440 350 600 350 {}
N 440 350 440 360 {}
N 600 150 600 290 {}
N 440 290 600 290 {}
N 440 280 440 290 {}
N 600 140 600 150 {}
N 600 150 640 150 {}
N 640 110 640 150 {}
N 640 110 720 110 {}
N 760 140 760 500 {}
N 520 530 560 530 {}
N 360 390 400 390 {}
N 520 110 560 110 {}
N 360 250 400 250 {}
N 760 560 760 570 {}
N 600 560 600 570 {}
N 280 560 280 570 {}
N 120 560 120 570 {}
N 760 70 760 80 {}
N 600 70 600 80 {}
N 280 70 280 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 570 0 0 {name=p5 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 70 500 0 0 {name=p9 lab=IB1 sim_pinnumber=3}
C {n2s_iopin.sym} 70 140 0 0 {name=p10 lab=IB2 sim_pinnumber=4}
C {n2s_ipin.sym} 360 250 0 0 {name=p11 lab=VCONT1 sim_pinnumber=5}
C {n2s_ipin.sym} 520 110 0 0 {name=p12 lab=VCONT2 sim_pinnumber=6}
C {n2s_ipin.sym} 360 390 0 0 {name=p13 lab=VCONT3 sim_pinnumber=7}
C {n2s_ipin.sym} 520 530 0 0 {name=p14 lab=VCONT4 sim_pinnumber=8}
C {n2s_cap_v.sym} 110 80 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 320 80 0 1 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 560 80 0 0 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 720 80 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 400 220 0 0 {name=M3 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 360 0 0 {name=M6 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 110 500 0 0 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 500 0 1 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 500 0 0 {name=M7 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 720 500 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 280 70 0 0 {name=r2 lab=VDD}
C {n2s_vdd.sym} 600 70 0 0 {name=r3 lab=VDD}
C {n2s_vdd.sym} 760 70 0 0 {name=r4 lab=VDD}
C {n2s_gnd_named.sym} 280 570 0 0 {name=r6 lab=VSS}
C {n2s_gnd_named.sym} 600 570 0 0 {name=r7 lab=VSS}
C {n2s_gnd_named.sym} 760 570 0 0 {name=r8 lab=VSS}
C {n2s_lab.sym} 600 150 0 0 {name=n15 lab=net10}
C {n2s_lab.sym} 600 490 0 0 {name=n16 lab=net12}
C {n2s_note_net.sym} 765 316 0 0 {name=t17 txt=net20}
