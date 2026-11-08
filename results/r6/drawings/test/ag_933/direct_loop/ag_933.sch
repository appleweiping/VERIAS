v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 370 130 370 150 {}
N 340 130 370 130 {}
N 370 270 370 290 {}
N 340 270 370 270 {}
N 130 270 130 290 {}
N 130 270 160 270 {}
N 130 130 130 150 {}
N 130 130 160 130 {}
N 340 60 430 60 {}
N 340 60 340 100 {}
N 340 160 340 240 {}
N 60 220 160 220 {}
N 220 270 300 270 {}
N 200 270 220 270 {}
N 220 220 220 270 {}
N 160 220 220 220 {}
N 160 220 160 240 {}
N 60 80 160 80 {}
N 220 130 300 130 {}
N 200 130 220 130 {}
N 220 80 220 130 {}
N 160 80 220 80 {}
N 160 80 160 100 {}
C {n2s_gnd_named_pin.sym} 160 160 0 0 {name=n2s_p4 lab=VSS sim_pinnumber=1}
C {n2s_iopin.sym} 430 60 0 1 {name=n2s_p3 lab=IOUT1 sim_pinnumber=2}
C {n2s_iopin.sym} 60 80 0 0 {name=n2s_p1 lab=IREF1 sim_pinnumber=3}
C {n2s_iopin.sym} 60 220 0 0 {name=n2s_p2 lab=IREF2 sim_pinnumber=4}
C {n2s_nmos4.sym} 300 100 0 0 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 300 240 0 0 {name=M2 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 200 100 0 1 {name=M0 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 200 240 0 1 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 130 150 0 0 {name=n2s_r5 lab=VSS}
C {n2s_gnd_named.sym} 160 300 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 130 290 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 340 300 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 370 290 0 0 {name=n2s_r9 lab=VSS}
C {n2s_gnd_named.sym} 370 150 0 0 {name=n2s_r10 lab=VSS}
C {n2s_lab.sym} 30 340 0 0 {name=n2s_n11 lab=VSS}
C {n2s_gnd_named.sym} 30 340 0 0 {name=n2s_r12 lab=VSS}
C {n2s_lab.sym} 340 230 0 0 {name=n2s_n13 lab=net13}
