v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 40 120 80 120 {}
N 80 170 100 170 {}
N 80 120 80 170 {}
N 80 70 80 120 {}
N 80 70 100 70 {}
N 70 220 140 220 {}
N 140 220 160 220 {}
N 160 170 160 220 {}
N 140 170 160 170 {}
N 140 220 140 240 {}
N 140 200 140 220 {}
N 140 120 220 120 {}
N 140 120 140 140 {}
N 140 100 140 120 {}
N 70 30 140 30 {}
N 140 30 160 30 {}
N 160 30 160 70 {}
N 140 70 160 70 {}
N 140 30 140 40 {}
N 140 20 140 30 {}
C {n2s_iopin.sym} 40 120 0 0 {name=n2s_p3 lab=A sim_pinnumber=1}
C {n2s_iopin.sym} 220 120 0 1 {name=n2s_p4 lab=Q sim_pinnumber=2}
C {n2s_vdd_pin.sym} 140 20 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=3}
C {n2s_gnd_named_pin.sym} 140 240 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=4}
C {n2s_pmos4.sym} 100 40 0 0 {name=M0 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 100 140 0 0 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_lab.sym} 70 30 0 0 {name=n2s_n5 lab=VDD}
C {n2s_lab.sym} 70 220 0 0 {name=n2s_n6 lab=VSS}
