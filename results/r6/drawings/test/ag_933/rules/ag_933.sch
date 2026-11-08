v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 200 210 210 210 {}
N 120 190 120 220 {}
N 120 190 210 190 {}
N 210 190 210 210 {}
N 160 250 210 250 {}
N 210 250 240 250 {}
N 210 210 210 250 {}
N 210 40 210 70 {}
N 120 40 210 40 {}
N 120 40 120 80 {}
N 210 70 210 110 {}
N 200 70 210 70 {}
N 210 110 240 110 {}
N 160 110 210 110 {}
N 280 140 280 220 {}
N 300 80 320 80 {}
N 300 70 300 80 {}
N 280 70 300 70 {}
N 280 70 280 80 {}
N 280 280 280 290 {}
N 120 280 120 290 {}
N 120 140 120 150 {}
C {n2s_gnd_named_pin.sym} 120 150 0 0 {name=p1 lab=VSS sim_pinnumber=1}
C {n2s_iopin.sym} 320 80 0 1 {name=p4 lab=IOUT1 sim_pinnumber=2}
C {n2s_iopin.sym} 200 70 0 0 {name=p5 lab=IREF1 sim_pinnumber=3}
C {n2s_iopin.sym} 200 210 0 0 {name=p6 lab=IREF2 sim_pinnumber=4}
C {n2s_nmos3.sym} 160 80 0 1 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 80 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 220 0 1 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 220 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 120 290 0 0 {name=r2 lab=VSS}
C {n2s_gnd_named.sym} 280 290 0 0 {name=r3 lab=VSS}
C {n2s_note_net.sym} 285 176 0 0 {name=t7 txt=net13}
