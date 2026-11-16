v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 180 270 200 270 {}
N 30 210 60 210 {}
N 60 270 100 270 {}
N 60 210 60 270 {}
N 60 150 60 210 {}
N 60 150 100 150 {}
N 30 70 100 70 {}
N 240 300 240 320 {}
N 140 300 140 320 {}
N 240 210 300 210 {}
N 240 210 240 240 {}
N 140 210 240 210 {}
N 140 210 140 240 {}
N 140 180 140 210 {}
N 140 100 140 120 {}
N 140 20 140 40 {}
C {n2s_iopin.sym} 30 210 0 0 {name=n2s_p4 lab=A sim_pinnumber=1}
C {n2s_iopin.sym} 30 70 0 0 {name=n2s_p5 lab=B sim_pinnumber=2}
C {n2s_iopin.sym} 290 210 0 1 {name=n2s_p6 lab=Q sim_pinnumber=3}
C {n2s_vdd_pin.sym} 140 20 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=4}
C {n2s_gnd_named_pin.sym} 140 320 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=5}
C {n2s_pmos3__t1.sym} 100 40 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 100 120 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 100 240 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 200 240 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_gnd_named.sym} 240 320 0 0 {name=n2s_r3 lab=VSS}
C {n2s_lab.sym} 180 270 0 0 {name=n2s_n7 lab=B}
C {n2s_lab.sym} 150 110 0 0 {name=n2s_n8 lab=net5}
