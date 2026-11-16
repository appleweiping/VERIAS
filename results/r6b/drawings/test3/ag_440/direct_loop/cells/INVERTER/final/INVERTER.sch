v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 140 260 240 260 {}
N 140 100 240 100 {}
N 140 180 180 180 {}
N 180 230 200 230 {}
N 180 180 180 230 {}
N 180 130 180 180 {}
N 180 130 200 130 {}
N 240 180 300 180 {}
N 240 180 240 200 {}
N 240 160 240 180 {}
C {n2s_iopin.sym} 140 180 0 0 {name=n2s_p3 lab=A sim_pinnumber=1}
C {n2s_iopin.sym} 300 180 0 1 {name=n2s_p4 lab=Q sim_pinnumber=2}
C {n2s_vdd_pin.sym} 240 100 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=3}
C {n2s_gnd_named_pin.sym} 240 260 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=4}
C {n2s_pmos3__t1.sym} 200 100 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 200 200 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_lab.sym} 140 100 0 0 {name=n2s_n5 lab=VDD}
C {n2s_lab.sym} 140 260 0 0 {name=n2s_n6 lab=VSS}
