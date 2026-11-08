v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 20 110 40 110 {}
N 40 110 40 250 {}
N 40 250 240 250 {}
N 40 110 60 110 {}
N 280 70 280 80 {}
N 280 70 390 70 {}
N 390 70 390 290 {}
N 340 290 390 290 {}
N 340 280 340 290 {}
N 340 280 350 280 {}
N 300 280 340 280 {}
N 300 280 300 290 {}
N 280 290 300 290 {}
N 280 280 280 290 {}
N 280 140 280 210 {}
N 280 210 300 210 {}
N 300 210 300 220 {}
N 300 220 350 220 {}
N 280 210 280 220 {}
N 180 110 240 110 {}
N 100 140 100 150 {}
N 100 70 100 80 {}
C {n2s_iopin.sym} 350 220 0 1 {name=n2s_p3 lab=A sim_pinnumber=1}
C {n2s_iopin.sym} 350 280 0 1 {name=n2s_p4 lab=B sim_pinnumber=2}
C {n2s_ipin.sym} 20 110 0 0 {name=n2s_p5 lab=C sim_pinnumber=3}
C {n2s_vdd_pin.sym} 100 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=4}
C {n2s_gnd_named_pin.sym} 100 150 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=5}
C {INVERTER.sym} 60 80 0 0 {name=XI0}
C {n2s_pmos3.sym} 240 80 0 0 {name=M13 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 220 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_note.sym} -8 322 0 0 {name=n2s_t6 txt="INVERTER (subckt):
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_note_net.sym} 199 115 0 0 {name=n2s_t7 txt=net9}
