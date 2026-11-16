v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 40 160 60 160 {}
N 60 210 80 210 {}
N 60 160 60 210 {}
N 60 110 60 160 {}
N 60 110 80 110 {}
N 120 160 120 180 {}
N 120 140 120 160 {}
N 120 160 170 160 {}
N 120 240 120 250 {}
N 120 70 120 80 {}
C {n2s_ipin.sym} 40 160 0 0 {name=n2s_p3 lab=A sim_pinnumber=1}
C {n2s_opin.sym} 170 160 0 1 {name=n2s_p4 lab=Q sim_pinnumber=2}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=3}
C {n2s_gnd_named_pin.sym} 120 250 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=4}
C {n2s_pmos3__t1.sym} 80 80 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 80 180 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
