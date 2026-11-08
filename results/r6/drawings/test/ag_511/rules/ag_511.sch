v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 140 120 160 {}
N 80 160 120 160 {}
N 280 140 280 170 {}
N 120 170 280 170 {}
N 120 160 120 170 {}
N 350 110 350 120 {}
N 350 120 380 120 {}
N 380 120 380 250 {}
N 320 250 380 250 {}
N 320 110 350 110 {}
N 350 110 360 110 {}
N 120 250 180 250 {}
N 180 250 180 260 {}
N 180 110 180 120 {}
N 120 110 180 110 {}
N 280 60 320 60 {}
N 280 60 280 80 {}
N 280 200 320 200 {}
N 280 200 280 220 {}
N 120 280 120 300 {}
N 80 300 120 300 {}
N 240 250 280 250 {}
N 240 250 240 260 {}
N 240 110 240 120 {}
N 240 110 280 110 {}
N 40 110 80 110 {}
N 120 210 120 220 {}
N 120 70 120 80 {}
N 70 250 80 250 {}
N 280 280 280 290 {}
C {n2s_gnd_named_pin.sym} 180 120 0 0 {name=p1 lab=VSS sim_pinnumber=1}
C {n2s_iopin.sym} 320 200 0 1 {name=p11 lab=VOUT1 sim_pinnumber=2}
C {n2s_iopin.sym} 320 60 0 1 {name=p13 lab=VOUT2 sim_pinnumber=3}
C {n2s_iopin.sym} 360 110 0 1 {name=p6 lab=VLO1 sim_pinnumber=4}
C {n2s_iopin.sym} 40 110 0 0 {name=p9 lab=VLO2 sim_pinnumber=5}
C {n2s_iopin.sym} 80 160 0 0 {name=p5 lab=VBB1 sim_pinnumber=6}
C {n2s_iopin.sym} 80 300 0 0 {name=p7 lab=VBB2 sim_pinnumber=7}
C {n2s_nmos4.sym} 80 80 0 0 {name=M7 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 320 80 0 1 {name=M8 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 80 220 0 0 {name=M9 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 320 220 0 1 {name=M6 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 240 120 0 0 {name=r2 lab=VSS}
C {n2s_gnd_named.sym} 180 260 0 0 {name=r3 lab=VSS}
C {n2s_gnd_named.sym} 240 260 0 0 {name=r4 lab=VSS}
C {n2s_lab.sym} 280 290 0 0 {name=n8 lab=VBB2}
C {n2s_lab.sym} 70 250 0 0 {name=n10 lab=VLO2}
C {n2s_lab.sym} 120 70 0 0 {name=n12 lab=VOUT1}
C {n2s_lab.sym} 120 210 0 0 {name=n14 lab=VOUT2}
