v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 150 120 180 {}
N 120 140 120 150 {}
N 120 150 200 150 {}
N 200 150 280 150 {}
N 200 140 200 150 {}
N 40 110 60 110 {}
N 60 210 80 210 {}
N 60 110 60 210 {}
N 60 110 80 110 {}
N 120 240 120 280 {}
N 40 310 80 310 {}
N 120 340 120 350 {}
N 200 70 200 80 {}
N 120 70 120 80 {}
N 240 110 250 110 {}
C {n2s_ipin.sym} 40 110 0 0 {name=n2s_p4 lab=A sim_pinnumber=1}
C {n2s_ipin.sym} 40 310 0 0 {name=n2s_p6 lab=B sim_pinnumber=2}
C {n2s_opin.sym} 280 150 0 1 {name=n2s_p5 lab=Q sim_pinnumber=3}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=4}
C {n2s_gnd_named_pin.sym} 120 350 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=5}
C {n2s_pmos3__t1.sym} 80 80 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 240 80 0 1 {name=M1 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 80 180 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 80 280 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 200 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_lab.sym} 250 110 0 0 {name=n2s_n7 lab=B}
C {n2s_note_net.sym} 125 256 0 0 {name=n2s_t8 txt=net10}
