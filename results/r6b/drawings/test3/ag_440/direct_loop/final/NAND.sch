v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 180 70 200 70 {}
N 30 270 100 270 {}
N 30 130 60 130 {}
N 60 190 100 190 {}
N 60 130 60 190 {}
N 60 70 60 130 {}
N 60 70 100 70 {}
N 140 220 140 240 {}
N 240 100 240 130 {}
N 240 130 300 130 {}
N 140 130 240 130 {}
N 140 130 140 160 {}
N 140 100 140 130 {}
C {n2s_iopin.sym} 30 130 0 0 {name=n2s_p4 lab=A sim_pinnumber=1}
C {n2s_iopin.sym} 30 270 0 0 {name=n2s_p5 lab=B sim_pinnumber=2}
C {n2s_iopin.sym} 300 130 0 1 {name=n2s_p6 lab=Q sim_pinnumber=3}
C {n2s_vdd_pin.sym} 140 40 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=4}
C {n2s_gnd_named_pin.sym} 140 300 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=5}
C {n2s_pmos3__t1.sym} 100 40 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 200 40 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 100 160 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 100 240 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 240 40 0 0 {name=n2s_r2 lab=VDD}
C {n2s_lab.sym} 180 70 0 0 {name=n2s_n7 lab=B}
