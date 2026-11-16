v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 10 110 30 110 {}
N 10 230 270 230 {}
N 10 110 10 230 {}
N -10 110 10 110 {}
N 310 260 310 270 {}
N 310 270 350 270 {}
N 350 70 350 270 {}
N 310 70 350 70 {}
N 310 70 310 80 {}
N 350 70 380 70 {}
N 270 160 310 160 {}
N 310 160 310 200 {}
N 310 140 310 160 {}
N 210 110 270 110 {}
N 70 140 70 150 {}
N 70 70 70 80 {}
C {n2s_iopin.sym} 270 160 0 0 {name=n2s_p3 lab=A sim_pinnumber=1}
C {n2s_iopin.sym} 380 70 0 1 {name=n2s_p4 lab=B sim_pinnumber=2}
C {n2s_ipin.sym} -10 110 0 0 {name=n2s_p5 lab=C sim_pinnumber=3}
C {n2s_vdd_pin.sym} 70 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=4}
C {n2s_gnd_named_pin.sym} 70 150 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=5}
C {INVERTER.sym} 30 80 0 0 {name=XI0}
C {n2s_pmos3__t1.sym} 270 80 0 0 {name=M0 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 270 200 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_note_net.sym} 229 97 0 0 {name=n2s_t6 txt=net8}
