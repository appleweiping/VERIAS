v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 40 210 60 210 {}
N 60 310 80 310 {}
N 60 210 60 310 {}
N 60 210 80 210 {}
N 120 240 120 250 {}
N 120 250 120 280 {}
N 120 250 190 250 {}
N 120 140 120 180 {}
N 120 340 120 380 {}
N 40 410 80 410 {}
N 40 110 80 110 {}
N 120 440 120 450 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 450 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 210 0 0 {name=n2s_p5 lab=VIN1 sim_pinnumber=3}
C {n2s_opin.sym} 190 250 0 1 {name=n2s_p6 lab=VOUT1 sim_pinnumber=4}
C {n2s_ipin.sym} 40 110 0 0 {name=n2s_p3 lab=VCONT1 sim_pinnumber=5}
C {n2s_ipin.sym} 40 410 0 0 {name=n2s_p4 lab=VCONT2 sim_pinnumber=6}
C {n2s_nmos3__t1.sym} 80 80 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 80 180 0 0 {name=M2 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 80 280 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 80 380 0 0 {name=M3 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_note_net.sym} 125 356 0 0 {name=n2s_t7 txt=net8}
C {n2s_note_net.sym} 125 156 0 0 {name=n2s_t8 txt=net9}
