v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 520 250 580 250 {}
N 520 250 520 340 {}
N 520 160 520 250 {}
N 440 370 480 370 {}
N 440 310 440 370 {}
N 400 310 440 310 {}
N 440 130 480 130 {}
N 440 130 440 190 {}
N 400 190 440 190 {}
N 400 310 400 340 {}
N 400 280 400 310 {}
N 400 190 400 220 {}
N 400 160 400 190 {}
N 260 400 260 460 {}
N 320 370 360 370 {}
N 320 310 320 370 {}
N 260 310 320 310 {}
N 260 310 260 340 {}
N 260 280 260 310 {}
N 320 130 360 130 {}
N 320 130 320 180 {}
N 260 180 320 180 {}
N 260 180 260 220 {}
N 260 160 260 180 {}
N 140 180 260 180 {}
N 140 160 140 180 {}
N 400 250 430 250 {}
N 340 250 360 250 {}
N 190 490 220 490 {}
N 190 130 220 130 {}
N 40 370 220 370 {}
N 40 250 220 250 {}
N 40 130 100 130 {}
C {n2s_vdd_pin.sym} 140 100 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 260 520 0 0 {name=n2s_p6 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 40 250 0 0 {name=n2s_p10 lab=CK sim_pinnumber=3}
C {n2s_iopin.sym} 40 130 0 0 {name=n2s_p9 lab=A sim_pinnumber=4}
C {n2s_iopin.sym} 40 370 0 0 {name=n2s_p11 lab=B sim_pinnumber=5}
C {n2s_iopin.sym} 580 250 0 1 {name=n2s_p12 lab=Q sim_pinnumber=6}
C {n2s_pmos3.sym} 100 100 0 0 {name=M10 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 220 100 0 0 {name=M1 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 220 220 0 0 {name=M2 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 220 340 0 0 {name=M3 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 220 460 0 0 {name=M9 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 360 100 0 0 {name=M4 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 360 220 0 0 {name=M5 model=pmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 360 340 0 0 {name=M6 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 480 100 0 0 {name=M7 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 480 340 0 0 {name=M8 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 260 100 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 400 100 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 520 100 0 0 {name=n2s_r4 lab=VDD}
C {n2s_vdd.sym} 430 250 0 0 {name=n2s_r5 lab=VDD}
C {n2s_gnd_named.sym} 400 400 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 520 400 0 0 {name=n2s_r8 lab=VSS}
C {n2s_lab.sym} 190 130 0 0 {name=n2s_n13 lab=B}
C {n2s_lab.sym} 190 490 0 0 {name=n2s_n14 lab=A}
C {n2s_lab.sym} 340 250 0 0 {name=n2s_n15 lab=CK}
