v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 280 140 280 150 {}
N 280 150 280 220 {}
N 280 150 300 150 {}
N 300 140 300 150 {}
N 300 140 320 140 {}
N 120 140 120 160 {}
N 120 160 120 220 {}
N 120 160 160 160 {}
N 210 110 240 110 {}
N 210 70 210 110 {}
N 200 70 210 70 {}
N 160 110 210 110 {}
N 280 40 280 80 {}
N 240 40 280 40 {}
N 120 70 120 80 {}
N 100 70 120 70 {}
N 100 70 100 80 {}
N 80 80 100 80 {}
N 280 280 280 290 {}
N 120 280 120 290 {}
C {n2s_gnd_named_pin.sym} 120 290 0 0 {name=n2s_p1 lab=VSS sim_pinnumber=1}
C {n2s_iopin.sym} 80 80 0 0 {name=n2s_p4 lab=VIN1 sim_pinnumber=2}
C {n2s_iopin.sym} 240 40 0 0 {name=n2s_p5 lab=VIN2 sim_pinnumber=3}
C {n2s_iopin.sym} 160 160 0 1 {name=n2s_p6 lab=VOUT1 sim_pinnumber=4}
C {n2s_iopin.sym} 320 140 0 1 {name=n2s_p7 lab=VOUT2 sim_pinnumber=5}
C {n2s_iopin.sym} 200 70 0 0 {name=n2s_p3 lab=VCLK1 sim_pinnumber=6}
C {n2s_nmos3.sym} 160 80 0 1 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 80 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 110 220 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 270 220 0 0 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 280 290 0 0 {name=n2s_r2 lab=VSS}
