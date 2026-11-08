v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 560 160 600 160 {}
N 600 140 600 160 {}
N 600 160 600 500 {}
N 280 140 280 150 {}
N 320 110 400 110 {}
N 320 110 320 150 {}
N 280 150 320 150 {}
N 280 150 280 160 {}
N 120 140 120 160 {}
N 120 160 280 160 {}
N 280 160 280 220 {}
N 480 530 560 530 {}
N 480 490 480 530 {}
N 440 490 480 490 {}
N 440 490 440 500 {}
N 440 280 440 490 {}
N 320 530 400 530 {}
N 320 350 320 530 {}
N 280 350 320 350 {}
N 280 280 280 350 {}
N 280 350 280 360 {}
N 440 140 440 150 {}
N 480 110 560 110 {}
N 480 110 480 150 {}
N 440 150 480 150 {}
N 440 150 440 220 {}
N 280 420 280 500 {}
N 200 250 240 250 {}
N 40 110 80 110 {}
N 200 110 240 110 {}
N 600 560 600 570 {}
N 440 560 440 570 {}
N 280 560 280 570 {}
N 600 70 600 80 {}
N 440 70 440 80 {}
N 280 70 280 80 {}
N 120 70 120 80 {}
N 390 250 400 250 {}
N 230 390 240 390 {}
N 230 530 240 530 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 280 570 0 0 {name=p5 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 200 250 0 0 {name=p13 lab=CK sim_pinnumber=3}
C {n2s_iopin.sym} 200 110 0 0 {name=p9 lab=A sim_pinnumber=4}
C {n2s_iopin.sym} 40 110 0 0 {name=p11 lab=B sim_pinnumber=5}
C {n2s_iopin.sym} 560 160 0 0 {name=p8 lab=Q sim_pinnumber=6}
C {n2s_pmos3.sym} 80 80 0 0 {name=M1 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 240 80 0 0 {name=M10 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 400 80 0 0 {name=M4 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 560 80 0 0 {name=M7 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 220 0 0 {name=M2 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 400 220 0 0 {name=M5 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 360 0 0 {name=M3 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 500 0 0 {name=M9 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 500 0 0 {name=M6 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 500 0 0 {name=M8 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 280 70 0 0 {name=r2 lab=VDD}
C {n2s_vdd.sym} 440 70 0 0 {name=r3 lab=VDD}
C {n2s_vdd.sym} 600 70 0 0 {name=r4 lab=VDD}
C {n2s_gnd_named.sym} 440 570 0 0 {name=r6 lab=VSS}
C {n2s_gnd_named.sym} 600 570 0 0 {name=r7 lab=VSS}
C {n2s_lab.sym} 230 530 0 0 {name=n10 lab=A}
C {n2s_lab.sym} 230 390 0 0 {name=n12 lab=B}
C {n2s_lab.sym} 390 250 0 0 {name=n14 lab=CK}
C {n2s_lab.sym} 280 150 0 0 {name=n15 lab=net32}
C {n2s_lab.sym} 280 350 0 0 {name=n16 lab=net20}
C {n2s_lab.sym} 440 490 0 0 {name=n17 lab=net29}
C {n2s_lab.sym} 440 150 0 0 {name=n18 lab=net30}
C {n2s_note_net.sym} 247 456 0 0 {name=t19 txt=net35}
