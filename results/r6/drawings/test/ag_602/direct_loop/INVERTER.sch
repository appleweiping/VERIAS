v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 270 250 270 290 {}
N 240 250 270 250 {}
N 270 290 300 290 {}
N 240 290 270 290 {}
N 240 290 240 300 {}
N 240 280 240 290 {}
N 120 190 180 190 {}
N 180 250 200 250 {}
N 180 190 180 250 {}
N 180 130 180 190 {}
N 180 130 200 130 {}
N 240 190 320 190 {}
N 240 190 240 220 {}
N 240 160 240 190 {}
N 270 90 270 130 {}
N 240 130 270 130 {}
N 270 90 300 90 {}
N 240 90 270 90 {}
N 240 90 240 100 {}
N 240 80 240 90 {}
C {n2s_iopin.sym} 120 190 0 0 {name=n2s_p3 lab=A sim_pinnumber=1}
C {n2s_iopin.sym} 320 190 0 1 {name=n2s_p4 lab=Q sim_pinnumber=2}
C {n2s_vdd_pin.sym} 240 80 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=3}
C {n2s_gnd_named_pin.sym} 240 300 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=4}
C {n2s_pmos4.sym} 200 100 0 0 {name=M0 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 200 220 0 0 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_lab.sym} 300 90 0 1 {name=n2s_n5 lab=VDD}
C {n2s_lab.sym} 300 290 0 1 {name=n2s_n6 lab=VSS}
