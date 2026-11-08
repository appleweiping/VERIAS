v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 40 320 80 320 {}
N 40 280 70 280 {}
N 280 130 300 130 {}
N 220 130 240 130 {}
N 360 80 360 190 {}
N 240 80 360 80 {}
N 240 80 240 100 {}
N 240 160 240 190 {}
N 400 190 480 190 {}
N 360 190 400 190 {}
N 240 190 360 190 {}
N 140 190 240 190 {}
N 140 160 140 190 {}
N 140 130 160 130 {}
N 60 130 100 130 {}
N 140 60 140 100 {}
N 40 60 140 60 {}
C {n2s_gnd_named_pin.sym} 160 130 0 0 {name=n2s_p1 lab=VSS sim_pinnumber=1}
C {n2s_iopin.sym} 40 60 0 0 {name=n2s_p5 lab=VIN1 sim_pinnumber=2}
C {n2s_iopin.sym} 480 190 0 1 {name=n2s_p8 lab=VOUT1 sim_pinnumber=3}
C {n2s_iopin.sym} 60 130 0 0 {name=n2s_p6 lab=VCLK1 sim_pinnumber=4}
C {n2s_iopin.sym} 40 280 0 0 {name=n2s_p7 lab=VCLK2 sim_pinnumber=5}
C {n2s_nmos4.sym} 100 100 0 0 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 280 100 0 1 {name=M4 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 390 190 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 220 130 0 0 {name=n2s_r2 lab=VSS}
C {n2s_gnd_named.sym} 400 250 0 0 {name=n2s_r3 lab=VSS}
C {n2s_gnd_named.sym} 80 320 0 0 {name=n2s_r4 lab=VSS}
C {n2s_lab.sym} 40 320 0 0 {name=n2s_n9 lab=VSS}
C {n2s_lab.sym} 300 130 0 0 {name=n2s_n10 lab=VCLK2}
C {n2s_lab.sym} 70 280 0 0 {name=n2s_n11 lab=VCLK2}
