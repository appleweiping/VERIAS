v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 160 250 170 250 {}
N 170 250 400 250 {}
N 170 200 170 250 {}
N 120 200 170 200 {}
N 120 200 120 220 {}
N 120 140 120 200 {}
N 170 110 400 110 {}
N 50 80 110 80 {}
N 110 70 110 80 {}
N 110 70 120 70 {}
N 120 70 120 80 {}
N 170 60 170 110 {}
N 120 60 170 60 {}
N 120 60 120 70 {}
N 160 110 170 110 {}
N 440 140 440 220 {}
N 460 80 510 80 {}
N 460 70 460 80 {}
N 440 70 460 70 {}
N 440 70 440 80 {}
N 440 280 440 290 {}
N 120 280 120 290 {}
C {n2s_gnd_named_pin.sym} 120 290 0 0 {name=p1 lab=VSS sim_pinnumber=1}
C {n2s_ipin.sym} 50 80 0 0 {name=p3 lab=IIN1 sim_pinnumber=2}
C {n2s_opin.sym} 510 80 0 1 {name=p4 lab=IOUT1 sim_pinnumber=3}
C {n2s_nmos3.sym} 160 80 0 1 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 80 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 220 0 1 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 220 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 440 290 0 0 {name=r2 lab=VSS}
C {n2s_lab.sym} 120 200 0 0 {name=n5 lab=net6}
C {n2s_note_net.sym} 445 176 0 0 {name=t6 txt=net12}
