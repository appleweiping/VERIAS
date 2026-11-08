v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 170 330 200 330 {}
N 340 250 380 250 {}
N 240 360 240 390 {}
N 240 390 340 390 {}
N 340 250 340 390 {}
N 340 110 340 250 {}
N 240 110 340 110 {}
N 240 110 240 140 {}
N 10 250 240 250 {}
N 240 250 240 300 {}
N 240 200 240 250 {}
N 240 330 270 330 {}
N 240 170 270 170 {}
N 160 170 200 170 {}
N 160 120 160 170 {}
N 120 120 160 120 {}
N 120 120 120 150 {}
N 120 90 120 120 {}
N 10 120 60 120 {}
N 60 180 80 180 {}
N 60 120 60 180 {}
N 60 60 60 120 {}
N 60 60 80 60 {}
N 120 210 140 210 {}
N 140 180 140 210 {}
N 120 180 140 180 {}
N 120 30 140 30 {}
N 140 30 140 60 {}
N 120 60 140 60 {}
N 120 20 120 30 {}
C {n2s_iopin.sym} 10 250 0 0 {name=n2s_p6 lab=A sim_pinnumber=1}
C {n2s_iopin.sym} 380 250 0 1 {name=n2s_p7 lab=B sim_pinnumber=2}
C {n2s_iopin.sym} 10 120 0 0 {name=n2s_p5 lab=C sim_pinnumber=3}
C {n2s_vdd_pin.sym} 120 20 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=4}
C {n2s_gnd_named_pin.sym} 120 210 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=5}
C {n2s_pmos4.sym} 200 140 0 0 {name=M13 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 200 300 0 0 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 270 170 0 0 {name=n2s_r3 lab=VDD}
C {n2s_gnd_named.sym} 270 330 0 0 {name=n2s_r4 lab=VSS}
C {n2s_lab.sym} 170 330 0 0 {name=n2s_n8 lab=C}
