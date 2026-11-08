v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 70 110 80 110 {}
N 40 110 70 110 {}
N 70 70 70 110 {}
N 70 70 120 70 {}
N 120 70 120 80 {}
N 320 110 380 110 {}
N 380 30 380 110 {}
N 120 30 380 30 {}
N 120 30 120 70 {}
N 170 250 240 250 {}
N 160 250 170 250 {}
N 170 200 170 250 {}
N 120 200 170 200 {}
N 120 140 120 200 {}
N 120 200 120 220 {}
N 280 140 280 220 {}
N 280 60 320 60 {}
N 280 60 280 80 {}
N 280 280 280 290 {}
N 120 280 120 290 {}
C {n2s_gnd_named_pin.sym} 120 290 0 0 {name=p1 lab=VSS sim_pinnumber=1}
C {n2s_iopin.sym} 40 110 0 0 {name=p3 lab=IIN1 sim_pinnumber=2}
C {n2s_iopin.sym} 320 60 0 1 {name=p4 lab=IOUT1 sim_pinnumber=3}
C {n2s_nmos3.sym} 80 80 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 80 0 1 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 220 0 1 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 220 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 280 290 0 0 {name=r2 lab=VSS}
C {n2s_lab.sym} 120 200 0 0 {name=n5 lab=net6}
C {n2s_note_net.sym} 285 176 0 0 {name=t6 txt=net12}
