v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 60 330 160 330 {}
N 300 230 340 230 {}
N 60 230 100 230 {}
N 260 170 340 170 {}
N 60 170 140 170 {}
N 260 170 260 200 {}
N 260 140 260 170 {}
N 140 170 140 200 {}
N 140 140 140 170 {}
N 200 260 260 260 {}
N 140 260 200 260 {}
N 200 260 200 300 {}
N 200 110 200 260 {}
N 200 110 220 110 {}
N 180 110 200 110 {}
C {n2s_vdd_pin.sym} 140 80 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 200 360 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 60 230 0 0 {name=n2s_p5 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 340 230 0 1 {name=n2s_p8 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 60 170 0 0 {name=n2s_p4 lab=VOUT1 sim_pinnumber=5}
C {n2s_iopin.sym} 340 170 0 1 {name=n2s_p7 lab=VOUT2 sim_pinnumber=6}
C {n2s_iopin.sym} 60 330 0 0 {name=n2s_p6 lab=VB1 sim_pinnumber=7}
C {n2s_pmos3.sym} 180 80 0 1 {name=M3 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 220 80 0 0 {name=M4 body=VDD model=pmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 100 200 0 0 {name=M1 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 300 200 0 1 {name=M2 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 300 0 0 {name=M5 body=VSS model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 260 80 0 0 {name=n2s_r2 lab=VDD}
