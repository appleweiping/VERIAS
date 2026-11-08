v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 280 140 280 150 {}
N 280 150 280 220 {}
N 250 150 280 150 {}
N 120 140 120 150 {}
N 120 150 250 150 {}
N 250 70 250 150 {}
N 250 70 280 70 {}
N 280 60 320 60 {}
N 280 60 280 70 {}
N 280 70 280 80 {}
N 80 60 120 60 {}
N 120 60 120 80 {}
N 320 110 360 110 {}
N 40 110 80 110 {}
N 280 280 280 290 {}
C {n2s_gnd_named_pin.sym} 280 290 0 0 {name=p1 lab=VSS sim_pinnumber=1}
C {n2s_iopin.sym} 80 60 0 0 {name=p4 lab=VIN1 sim_pinnumber=2}
C {n2s_iopin.sym} 320 60 0 1 {name=p5 lab=VOUT1 sim_pinnumber=3}
C {n2s_iopin.sym} 40 110 0 0 {name=p2 lab=VCLK1 sim_pinnumber=4}
C {n2s_iopin.sym} 360 110 0 1 {name=p3 lab=VCLK2 sim_pinnumber=5}
C {n2s_nmos3.sym} 80 80 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 80 0 1 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 270 220 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
