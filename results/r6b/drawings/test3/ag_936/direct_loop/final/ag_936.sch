v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 200 60 340 60 {}
N 200 60 200 100 {}
N 300 130 340 130 {}
N 300 130 300 200 {}
N 240 130 300 130 {}
N 240 230 260 230 {}
N 240 180 240 230 {}
N 200 180 240 180 {}
N 200 180 200 200 {}
N 200 160 200 180 {}
N 100 230 160 230 {}
N 80 230 100 230 {}
N 100 180 100 230 {}
N 40 180 100 180 {}
N 40 180 40 200 {}
N 10 180 40 180 {}
C {n2s_gnd_named_pin.sym} 40 260 0 0 {name=n2s_p1 lab=VSS sim_pinnumber=1}
C {n2s_iopin.sym} 10 180 0 0 {name=n2s_p4 lab=IIN1 sim_pinnumber=2}
C {n2s_iopin.sym} 340 60 0 1 {name=n2s_p6 lab=IOUT1 sim_pinnumber=3}
C {n2s_iopin.sym} 340 130 0 1 {name=n2s_p5 lab=IREF1 sim_pinnumber=4}
C {n2s_nmos3__t1.sym} 80 200 0 1 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 160 200 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 240 100 0 1 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 260 200 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_gnd_named.sym} 200 260 0 0 {name=n2s_r2 lab=VSS}
C {n2s_gnd_named.sym} 300 260 0 0 {name=n2s_r3 lab=VSS}
