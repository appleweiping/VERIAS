v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 280 230 280 250 {}
N 240 230 280 230 {}
N 280 110 280 130 {}
N 240 130 280 130 {}
N 240 180 320 180 {}
N 240 180 240 200 {}
N 240 160 240 180 {}
N 120 180 160 180 {}
N 160 230 200 230 {}
N 160 180 160 230 {}
N 160 130 160 180 {}
N 160 130 200 130 {}
C {n2s_iopin.sym} 120 180 0 0 {name=n2s_p5 lab=A sim_pinnumber=1}
C {n2s_iopin.sym} 320 180 0 1 {name=n2s_p6 lab=Q sim_pinnumber=2}
C {n2s_vdd_pin.sym} 240 100 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=3}
C {n2s_gnd_named_pin.sym} 240 260 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=4}
C {n2s_pmos4.sym} 200 100 0 0 {name=M0 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 200 200 0 0 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 280 110 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd_named.sym} 280 250 0 0 {name=n2s_r4 lab=VSS}
