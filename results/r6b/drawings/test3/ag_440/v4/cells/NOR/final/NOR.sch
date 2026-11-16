v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 240 120 260 {}
N 120 260 120 280 {}
N 240 260 240 280 {}
N 240 260 290 260 {}
N 120 260 240 260 {}
N 40 210 60 210 {}
N 60 310 80 310 {}
N 60 210 60 310 {}
N 60 210 80 210 {}
N 120 140 120 180 {}
N 40 110 80 110 {}
N 240 340 240 350 {}
N 120 340 120 350 {}
N 120 70 120 80 {}
N 190 310 200 310 {}
C {n2s_ipin.sym} 40 210 0 0 {name=n2s_p4 lab=A sim_pinnumber=1}
C {n2s_ipin.sym} 40 110 0 0 {name=n2s_p6 lab=B sim_pinnumber=2}
C {n2s_opin.sym} 290 260 0 1 {name=n2s_p5 lab=Q sim_pinnumber=3}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=4}
C {n2s_gnd_named_pin.sym} 120 350 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=5}
C {n2s_pmos3__t1.sym} 80 80 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 80 180 0 0 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 80 280 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 200 280 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_gnd_named.sym} 240 350 0 0 {name=n2s_r3 lab=VSS}
C {n2s_lab.sym} 190 310 0 1 {name=n2s_n7 lab=B}
C {n2s_note_net.sym} 125 156 0 0 {name=n2s_t8 txt=net5}
