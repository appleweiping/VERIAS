v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 400 200 430 200 {}
N 140 200 140 230 {}
N 140 200 200 200 {}
N 400 130 420 130 {}
N 180 130 200 130 {}
N 300 390 320 390 {}
N 380 270 400 270 {}
N 200 270 220 270 {}
N 440 270 520 270 {}
N 80 270 160 270 {}
N 200 390 260 390 {}
N 300 330 300 360 {}
N 400 300 400 330 {}
N 300 330 400 330 {}
N 200 330 300 330 {}
N 200 300 200 330 {}
N 300 200 300 240 {}
N 300 200 320 200 {}
N 280 200 300 200 {}
N 380 200 400 200 {}
N 200 200 220 200 {}
N 400 200 400 240 {}
N 400 160 400 200 {}
N 200 200 200 240 {}
N 200 160 200 200 {}
N 80 60 300 60 {}
N 300 60 300 130 {}
N 300 130 360 130 {}
N 240 130 300 130 {}
C {n2s_vdd_pin.sym} 200 100 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 300 420 0 0 {name=n2s_p5 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 80 270 0 0 {name=n2s_p10 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 520 270 0 1 {name=n2s_p11 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 80 60 0 0 {name=n2s_p9 lab=VB1 sim_pinnumber=5}
C {n2s_pmos4.sym} 240 100 0 1 {name=M8 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 360 100 0 0 {name=M9 model=pmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 160 240 0 0 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 440 240 0 1 {name=M5 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 260 360 0 0 {name=M0 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 220 190 0 0 {name=C0 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 320 190 0 0 {name=C1 model=capacitor format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 400 100 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 180 130 0 0 {name=n2s_r3 lab=VDD}
C {n2s_vdd.sym} 420 130 0 0 {name=n2s_r4 lab=VDD}
C {n2s_gnd_named.sym} 220 270 0 0 {name=n2s_r6 lab=VSS}
C {n2s_gnd_named.sym} 380 270 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 320 390 0 0 {name=n2s_r8 lab=VSS}
C {n2s_lab.sym} 300 240 0 0 {name=n2s_n12 lab=net013}
C {n2s_lab.sym} 200 390 0 0 {name=n2s_n13 lab=net013}
C {n2s_lab.sym} 140 230 0 0 {name=n2s_n14 lab=VOUT1}
C {n2s_lab.sym} 430 200 0 0 {name=n2s_n15 lab=VOUT2}
