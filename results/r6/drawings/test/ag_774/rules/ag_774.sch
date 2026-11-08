v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 280 120 310 {}
N 120 310 280 310 {}
N 280 280 280 310 {}
N 120 140 120 160 {}
N 120 160 280 160 {}
N 280 140 280 160 {}
N 120 250 180 250 {}
N 180 250 180 260 {}
N 180 110 180 120 {}
N 120 110 180 110 {}
N 280 200 320 200 {}
N 280 200 280 220 {}
N 240 250 280 250 {}
N 240 250 240 260 {}
N 240 110 240 120 {}
N 240 110 280 110 {}
N 320 110 360 110 {}
N 40 110 80 110 {}
N 120 70 120 80 {}
N 120 70 140 70 {}
N 140 70 140 80 {}
N 140 80 160 80 {}
N 320 250 330 250 {}
N 70 250 80 250 {}
N 120 210 120 220 {}
N 280 70 280 80 {}
C {n2s_vdd_pin.sym} 280 70 0 0 {name=p2 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 180 120 0 0 {name=p1 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 40 110 0 0 {name=p9 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 360 110 0 1 {name=p11 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 160 80 0 1 {name=p7 lab=IOUT1 sim_pinnumber=5}
C {n2s_iopin.sym} 320 200 0 1 {name=p8 lab=IOUT2 sim_pinnumber=6}
C {n2s_nmos4.sym} 80 80 0 0 {name=M0 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 320 80 0 1 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 80 220 0 0 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 320 220 0 1 {name=M2 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 240 120 0 0 {name=r3 lab=VSS}
C {n2s_vdd.sym} 120 210 0 0 {name=r4 lab=VDD}
C {n2s_gnd_named.sym} 180 260 0 0 {name=r5 lab=VSS}
C {n2s_gnd_named.sym} 240 260 0 0 {name=r6 lab=VSS}
C {n2s_lab.sym} 70 250 0 0 {name=n10 lab=VIN1}
C {n2s_lab.sym} 330 250 0 0 {name=n12 lab=VIN2}
C {n2s_note_net.sym} 192 165 0 0 {name=t13 txt=IB1}
C {n2s_note_net.sym} 192 315 0 0 {name=t14 txt=IB2}
