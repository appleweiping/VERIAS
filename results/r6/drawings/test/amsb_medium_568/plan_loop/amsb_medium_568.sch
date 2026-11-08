v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 390 110 400 110 {}
N 390 10 390 110 {}
N -10 10 390 10 {}
N -10 10 -10 120 {}
N -10 120 40 120 {}
N 40 530 400 530 {}
N 40 120 40 530 {}
N 40 110 50 110 {}
N 50 110 50 120 {}
N 40 120 50 120 {}
N 440 140 440 150 {}
N 440 150 480 150 {}
N 480 110 480 150 {}
N 480 110 720 110 {}
N 120 140 120 160 {}
N 120 160 440 160 {}
N 440 150 440 160 {}
N 440 160 440 220 {}
N 70 110 80 110 {}
N 60 110 70 110 {}
N 60 110 60 390 {}
N 60 390 400 390 {}
N 70 90 70 110 {}
N 40 90 70 90 {}
N 760 150 800 150 {}
N 800 110 800 150 {}
N 800 110 1040 110 {}
N 760 150 760 220 {}
N 760 140 760 150 {}
N 760 290 760 360 {}
N 760 280 760 290 {}
N 760 290 800 290 {}
N 800 250 800 290 {}
N 800 250 1040 250 {}
N 480 390 720 390 {}
N 480 350 480 390 {}
N 440 350 480 350 {}
N 440 280 440 350 {}
N 440 350 440 360 {}
N 1080 140 1080 210 {}
N 1080 210 1080 220 {}
N 1080 210 1100 210 {}
N 1100 210 1100 220 {}
N 1100 220 1150 220 {}
N 440 420 440 500 {}
N 360 250 400 250 {}
N 440 560 440 570 {}
N 760 420 760 430 {}
N 1080 280 1080 290 {}
N 1080 70 1080 80 {}
N 760 70 760 80 {}
N 440 70 440 80 {}
N 120 70 120 80 {}
N 710 250 720 250 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 1080 290 0 0 {name=p5 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 360 250 0 0 {name=p11 lab=CK sim_pinnumber=3}
C {n2s_ipin.sym} 40 110 0 0 {name=p8 lab=A sim_pinnumber=4}
C {n2s_ipin.sym} 40 90 0 0 {name=p9 lab=B sim_pinnumber=5}
C {n2s_opin.sym} 1150 220 0 1 {name=p10 lab=Q sim_pinnumber=6}
C {n2s_pmos3.sym} 80 80 0 0 {name=M1 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 400 80 0 0 {name=M10 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 720 80 0 0 {name=M4 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 1040 80 0 0 {name=M7 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 220 0 0 {name=M2 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 720 220 0 0 {name=M5 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1040 220 0 0 {name=M8 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 360 0 0 {name=M3 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 720 360 0 0 {name=M6 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 500 0 0 {name=M9 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 440 70 0 0 {name=r2 lab=VDD}
C {n2s_vdd.sym} 760 70 0 0 {name=r3 lab=VDD}
C {n2s_vdd.sym} 1080 70 0 0 {name=r4 lab=VDD}
C {n2s_gnd_named.sym} 760 430 0 0 {name=r6 lab=VSS}
C {n2s_gnd_named.sym} 440 570 0 0 {name=r7 lab=VSS}
C {n2s_lab.sym} 710 250 0 0 {name=n12 lab=CK}
C {n2s_lab.sym} 440 150 0 0 {name=n13 lab=net32}
C {n2s_lab.sym} 440 350 0 0 {name=n14 lab=net20}
C {n2s_lab.sym} 760 290 0 0 {name=n15 lab=net29}
C {n2s_lab.sym} 760 150 0 0 {name=n16 lab=net30}
C {n2s_note_net.sym} 445 456 0 0 {name=t17 txt=net35}
