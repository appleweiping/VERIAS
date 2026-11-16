v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 320 170 320 180 {}
N 320 170 390 170 {}
N 320 110 320 170 {}
N 260 110 320 110 {}
N 220 70 220 80 {}
N 220 70 390 70 {}
N 170 210 180 210 {}
N 160 210 170 210 {}
N 120 170 120 180 {}
N 50 170 120 170 {}
N 170 170 170 210 {}
N 120 170 170 170 {}
N 260 210 280 210 {}
N 260 170 260 210 {}
N 220 170 260 170 {}
N 220 140 220 170 {}
N 220 170 220 180 {}
N 320 240 320 250 {}
N 220 240 220 250 {}
N 120 240 120 250 {}
C {n2s_gnd_named_pin.sym} 120 250 0 0 {name=n2s_p1 lab=VSS sim_pinnumber=1}
C {n2s_ipin.sym} 50 170 0 0 {name=n2s_p4 lab=IIN1 sim_pinnumber=2}
C {n2s_opin.sym} 390 70 0 1 {name=n2s_p5 lab=IOUT1 sim_pinnumber=3}
C {n2s_ipin.sym} 390 170 0 1 {name=n2s_p6 lab=IREF1 sim_pinnumber=4}
C {n2s_nmos3__t1.sym} 260 80 0 1 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 160 180 0 1 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 180 180 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 280 180 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_gnd_named.sym} 220 250 0 0 {name=n2s_r2 lab=VSS}
C {n2s_gnd_named.sym} 320 250 0 0 {name=n2s_r3 lab=VSS}
C {n2s_lab.sym} 220 170 0 0 {name=n2s_n7 lab=net11}
