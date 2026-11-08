v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 300 80 510 80 {}
N 300 70 300 80 {}
N 280 70 300 70 {}
N 280 70 280 80 {}
N 320 250 390 250 {}
N 390 200 390 250 {}
N 390 200 440 200 {}
N 440 200 440 210 {}
N 450 220 510 220 {}
N 450 210 450 220 {}
N 440 210 450 210 {}
N 390 250 400 250 {}
N 440 210 440 220 {}
N 160 110 170 110 {}
N 170 110 240 110 {}
N 50 80 110 80 {}
N 110 70 110 80 {}
N 110 70 120 70 {}
N 120 70 120 80 {}
N 170 60 170 110 {}
N 120 60 170 60 {}
N 120 60 120 70 {}
N 280 140 280 220 {}
N 440 280 440 290 {}
N 280 280 280 290 {}
N 120 140 120 150 {}
C {n2s_gnd_named_pin.sym} 120 150 0 0 {name=p1 lab=VSS sim_pinnumber=1}
C {n2s_opin.sym} 510 80 0 1 {name=p4 lab=IOUT1 sim_pinnumber=2}
C {n2s_ipin.sym} 50 80 0 0 {name=p5 lab=IREF1 sim_pinnumber=3}
C {n2s_ipin.sym} 510 220 0 1 {name=p6 lab=IREF2 sim_pinnumber=4}
C {n2s_nmos3.sym} 160 80 0 1 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 80 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 220 0 1 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 220 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 280 290 0 0 {name=r2 lab=VSS}
C {n2s_gnd_named.sym} 440 290 0 0 {name=r3 lab=VSS}
C {n2s_note_net.sym} 285 176 0 0 {name=t7 txt=net13}
