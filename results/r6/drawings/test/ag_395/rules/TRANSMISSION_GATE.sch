v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 280 280 280 290 {}
N 280 290 310 290 {}
N 310 70 310 290 {}
N 280 70 310 70 {}
N 240 60 280 60 {}
N 280 60 280 70 {}
N 280 70 280 80 {}
N 180 110 190 110 {}
N 190 110 190 250 {}
N 190 250 240 250 {}
N 240 160 280 160 {}
N 280 140 280 160 {}
N 280 160 280 220 {}
N 20 110 60 110 {}
N 100 140 100 150 {}
N 100 70 100 80 {}
N 230 110 240 110 {}
C {n2s_iopin.sym} 240 60 0 0 {name=n2s_p3 lab=A sim_pinnumber=1}
C {n2s_iopin.sym} 240 160 0 0 {name=n2s_p4 lab=B sim_pinnumber=2}
C {n2s_iopin.sym} 20 110 0 0 {name=n2s_p5 lab=C sim_pinnumber=3}
C {n2s_vdd_pin.sym} 100 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=4}
C {n2s_gnd_named_pin.sym} 100 150 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=5}
C {INVERTER.sym} 60 80 0 0 {name=XI0}
C {n2s_nmos3.sym} 240 80 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 240 220 0 0 {name=M13 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_lab.sym} 230 110 0 0 {name=n2s_n6 lab=C}
C {n2s_note.sym} -8 322 0 0 {name=n2s_t7 txt="INVERTER (subckt):
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_note_net.sym} 204 237 0 0 {name=n2s_t8 txt=net9}
