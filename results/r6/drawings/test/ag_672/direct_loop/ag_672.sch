v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 260 250 280 250 {}
N 260 130 280 130 {}
N 80 250 100 250 {}
N 80 130 100 130 {}
N 260 60 300 60 {}
N 260 60 260 100 {}
N 260 160 260 220 {}
N 180 250 220 250 {}
N 140 250 180 250 {}
N 180 180 180 250 {}
N 100 180 180 180 {}
N 100 180 100 220 {}
N 100 160 100 180 {}
N 60 80 100 80 {}
N 180 80 180 130 {}
N 100 80 180 80 {}
N 100 80 100 100 {}
N 180 130 220 130 {}
N 140 130 180 130 {}
C {n2s_gnd_named_pin.sym} 80 130 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=1}
C {n2s_iopin.sym} 60 80 0 0 {name=n2s_p1 lab=IIN1 sim_pinnumber=2}
C {n2s_iopin.sym} 300 60 0 1 {name=n2s_p2 lab=IOUT1 sim_pinnumber=3}
C {n2s_nmos4.sym} 140 100 0 1 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 140 220 0 1 {name=M2 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 220 100 0 0 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 220 220 0 0 {name=M0 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 80 250 0 0 {name=n2s_r4 lab=VSS}
C {n2s_gnd_named.sym} 100 280 0 0 {name=n2s_r5 lab=VSS}
C {n2s_gnd_named.sym} 280 130 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 280 250 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 260 280 0 0 {name=n2s_r8 lab=VSS}
C {n2s_lab.sym} 110 200 0 0 {name=n2s_n9 lab=net6}
C {n2s_lab.sym} 270 200 0 0 {name=n2s_n10 lab=net12}
