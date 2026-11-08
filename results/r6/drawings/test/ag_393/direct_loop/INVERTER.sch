v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 240 180 320 180 {}
N 240 180 240 200 {}
N 240 160 240 180 {}
N 120 180 160 180 {}
N 160 230 200 230 {}
N 160 180 160 230 {}
N 160 130 160 180 {}
N 160 130 200 130 {}
N 270 230 270 250 {}
N 240 230 270 230 {}
N 190 280 240 280 {}
N 240 260 240 280 {}
N 270 110 270 130 {}
N 240 130 270 130 {}
N 190 80 240 80 {}
N 240 80 240 100 {}
C {n2s_iopin.sym} 120 180 0 0 {name=n2s_p5 lab=A sim_pinnumber=1}
C {n2s_iopin.sym} 320 180 0 1 {name=n2s_p6 lab=Q sim_pinnumber=2}
C {n2s_vdd_pin.sym} 240 80 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=3}
C {n2s_gnd_named_pin.sym} 240 280 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=4}
C {n2s_pmos4.sym} 200 100 0 0 {name=M0 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 200 200 0 0 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 270 110 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd_named.sym} 270 250 0 0 {name=n2s_r4 lab=VSS}
C {n2s_lab.sym} 190 80 0 0 {name=n2s_n7 lab=VDD}
C {n2s_lab.sym} 190 280 0 0 {name=n2s_n8 lab=VSS}
