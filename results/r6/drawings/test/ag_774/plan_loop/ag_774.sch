v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 830 110 840 110 {}
N 830 110 830 120 {}
N 830 120 900 120 {}
N 900 10 900 120 {}
N 340 10 900 10 {}
N 340 10 340 110 {}
N 320 110 340 110 {}
N 800 110 830 110 {}
N 350 110 560 110 {}
N 350 110 350 200 {}
N 60 200 350 200 {}
N 60 110 60 200 {}
N 60 110 80 110 {}
N 40 110 60 110 {}
N 600 140 600 170 {}
N 600 170 760 170 {}
N 760 140 760 170 {}
N 120 140 120 170 {}
N 120 170 280 170 {}
N 280 140 280 170 {}
N 820 80 840 80 {}
N 820 70 820 80 {}
N 760 70 820 70 {}
N 760 70 760 80 {}
N 40 80 60 80 {}
N 60 70 60 80 {}
N 60 70 120 70 {}
N 120 70 120 80 {}
N 600 110 660 110 {}
N 660 110 660 120 {}
N 180 110 180 120 {}
N 120 110 180 110 {}
N 720 110 760 110 {}
N 720 110 720 120 {}
N 240 110 240 120 {}
N 240 110 280 110 {}
N 600 70 600 80 {}
N 280 70 280 80 {}
C {n2s_vdd_pin.sym} 280 70 0 0 {name=p2 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 180 120 0 0 {name=p1 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 110 0 0 {name=p9 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 840 110 0 1 {name=p10 lab=VIN2 sim_pinnumber=4}
C {n2s_opin.sym} 40 80 0 0 {name=p7 lab=IOUT1 sim_pinnumber=5}
C {n2s_opin.sym} 840 80 0 1 {name=p8 lab=IOUT2 sim_pinnumber=6}
C {n2s_nmos4.sym} 80 80 0 0 {name=M0 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 320 80 0 1 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 560 80 0 0 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 800 80 0 1 {name=M2 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 240 120 0 0 {name=r3 lab=VSS}
C {n2s_vdd.sym} 600 70 0 0 {name=r4 lab=VDD}
C {n2s_gnd_named.sym} 660 120 0 0 {name=r5 lab=VSS}
C {n2s_gnd_named.sym} 720 120 0 0 {name=r6 lab=VSS}
C {n2s_note_net.sym} 192 175 0 0 {name=t11 txt=IB1}
C {n2s_note_net.sym} 672 175 0 0 {name=t12 txt=IB2}
